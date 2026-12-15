#!/usr/bin/env python3
"""DGX Spark (GB10) Warm-Container Zero-Photo-Shoot TRELLIS.2 Batch Runner.

Runs on vincent_spark using the pre-staged ~/.local/share/spark-multimodal
TRELLIS.2 INT8 + BF16 Shape/Texture VAEs + DINOv3-L container.

Key upgrades for Beyblade X Blades:
  - Uses each catalog PNG's built-in RGBA alpha channel directly via InvertMask
    (zero BiRefNet silhouette corruption or square-slab artifacts).
  - Automatic 3D Disc-Aspect Guard: measures GLB POSITION min/max extents right
    after generation (circularity d_mid/d_max >= 0.78, flatness 0.10..0.48) and
    automatically retries with a fresh seed while ComfyUI stays warm in VRAM.
  - Bounded memory (--memory 24g --lowvram --reserve-vram 12) so concurrent
    DGX Spark workloads (opendeaf, solana-spark) stay 100% untouched.

Usage:
  python3 spark_trellis_batch.py --job-dir beyblade-pilot-v2 --faces 65000 --tex 1024
"""

import argparse
import json
import os
import secrets
import shutil
import struct
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

WORKBENCH = Path.home() / ".local/share/spark-multimodal"
IMAGE = "nvcr.io/nvidia/pytorch:26.07-py3"
CONTAINER_NAME = "beyblade-trellis-batch"
PORT = 8199


def build_trellis_graph(input_filename: str, output_prefix: str, target_faces=65_000, tex_size=1024, seed_offset=0, use_birefnet=False):
    nodes = {}
    nid = 0

    def node(class_type, **inputs):
        nonlocal nid
        nid += 1
        key = str(nid)
        nodes[key] = {"class_type": class_type, "inputs": inputs}
        return [key, 0]

    def out(ref, slot):
        return [ref[0], slot]

    def sampler(model_ref, cond_ref, latent, seed, steps, cfg, schedule):
        return node(
            "KSampler",
            model=model_ref,
            positive=cond_ref,
            negative=out(cond_ref, 1),
            latent_image=latent,
            seed=seed,
            steps=steps,
            cfg=cfg,
            sampler_name="euler",
            scheduler=schedule,
            denoise=1.0,
        )

    image = node("LoadImage", image=input_filename)
    if use_birefnet:
        bg = node("LoadBackgroundRemovalModel", bg_removal_name="birefnet.safetensors")
        mask = node("RemoveBackground", bg_removal_model=bg, image=image)
    else:
        # ComfyUI LoadImage mask slot 1 is (1 - alpha); InvertMask yields exact foreground alpha!
        mask = node("InvertMask", mask=out(image, 1))

    framed = node(
        "ImageCropToMask",
        images=image,
        masks=mask,
        width=512,
        height=512,
        pad_factor=1.02,
        grow_mask=0,
        background="#000000",
    )
    vision = node("CLIPVisionLoader", clip_name="dino_v3_L_naf_fp32.safetensors")
    cond = node("Trellis2Conditioning", clip_vision_model=vision, image=framed)
    model = node("UNETLoader", unet_name="trellis_2_int8_convrot.safetensors", weight_dtype="default")
    shape_vae = node("VAELoader", vae_name="trellis_2_shape_vae_bf16.safetensors")
    texture_vae = node("VAELoader", vae_name="trellis_2_texture_vae_bf16.safetensors")

    structure_model = node("CFGOverride", model=model, cfg=1.0, start_percent=0.667, end_percent=1.0)
    structure_model = node("RescaleCFG", model=structure_model, multiplier=0.7)
    structure_model = node("ModelSamplingSD3", model=structure_model, shift=5.0)
    empty = node("EmptyTrellis2LatentStructure", batch_size=1)
    structure = sampler(structure_model, cond, empty, 56 + seed_offset, 12, 7.5, "normal")
    voxel = node("VaeDecodeStructureTrellis2", samples=structure, vae=shape_vae, resolution="32")

    shape_cond = node("Trellis2ShapeStage", positive=cond, negative=out(cond, 1), voxel=voxel)
    shape_model = node("CFGOverride", model=model, cfg=1.0, start_percent=0.769, end_percent=1.0)
    shape_model = node("RescaleCFG", model=shape_model, multiplier=0.5)
    shape = sampler(shape_model, shape_cond, out(shape_cond, 2), 42 + seed_offset, 20, 7.5, "normal")
    high_mesh = node("VaeDecodeShapeTrellis", samples=shape, vae=shape_vae)

    tex_cond = node("Trellis2TextureStage", positive=shape_cond, negative=out(shape_cond, 1), shape_latent=shape)
    tex = sampler(model, tex_cond, out(tex_cond, 2), 43 + seed_offset, 12, 1.0, "normal")
    materials = node("VaeDecodeTextureTrellis", samples=tex, vae=texture_vae, shape_subdivides=out(high_mesh, 1))

    low_mesh = node("DecimateMesh", mesh=high_mesh, target_face_count=target_faces, placement_mode="midpoint")
    low_mesh = node("MeshSmoothNormals", mesh=low_mesh, crease_angle=180.0)
    uv_mesh = node("UnwrapMesh", mesh=low_mesh, segmenter="pec", resolution=tex_size, padding=4, weld_distance=0.0002)
    maps = node("BakeTextureFromVoxel", mesh=uv_mesh, voxel_colors=materials, reference_mesh=high_mesh, texture_size=tex_size)
    normals = node(
        "BakeNormalMapFromMesh",
        low_poly=uv_mesh,
        high_poly=high_mesh,
        resolution=tex_size,
        cage_distance=0.05,
        ignore_backfaces=True,
    )
    occlusion = node(
        "BakeAmbientOcclusion",
        low_poly=uv_mesh,
        high_poly=high_mesh,
        resolution=tex_size,
        samples=16,
        max_distance=0.71,
        strength=1.0,
        bias=0.01,
    )
    textured = node(
        "ApplyTextureToMesh",
        mesh=uv_mesh,
        base_color=maps,
        metallic=out(maps, 1),
        roughness=out(maps, 2),
        occlusion=occlusion,
        normal_map=normals,
    )
    glb = node("MeshToFile3D", mesh=textured)
    node(
        "Save3DAdvanced",
        model_3d=glb,
        filename_prefix=output_prefix,
        viewport_state="",
        width=tex_size,
        height=tex_size,
    )
    return nodes


def api(path, body=None, timeout=15):
    data = None if body is None else json.dumps(body).encode()
    req = Request(f"http://127.0.0.1:{PORT}{path}", data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            return json.load(resp)
    except HTTPError as err:
        raise RuntimeError(err.read(4000).decode(errors="replace")) from err


def inspect_glb_metrics(path: Path):
    data = path.read_bytes()
    magic, version, size, json_size, chunk = struct.unpack("<4sIII4s", data[:20])
    assert magic == b"glTF" and version == 2 and size == len(data) and chunk == b"JSON"
    doc = json.loads(data[20 : 20 + json_size])
    primitives = [p for mesh in doc.get("meshes", []) for p in mesh["primitives"]]
    assert primitives, "Empty GLB"
    accessors = doc["accessors"]
    tris = sum(accessors[p["indices"]]["count"] for p in primitives) // 3

    mn = [1e9, 1e9, 1e9]
    mx = [-1e9, -1e9, -1e9]
    for p in primitives:
        acc = accessors[p["attributes"]["POSITION"]]
        if "min" in acc and "max" in acc:
            for k in range(3):
                mn[k] = min(mn[k], acc["min"][k])
                mx[k] = max(mx[k], acc["max"][k])
    dims = sorted([mx[k] - mn[k] for k in range(3)])
    d_min, d_mid, d_max = dims[0], dims[1], max(dims[2], 1e-6)
    circ = d_mid / d_max
    flat = d_min / d_max
    # Score closeness to ideal Beyblade X disc (circ ~ 0.96, flat ~ 0.24)
    disc_ok = (circ >= 0.78) and (0.10 <= flat <= 0.48)
    score = circ - abs(flat - 0.24) * 1.5
    return {
        "tris": tris,
        "bytes": len(data),
        "dims": [round(x, 3) for x in dims],
        "circ": round(circ, 3),
        "flat": round(flat, 3),
        "disc_ok": disc_ok,
        "score": round(score, 3),
    }


def wait_comfy(timeout_s=120):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            api("/system_stats", timeout=3)
            return
        except Exception:
            time.sleep(2)
    raise TimeoutError("ComfyUI did not start in time")


def run_one(img_name: str, slug: str, out_dir: Path, faces: int, tex: int, seed_offset: int, use_birefnet: bool):
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    sub_prefix = f"raw/{slug}_s{seed_offset}"
    before = set(raw_dir.glob(f"{slug}_s{seed_offset}*.glb"))
    graph = build_trellis_graph(
        img_name, sub_prefix, target_faces=faces, tex_size=tex, seed_offset=seed_offset, use_birefnet=use_birefnet
    )
    t0 = time.monotonic()
    queued = api("/prompt", {"prompt": graph, "client_id": secrets.token_hex(8)})
    pid = queued["prompt_id"]
    while True:
        info = api(f"/history/{pid}").get(pid)
        if info:
            status = info["status"]
            if status["status_str"] != "success":
                errs = [m for ev, m in status.get("messages", []) if ev == "execution_error"]
                raise RuntimeError(f"TRELLIS failed on {slug}: {errs or status}")
            break
        if time.monotonic() - t0 > 300:
            raise TimeoutError(f"Timed out on {slug}")
        time.sleep(2)

    created = sorted(set(raw_dir.glob(f"{slug}_s{seed_offset}*.glb")) - before)
    assert created, f"No GLB created for {slug}"
    return created[-1], round(time.monotonic() - t0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job-dir", required=True, help="Subdirectory inside ~/.local/share/spark-multimodal")
    ap.add_argument("--faces", type=int, default=65_000)
    ap.add_argument("--tex", type=int, default=1024)
    ap.add_argument("--max-attempts", type=int, default=3)
    ap.add_argument("--use-birefnet", action="store_true")
    args = ap.parse_args()

    assert (WORKBENCH / ".native-trellis-weights-ready").is_file(), "TRELLIS.2 weights not staged"
    job_root = (WORKBENCH / args.job_dir).resolve()
    in_dir = job_root / "in"
    out_dir = job_root / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    rel_in = "/work/" + str(in_dir.relative_to(WORKBENCH))
    rel_out = "/work/" + str(out_dir.relative_to(WORKBENCH))

    images = sorted(p for p in in_dir.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"})
    assert images, f"No input images in {in_dir}"
    print(f"Starting warm TRELLIS.2 batch on DGX Spark for {len(images)} blades (max_attempts={args.max_attempts})...", flush=True)

    subprocess.run(["docker", "rm", "-f", CONTAINER_NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    cmd = [
        "docker", "run", "-d", "--rm", "--gpus", "all",
        "--name", CONTAINER_NAME,
        "--memory", "24g", "--memory-swap", "28g", "--cpus", "8", "--shm-size", "768m",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-p", f"127.0.0.1:{PORT}:8188",
        "-e", "HOME=/work", "-e", "XDG_CACHE_HOME=/work/.cache", "-e", "HF_HUB_OFFLINE=1",
        "-v", f"{WORKBENCH}:/work",
        "-w", "/work/src/ComfyUI",
        IMAGE,
        "/work/.comfy/bin/python", "-u", "main.py",
        "--listen", "0.0.0.0", "--port", "8188",
        "--lowvram", "--reserve-vram", "12",
        "--disable-all-custom-nodes", "--offline",
        "--input-directory", rel_in,
        "--output-directory", rel_out,
    ]
    subprocess.run(cmd, check=True)
    results = []
    try:
        wait_comfy(120)
        print("ComfyUI TRELLIS.2 container READY!", flush=True)
        for img in images:
            slug = img.stem
            final_glb = out_dir / f"{slug}.glb"
            if final_glb.exists() and final_glb.stat().st_size > 10_000:
                m = inspect_glb_metrics(final_glb)
                print(f"[SKIP] {slug}: cached ({m['tris']} tris, circ={m['circ']}, flat={m['flat']})", flush=True)
                results.append({"slug": slug, "glb": str(final_glb), "cached": True, **m})
                continue

            best = None
            for attempt in range(args.max_attempts):
                seed_offset = attempt * 137
                cand_path, dt = run_one(img.name, slug, out_dir, args.faces, args.tex, seed_offset, args.use_birefnet)
                m = inspect_glb_metrics(cand_path)
                tag = "PASS" if m["disc_ok"] else "RETRY"
                print(
                    f"[{tag}] {slug} (try {attempt+1}/{args.max_attempts}, {dt}s): "
                    f"dims={m['dims']} circ={m['circ']} flat={m['flat']} score={m['score']} ({m['bytes']//1024} KB)",
                    flush=True,
                )
                if best is None or m["score"] > best[1]["score"]:
                    best = (cand_path, m, dt)
                if m["disc_ok"]:
                    break

            chosen_path, chosen_m, chosen_dt = best
            shutil.move(str(chosen_path), str(final_glb))
            print(f"[OK]   {slug}: selected circ={chosen_m['circ']} flat={chosen_m['flat']} ({chosen_m['bytes']//1024:,} KB)", flush=True)
            results.append({"slug": slug, "glb": str(final_glb), "seconds": chosen_dt, **chosen_m})
    finally:
        subprocess.run(["docker", "stop", "-t", "4", CONTAINER_NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    (job_root / "spark_batch_results.json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"BATCH COMPLETE: {len(results)} blades generated.", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Standalone glTF 2.0 (GLB) + USDZ geometry & budget validator for beyblade-x-open-3d.

Checks every asset listed in manifest.json (or under models/) for:
  - Valid glTF 2.0 binary magic/version/chunk structure
  - Embedded-only buffers (no external URI dependencies)
  - Clean-room hygiene (0 embedded copyrighted images in clean-room assets)
  - Production mobile complexity budgets (<= 200k tris, <= 32 mats, <= 25 MiB)
  - Matching USDZ pair exists and passes zip integrity (plus `usdchecker --arkit` on macOS)
"""

from build_manifest import build

import argparse
import json
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path


MAX_TRIS = 200_000
MAX_MATERIALS = 32
MAX_NODES = 256
MAX_BYTES = 25 * 1024 * 1024


def inspect_glb(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) < 20:
        raise ValueError(f"{path}: file too short")
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2 or length != len(data):
        raise ValueError(f"{path}: invalid glTF 2.0 header")
    json_len, json_type = struct.unpack_from("<II", data, 12)
    if json_type != 0x4E4F534A:
        raise ValueError(f"{path}: first chunk is not JSON")
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))

    if not gltf.get("meshes") or not gltf.get("buffers"):
        raise ValueError(f"{path}: empty model")
    if gltf.get("images") or gltf.get("textures"):
        raise ValueError(f"{path}: public models must not use images or textures")
    for buf in gltf.get("buffers", []):
        if "uri" in buf:
            raise ValueError(f"{path}: external buffer URI not allowed")
    for img in gltf.get("images", []):
        if "uri" in img:
            raise ValueError(f"{path}: external image URI not allowed")

    accessors = gltf.get("accessors", [])
    tris = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            mode = prim.get("mode", 4)
            acc_idx = prim.get("indices", prim.get("attributes", {}).get("POSITION"))
            count = accessors[acc_idx]["count"]
            if mode == 4:
                tris += count // 3
            elif mode in (5, 6):
                tris += max(0, count - 2)
            else:
                raise ValueError(f"{path}: non-triangle primitive mode {mode}")

    mats = len(gltf.get("materials", []))
    nodes = len(gltf.get("nodes", []))
    images = len(gltf.get("images", []))
    if tris > MAX_TRIS:
        raise ValueError(f"{path}: triangles={tris} > {MAX_TRIS}")
    if mats > MAX_MATERIALS:
        raise ValueError(f"{path}: materials={mats} > {MAX_MATERIALS}")
    if nodes > MAX_NODES:
        raise ValueError(f"{path}: nodes={nodes} > {MAX_NODES}")
    if len(data) > MAX_BYTES:
        raise ValueError(f"{path}: size={len(data)} > {MAX_BYTES}")

    return {
        "triangles": tris,
        "materials": mats,
        "nodes": nodes,
        "images": images,
        "bytes": len(data),
    }


def inspect_usdz(path: Path, run_arkit: bool) -> dict:
    if not path.exists():
        raise ValueError(f"Missing paired USDZ: {path}")
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ValueError(f"{path}: size={size} > {MAX_BYTES}")
    with zipfile.ZipFile(path, "r") as zf:
        names = zf.namelist()
        if zf.testzip() is not None:
            raise ValueError(f"{path}: corrupt ZIP entry")
        if len(names) != 1 or not names[0].endswith((".usd", ".usdc", ".usda")):
            raise ValueError(f"{path}: expected exactly one USD layer")
        img_entries = [n for n in names if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    if run_arkit:
        r = subprocess.run(["usdchecker", "--arkit", str(path)], capture_output=True, text=True)
        if r.returncode != 0:
            raise ValueError(f"{path}: usdchecker --arkit failed:\n{r.stdout}\n{r.stderr}")
    return {"bytes": size, "entries": len(names), "images": len(img_entries)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--skip-arkit", action="store_true")
    ap.add_argument("--require-clean-room", action="store_true", default=True)
    args = ap.parse_args()

    root = Path(args.root)
    glbs = sorted((root / "models").rglob("*.glb"))
    if not glbs:
        print("No GLB files found under models/", file=sys.stderr)
        sys.exit(1)

    manifest = json.loads((root / "manifest.json").read_text())
    if build(root) != manifest:
        sys.exit("Asset names, sizes, hashes or metadata differ from manifest.json")
    listed = {entry[fmt] for entry in manifest["assets"] for fmt in ("glb", "usdz")}
    found = {p.relative_to(root).as_posix() for p in (root / "models").rglob("*")
             if p.is_file() and p.name != ".DS_Store"}
    if found != listed:
        sys.exit(f"Unlisted or missing model files: {sorted(found ^ listed)}")

    has_usdchecker = (not args.skip_arkit) and (shutil.which("usdchecker") is not None)
    failures = 0
    total_tris = 0

    for glb in glbs:
        usdz = glb.with_suffix(".usdz")
        try:
            g = inspect_glb(glb)
            u = inspect_usdz(usdz, run_arkit=has_usdchecker)
            if args.require_clean_room and (g["images"] > 0 or u["images"] > 0):
                raise ValueError(f"{glb.name}: clean-room asset contains embedded image texture!")
            total_tris += g["triangles"]
        except Exception as exc:
            failures += 1
            print(f"[FAIL] {glb.relative_to(root)}: {exc}", file=sys.stderr)

    print(
        f"Validated {len(glbs)} GLB+USDZ pairs ({total_tris:,} total tris) | "
        f"usdchecker={'ON' if has_usdchecker else 'OFF'} | failures={failures}"
    )
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

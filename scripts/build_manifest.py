#!/usr/bin/env python3
"""Generate manifest.json for outsmartchad/beyblade-x-open-3d from models/."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def glb_stats(path: Path) -> dict:
    data = path.read_bytes()
    json_len = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    accessors = gltf.get("accessors", [])
    tris = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            mode = prim.get("mode", 4)
            acc = accessors[prim.get("indices", prim.get("attributes", {}).get("POSITION"))]
            count = acc["count"]
            tris += count // 3 if mode == 4 else max(0, count - 2)
    return {
        "triangles": tris,
        "materials": len(gltf.get("materials", [])),
        "images": len(gltf.get("images", [])),
        "glb_bytes": len(data),
        "glb_sha256": hashlib.sha256(data).hexdigest(),
    }


def build(root: Path) -> dict:
    labels = json.loads((ROOT / "scripts/catalog-index.json").read_text())
    assets = []
    specs = [
        ("ratchets", "ratchet", "parametric-cad-v4"),
        ("bits", "bit", "parametric-cad-v4"),
        ("blades-clean", "blade-clean", "layered-vector-cad-v4"),
        ("lock-chips", "lockChip", "cx-carrier-cad-v1"),
        ("main-blades", "mainBlade", "cx-carrier-cad-v1"),
        ("over-blades", "overBlade", "cx-carrier-cad-v1"),
        ("metal-blades", "metalBlade", "cx-carrier-cad-v1"),
        ("assist-blades", "assistBlade", "cx-carrier-cad-v1"),
    ]
    for folder, category, generator in specs:
        d = root / "models" / folder
        if not d.is_dir():
            raise ValueError(f"Missing category {folder}")
        for glb in sorted(d.glob("*.glb")):
            usdz = glb.with_suffix(".usdz")
            if not usdz.is_file():
                raise ValueError(f"Missing USDZ for {glb.name}")
            slug = glb.stem
            label = labels.pop(slug)
            st = glb_stats(glb)
            usdz_bytes = usdz.read_bytes()
            assets.append({
                "slug": slug,
                "code": label["code"],
                "name": label["name"],
                **({"aliases": label["aliases"]} if label.get("aliases") else {}),
                "category": category,
                "generator": "regional-chassis-cad-v1" if slug.startswith("hasbro-") else generator,
                "glb": glb.relative_to(root).as_posix(),
                "usdz": usdz.relative_to(root).as_posix(),
                "usdz_bytes": len(usdz_bytes),
                "usdz_sha256": hashlib.sha256(usdz_bytes).hexdigest(),
                **st,
            })

    if labels:
        raise ValueError(f"Missing geometry for {sorted(labels)}")
    expected = {root / a["usdz"] for a in assets}
    if expected != set((root / "models").rglob("*.usdz")):
        raise ValueError("Unpaired USDZ files")
    return {
        "schemaVersion": 1,
        "license": {"code": "MIT", "assets": "CC-BY-4.0"},
        "cleanRoom": True,
        "counts": {
            "total": len(assets),
            "ratchets": sum(1 for a in assets if a["category"] == "ratchet"),
            "bits": sum(1 for a in assets if a["category"] == "bit"),
            "bladesClean": sum(1 for a in assets if a["category"] == "blade-clean"),
            **{key + "s": sum(a["category"] == key for a in assets)
               for _, key, _ in specs[3:]},
        },
        "assets": assets,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    manifest = build(args.root)
    out = args.root / "manifest.json"
    out.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest["counts"], indent=2))


if __name__ == "__main__":
    main()

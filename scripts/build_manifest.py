#!/usr/bin/env python3
"""Generate manifest.json for outsmartchad/beyblade-x-open-3d from models/."""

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


def main():
    assets = []
    specs = [
        ("ratchets", "ratchet", "tier1-parametric-cad"),
        ("bits", "bit", "tier1-parametric-cad"),
        ("blades-clean", "blade-clean", "dgx-spark-trellis2-hybrid-cad"),
    ]
    for folder, category, generator in specs:
        d = ROOT / "models" / folder
        if not d.exists():
            continue
        for glb in sorted(d.glob("*.glb")):
            usdz = glb.with_suffix(".usdz")
            if not usdz.exists():
                continue
            slug = glb.stem
            if category == "ratchet":
                code = slug.removeprefix("ratchet-").upper()
            elif category == "bit":
                code = slug.removeprefix("bit-").upper()
            else:
                code = slug.removesuffix("-clean").upper()
            st = glb_stats(glb)
            usdz_bytes = usdz.read_bytes()
            assets.append({
                "slug": slug,
                "code": code,
                "category": category,
                "generator": generator,
                "glb": str(glb.relative_to(ROOT)),
                "usdz": str(usdz.relative_to(ROOT)),
                "usdz_bytes": len(usdz_bytes),
                "usdz_sha256": hashlib.sha256(usdz_bytes).hexdigest(),
                **st,
            })

    manifest = {
        "schemaVersion": 1,
        "license": {"code": "MIT", "assets": "CC-BY-4.0"},
        "cleanRoom": True,
        "counts": {
            "total": len(assets),
            "ratchets": sum(1 for a in assets if a["category"] == "ratchet"),
            "bits": sum(1 for a in assets if a["category"] == "bit"),
            "bladesClean": sum(1 for a in assets if a["category"] == "blade-clean"),
        },
        "assets": assets,
    }
    out = ROOT / "manifest.json"
    out.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest["counts"], indent=2))


if __name__ == "__main__":
    main()

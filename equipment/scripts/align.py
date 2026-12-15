"""Validate and align Studio's rotation axis with concentric GLB features.

The socket or bore provides a datum independent of asymmetric
bounds. Keep authored module datums and assets with no independent references.
"""

import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JOINTS = (
    ("08c_Socket_Backing", "Cavity"),
    ("Socket_rim", "Track", "Bore"),
    ("Hollow_stem", "Locking_lip", "Internal_step"),
    ("Integrated_socket", "Lock_track"),
    ("Neutral_insert.001", "Neutral_insert", "Obsidian_Neon_yellow_opaque_polymer"),
)


def axis(asset):
    with (ROOT / asset["glb"]).open("rb") as stream:
        header = stream.read(20)
        doc = json.loads(stream.read(struct.unpack_from("<I", header, 12)[0]))
    if any(
        set(n) & {"matrix", "translation", "rotation", "scale"} for n in doc["nodes"]
    ):
        raise ValueError(f"Unexpected transforms in {asset['slug']}")
    meshes = {m["name"]: m["primitives"] for m in doc["meshes"]}
    for group in JOINTS:
        if not all(name in meshes for name in group):
            continue
        centers = []
        for name in group:
            positions = [
                doc["accessors"][p["attributes"]["POSITION"]] for p in meshes[name]
            ]
            centers.append(
                [
                    500
                    * (
                        min(a["min"][i] for a in positions)
                        + max(a["max"][i] for a in positions)
                    )
                    for i in (0, 2)
                ]
            )
        if any(math.dist(c, centers[0]) > 0.005 for c in centers):
            raise ValueError(f"Joint disagreement in {asset['slug']}: {centers}")
        x, z = centers[0]
        return [round(-x, 5) or 0, 0, round(-z, 5) or 0]
    return None


def main():
    path = ROOT / "studio/parts.json"
    parts = json.loads(path.read_text())
    changed, verified = 0, 0
    for row in json.loads((ROOT / "manifest.json").read_text())["assets"]:
        if row["category"] not in ("blade-clean", "ratchet", "bit"):
            continue
        datum = axis(row)
        if datum is None:
            continue
        verified += 1
        fit = parts[row["slug"]]
        if math.dist(datum, fit.get("datum", [0, 0, 0])) > 0.0005:
            changed += 1
            fit["datum"] = datum
    print(f"{verified} concentric datums verified, {changed} offsets to update")
    if changed:
        if "--write" not in sys.argv:
            raise SystemExit("Run align.py --write to update offsets.")
        path.write_text(json.dumps(parts, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()

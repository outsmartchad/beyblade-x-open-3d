"""Rebuild the detailed Blender ratchets and bits to a separate directory."""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from studio import empty_scene, inspect_meshes, package
from parts import RATCHETS, ratchet
from bits import COLOURS, bit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    parser.add_argument("--code", action="append", help="Select a part code, repeatable. Default: all.")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = args.out.resolve()
    if out.is_relative_to(HERE.parents[1] / "models"):
        parser.error("Use a separate directory to preserve the published catalog.")
    codes = list(dict.fromkeys(c.upper() for c in args.code)) if args.code else [*RATCHETS, *COLOURS]
    for code in codes:
        if code not in RATCHETS and code not in COLOURS:
            parser.error(f"Unknown part {code}")
    for code in codes:
        empty_scene()
        category, build = ("ratchet", ratchet) if code in RATCHETS else ("bit", bit)
        slug = f"{category}-{code.lower()}"
        folder = out / slug
        folder.mkdir(exist_ok=False, parents=True)
        specs = build(code)
        specs.update(inspect_meshes())
        specs["sha256"] = package(folder)
        for fmt in ("glb", "usdz"):
            (folder / f"model.{fmt}").rename(folder / f"{slug}.{fmt}")
        (folder / "specs.json").write_text(json.dumps(specs, indent=2) + "\n")
        print(slug, specs["triangles"], "triangles", flush=True)


if __name__ == "__main__":
    main()

"""Run with Blender in background. No network or local photo dependencies."""

from pathlib import Path
import json
import argparse
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "generators"))
import solid
from stadium import stadium
from court import make


def export(folder, row):
    slug = row["slug"]
    solid.clear()
    if row["category"] == "stadium":
        c = make(row["layout"])
        stadium(c, row)
        (folder / "courts" / (row["layout"] + ".json")).write_text(
            json.dumps(c, separators=(",", ":")) + "\n"
        )
    else:
        from tools3d import build

        build(row)
    solid.finish(row.get("spin") == "left")
    stem = folder / "models" / slug
    if bpy.ops.export_scene.gltf(
        filepath=str(stem) + ".glb",
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    ) != {"FINISHED"}:
        raise RuntimeError("GLB export failed")
    if bpy.ops.wm.usd_export(
        filepath=str(stem) + ".usdz",
        selected_objects_only=True,
        export_textures_mode="NEW",
        overwrite_textures=True,
        generate_materialx_network=False,
        convert_orientation=True,
        export_global_up_selection="Y",
        export_global_forward_selection="NEGATIVE_Z",
        export_lights=False,
        export_cameras=False,
        root_prim_path="/Equipment",
    ) != {"FINISHED"}:
        raise RuntimeError("USD export failed")
    print("EXPORTED", slug, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT)
    parser.add_argument(
        "--catalog", type=Path, default=ROOT / "catalog" / "products.json"
    )
    parser.add_argument("slug", nargs="*")
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    for sub in ("courts", "models"):
        (args.out / sub).mkdir(exist_ok=True, parents=True)
    rows = json.loads(args.catalog.read_text())
    missing = set(args.slug) - {r["slug"] for r in rows}
    if missing:
        raise SystemExit(f"Unrecognized editions: {sorted(missing)}")
    for r in rows:
        if not args.slug or r["slug"] in args.slug:
            export(args.out.resolve(), r)

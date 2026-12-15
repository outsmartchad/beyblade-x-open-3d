"""Generate transparent catalogue thumbnails from exported glTF files."""

import argparse
from pathlib import Path
import sys
import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--size", type=int, default=512)
parser.add_argument("--samples", type=int, default=8)
parser.add_argument("--angle", type=float, nargs=3, default=(0.66, -1, 1.11))
parser.add_argument("models", type=Path, nargs="+")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
args.out.mkdir(parents=True, exist_ok=True)


def render(file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(file.resolve()))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 14
    scene.cycles.max_bounces = 5
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Softbox")
    scene.world.color = (0.48, 0.55, 0.69)
    vertices = [
        o.matrix_world @ v.co
        for o in scene.objects
        if o.type == "MESH"
        for v in o.data.vertices
    ]
    direction = Vector(args.angle).normalized()
    q = (-direction).to_track_quat("-Z", "Y")
    coords = [q.inverted() @ v for v in vertices]
    lo = Vector(min(v[i] for v in coords) for i in range(3))
    hi = Vector(max(v[i] for v in coords) for i in range(3))
    target = q @ ((lo + hi) * 0.5)
    scale = max((hi - lo).x, (hi - lo).y)
    bpy.ops.object.camera_add(location=target + direction * scale * 3.4)
    cam = bpy.context.object
    cam.rotation_euler = q.to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale * 1.12
    cam.data.clip_start = 0.001
    scene.camera = cam
    for pos, size, power, color in [
        ((-1.1, -0.9, 1.7), 1.5, 82, (1.0, 0.96, 0.91)),
        ((1.2, -0.2, 0.65), 1.2, 36, (0.80, 0.9, 1.0)),
        ((-0.2, 1.1, 0.88), 1.1, 62, (0.92, 0.98, 1.0)),
    ]:
        loc = target + Vector(pos) * scale
        bpy.ops.object.light_add(type="AREA", location=loc)
        light = bpy.context.object
        light.data.color = color
        light.data.shape = "DISK"
        light.data.size = scale * size
        light.data.energy = power * scale * scale
        light.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str((args.out / (file.stem + ".png")).resolve())
    bpy.ops.render.render(write_still=True)


for file in args.models:
    render(file)

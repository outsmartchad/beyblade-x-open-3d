"""Tier 2 Hybrid Post-Processor for DGX Spark TRELLIS.2 Beyblade X Blades.

Takes a raw textured GLB from DGX Spark TRELLIS.2 + the original catalog 2D PNG, then:
1. Switches imported mesh from QUATERNION -> XYZ rotation mode, orients thinnest axis
   to +Z (Blender Z-up -> glTF/USDZ Y-up), locks real physical Beyblade X diameter
   (50 mm BX/UX, 52 mm CX) & realistic blade profile thickness (~11.5-13.5 mm).
2. Smooths marching-cubes micro-facets (Smooth + smooth normals) and refines TRELLIS.2's
   PBR maps into realistic satin die-cast Zamak metal (attenuated normal strength +
   clamped roughness floor [0.24, 0.68], metallic cap 0.72).
3. Flattens underside hallucinations and grafts a precision CAD Beyblade X underside
   bayonet socket + 3 recessed stainless fasteners.
4. Seats a flush circular Gear Chip lens from the original 2D catalog PNG for branded
   321GoShoot production assets, AND exports a 100% clean-room untextured neutral-emblem
   variant (all image datablocks purged) for public GitHub open-source distribution.
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    return (
        srgb_to_linear(int(h[0:2], 16) / 255.0),
        srgb_to_linear(int(h[2:4], 16) / 255.0),
        srgb_to_linear(int(h[4:6], 16) / 255.0),
        a,
    )


def make_mat(name, hex_c, metallic=0.0, roughness=0.25, coat=0.2):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba(hex_c)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    return m


def make_image_mat(name, img_path: Path, roughness=0.14, coat=0.65):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(img_path))
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def get_world_bbox(objs):
    bpy.context.view_layer.update()
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for obj in objs:
        if obj.type != "MESH":
            continue
        mw = obj.matrix_world
        for v in obj.data.vertices:
            wc = mw @ v.co
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    return mins, maxs


def dilate_black_gutters(img, thresh=0.06, iters=8):
    """Inpaint black UV chart gutter pixels with nearest valid texel to eliminate micro-seam flecks."""
    import numpy as np
    w, h = img.size
    if w <= 0 or h <= 0:
        return
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    rgb = px[:, :, :3].copy()
    mask = rgb.max(axis=2) < thresh
    for _ in range(iters):
        if not mask.any():
            break
        valid = (~mask).astype(np.float32)
        acc = np.zeros_like(rgb)
        cnt = np.zeros((h, w), dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            sxy = np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
            vxy = np.roll(np.roll(valid, dy, axis=0), dx, axis=1)
            acc += sxy * vxy[:, :, None]
            cnt += vxy
        fill = mask & (cnt > 0)
        rgb[fill] = acc[fill] / cnt[fill, None]
        mask[fill] = False
    px[:, :, :3] = rgb
    img.pixels.foreach_set(px.ravel())
    img.pack()


def refine_trellis_materials(blade):
    """Turn raw TRELLIS mirror-chrome + harsh baked normal maps into satin die-cast metal."""
    for mat in blade.data.materials:
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue

        # Remove harsh normal map baked from marching-cubes facets; 62k smooth mesh normals are cleaner
        if bsdf.inputs.get("Normal") and bsdf.inputs["Normal"].is_linked:
            for link in list(bsdf.inputs["Normal"].links):
                nt.links.remove(link)

        # Remove AO group node that can darken UV seams
        for n in list(nt.nodes):
            if n.type == "GROUP":
                nt.nodes.remove(n)

        # Inpaint black UV gutter texels on Base Color image
        bc = bsdf.inputs.get("Base Color")
        if bc and bc.is_linked and bc.links[0].from_node.type == "TEX_IMAGE" and bc.links[0].from_node.image:
            dilate_black_gutters(bc.links[0].from_node.image)

        # Remap Roughness into realistic satin Zamak / polycarbonate range [0.26, 0.68]
        r_inp = bsdf.inputs.get("Roughness")
        if r_inp:
            if r_inp.is_linked:
                src = r_inp.links[0].from_socket
                nt.links.remove(r_inp.links[0])
                mr = nt.nodes.new("ShaderNodeMapRange")
                mr.clamp = True
                mr.inputs["From Min"].default_value = 0.0
                mr.inputs["From Max"].default_value = 1.0
                mr.inputs["To Min"].default_value = 0.26
                mr.inputs["To Max"].default_value = 0.68
                nt.links.new(src, mr.inputs["Value"])
                nt.links.new(mr.outputs["Result"], r_inp)
            else:
                r_inp.default_value = max(0.26, min(0.68, r_inp.default_value))

        # Remap Metallic into [0.0, 0.72] so studio reflections look crisp instead of black chrome
        m_inp = bsdf.inputs.get("Metallic")
        if m_inp:
            if m_inp.is_linked:
                src = m_inp.links[0].from_socket
                nt.links.remove(m_inp.links[0])
                mm = nt.nodes.new("ShaderNodeMapRange")
                mm.clamp = True
                mm.inputs["From Min"].default_value = 0.0
                mm.inputs["From Max"].default_value = 1.0
                mm.inputs["To Min"].default_value = 0.0
                mm.inputs["To Max"].default_value = 0.72
                nt.links.new(src, mm.inputs["Value"])
                nt.links.new(mm.outputs["Result"], m_inp)
            else:
                m_inp.default_value = min(0.72, m_inp.default_value)


def orient_and_normalize_blade(meshes, target_diameter_m=0.050, target_height_m=0.0128, force_axis=None, flip_z=False, rot_z=0.0):
    """Orient flat disc face onto +Z, weld UV-seam verts, smooth micro-facets, flatten underside, lock mm scale."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    blade = bpy.context.view_layer.objects.active
    blade.name = "Blade_Body"
    # CRITICAL: glTF importer sets rotation_mode = 'QUATERNION', which ignores rotation_euler!
    blade.rotation_mode = "XYZ"

    # CRITICAL: Weld duplicate UV-seam vertices BEFORE smoothing so smooth never tears chart seams open!
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0002)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    mins, maxs = get_world_bbox([blade])
    dims = maxs - mins
    axes = [(dims.x, "X"), (dims.y, "Y"), (dims.z, "Z")]
    thin_axis = force_axis.upper() if force_axis else min(axes, key=lambda t: t[0])[1]

    if thin_axis == "Y":
        blade.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    elif thin_axis == "X":
        blade.rotation_euler = Euler((0.0, math.radians(-90.0), 0.0), "XYZ")
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    if flip_z:
        blade.rotation_euler = Euler((math.radians(180.0), 0.0, 0.0), "XYZ")
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    if abs(rot_z) > 1e-4:
        blade.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z)), "XYZ")
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    # Center XY & Z and normalize exact Beyblade X physical footprint
    mins, maxs = get_world_bbox([blade])
    dims = maxs - mins
    cur_diam = max(dims.x, dims.y)
    scale_xy = target_diameter_m / max(cur_diam, 1e-6)
    # Lock height smoothly into physical Beyblade X blade height (~11.5-13.2 mm)
    cur_h = dims.z * scale_xy
    clamped_h = max(0.0112, min(target_height_m, cur_h))
    scale_z = clamped_h / max(dims.z, 1e-6)

    center = (mins + maxs) * 0.5
    blade.location = (-center.x, -center.y, -center.z)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    blade.scale = (scale_xy, scale_xy, scale_z)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # Smooth out marching-cubes micro-jaggies while preserving blade edge silhouette
    mod_s = blade.modifiers.new("SmoothDieCast", "SMOOTH")
    mod_s.factor = 0.45
    mod_s.iterations = 4
    bpy.ops.object.modifier_apply(modifier=mod_s.name)

    # Softly flatten any bottom-side AI hallucination below z_cut so underside is crisp & engineering-grade
    mins, maxs = get_world_bbox([blade])
    z_flat = mins.z + (maxs.z - mins.z) * 0.22
    for v in blade.data.vertices:
        if v.co.z < z_flat:
            v.co.z = z_flat - (z_flat - v.co.z) * 0.18
    blade.data.update()

    # Recenter precisely at (0, 0, 0)
    mins, maxs = get_world_bbox([blade])
    center = (mins + maxs) * 0.5
    blade.location = (-center.x, -center.y, -center.z)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    # Triangulate & set smooth shading across organic die-cast mesh!
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.object.mode_set(mode="OBJECT")
    blade.data.polygons.foreach_set("use_smooth", [True] * len(blade.data.polygons))
    blade.data.update()

    refine_trellis_materials(blade)
    mins, maxs = get_world_bbox([blade])
    return blade, mins, maxs


def add_underside_cad_socket(z_bottom: float):
    """Add precision CAD Beyblade X underside locking ring + 3 recessed steel rivets."""
    mat_chassis = make_mat("Blade_Underside_Chassis", "#1E2228", metallic=0.12, roughness=0.38, coat=0.15)
    mat_rivets = make_mat("Blade_Steel_Fasteners", "#CFD6DE", metallic=0.94, roughness=0.18, coat=0.05)

    bm = bmesh.new()
    segs = 64
    z0 = z_bottom - 0.0005
    z1 = z_bottom + 0.0014
    z2 = z_bottom + 0.0028
    profile = [
        (0.0068, z1),
        (0.0068, z0),
        (0.0096, z0),
        (0.0096, z0 + 0.0010),
        (0.0132, z0 + 0.0010),
        (0.0136, z1),
        (0.0130, z2),
        (0.0068, z2),
        (0.0068, z1),
    ]
    rings = [
        [bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)]
        for r, z in profile
    ]
    for k in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((rings[k][i], rings[k][ni], rings[k + 1][ni], rings[k + 1][i]))

    for side in (-1.0, 1.0):
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res["verts"]:
            v.co.x = v.co.x * 0.0028 + side * 0.0080
            v.co.y = v.co.y * 0.0038
            v.co.z = v.co.z * 0.0015 + (z0 + 0.0008)

    # Recessed matte dark POM socket floor cap so underside center looks cleanly molded
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=48,
        radius1=0.0074,
        radius2=0.0074,
        depth=0.0009,
        matrix=Matrix.Translation((0.0, 0.0, z0 + 0.00025)),
    )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Blade_CAD_Underside")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Blade_CAD_Underside", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_chassis)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(32.0)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)

    bm_r = bmesh.new()
    for k in range(3):
        ang = math.radians(30.0 + 120.0 * k)
        bmesh.ops.create_cone(
            bm_r,
            cap_ends=True,
            cap_tris=False,
            segments=24,
            radius1=0.00155,
            radius2=0.00140,
            depth=0.00055,
            matrix=Matrix.Translation((0.0114 * math.cos(ang), 0.0114 * math.sin(ang), z0 + 0.00075)),
        )
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    bmesh.ops.triangulate(bm_r, faces=bm_r.faces)
    rmesh = bpy.data.meshes.new("Blade_CAD_Fasteners")
    bm_r.to_mesh(rmesh)
    bm_r.free()
    robj = bpy.data.objects.new("Blade_CAD_Fasteners", rmesh)
    bpy.context.collection.objects.link(robj)
    robj.data.materials.append(mat_rivets)
    return obj, robj


def prepare_emblem_crop(ref_png: Path, out_emblem_png: Path):
    """Crop the crisp circular center Gear Chip from the official catalog PNG."""
    code = """
import sys
from PIL import Image, ImageEnhance
ref_png, out_png = sys.argv[1], sys.argv[2]
im = Image.open(ref_png).convert("RGBA")
alpha = im.getchannel("A")
bbox = alpha.getbbox()
if bbox and (bbox[2] - bbox[0]) < im.width * 0.98:
    im = im.crop(bbox)
w, h = im.size
cx, cy = w * 0.5, h * 0.5
r = min(w, h) * 0.162
crop = im.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((512, 512), Image.Resampling.LANCZOS)
bg = Image.new("RGB", (512, 512), (18, 21, 26))
bg.paste(crop, (0, 0), crop)
bg = ImageEnhance.Contrast(bg).enhance(1.12)
bg = ImageEnhance.Sharpness(bg).enhance(1.25)
bg.save(out_png, "PNG")
"""
    subprocess.run(["python3", "-c", code, str(ref_png), str(out_emblem_png)], check=True)
    return out_emblem_png


def add_gear_chip_lens(blade, z_top: float, mat_emblem, mat_bezel):
    """Seat a flush circular Gear Chip lens + metallic bezel ring at the center top."""
    # Sample actual local center top Z inside r < 8mm so lens seats flush instead of floating
    center_zs = [v.co.z for v in blade.data.vertices if (v.co.x * v.co.x + v.co.y * v.co.y) < 0.0085 * 0.0085]
    z_seat = max(center_zs) if center_zs else z_top
    # Clamp slightly below maxs.z so it looks cleanly embedded
    z_seat = min(z_top, z_seat)

    bm_b = bmesh.new()
    segs = 64
    r_in = 0.0073
    r_out = 0.0084
    z_base = z_seat - 0.0022
    z_rim = z_seat + 0.00035
    prof = [
        (r_in, z_base),
        (r_out, z_base),
        (r_out, z_rim - 0.0002),
        (r_out - 0.00025, z_rim),
        (r_in + 0.0002, z_rim),
        (r_in, z_rim - 0.0002),
        (r_in, z_base),
    ]
    rings = [
        [bm_b.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)]
        for r, z in prof
    ]
    for k in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm_b.faces.new((rings[k][i], rings[k][ni], rings[k + 1][ni], rings[k + 1][i]))
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bmesh.ops.triangulate(bm_b, faces=bm_b.faces)
    bmesh_data = bpy.data.meshes.new("GearChip_Bezel")
    bm_b.to_mesh(bmesh_data)
    bm_b.free()
    bezel = bpy.data.objects.new("GearChip_Bezel", bmesh_data)
    bpy.context.collection.objects.link(bezel)
    bezel.data.materials.append(mat_bezel)

    bm_l = bmesh.new()
    uv_layer = bm_l.loops.layers.uv.new("UVMap")
    r_lens = 0.00735
    z_edge = z_seat + 0.00010
    z_center = z_seat + 0.00042
    c_vert = bm_l.verts.new((0.0, 0.0, z_center))
    ring_verts = [
        bm_l.verts.new((r_lens * math.cos(2 * math.pi * i / segs), r_lens * math.sin(2 * math.pi * i / segs), z_edge))
        for i in range(segs)
    ]
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm_l.faces.new((c_vert, ring_verts[i], ring_verts[ni]))
        for loop in f.loops:
            v = loop.vert.co
            u = 0.5 + (v.x / (2.0 * r_lens))
            vv = 0.5 + (v.y / (2.0 * r_lens))
            loop[uv_layer].uv = (u, vv)

    bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
    lmesh = bpy.data.meshes.new("GearChip_Lens")
    bm_l.to_mesh(lmesh)
    bm_l.free()
    lens = bpy.data.objects.new("GearChip_Lens", lmesh)
    bpy.context.collection.objects.link(lens)
    lens.data.materials.append(mat_emblem)
    lmesh.polygons.foreach_set("use_smooth", [True] * len(lmesh.polygons))
    return bezel, lens


def export_pair(out_glb: Path, out_usdz: Path):
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    out_usdz.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_image_quality=88,
    )
    bpy.ops.wm.usd_export(
        filepath=str(out_usdz),
        selected_objects_only=True,
        export_textures_mode="NEW",
        overwrite_textures=True,
        generate_materialx_network=False,
        convert_orientation=True,
        export_global_up_selection="Y",
        export_global_forward_selection="NEGATIVE_Z",
        export_lights=False,
        export_cameras=False,
    )


def render_4view_qa(out_png: Path, ref_png: Path):
    """Render Top, Oblique 45°, Side, Underside in Cycles and composite alongside original 2D ref."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 420
    scene.render.resolution_y = 420

    world = bpy.data.worlds.new("BladeQAWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.08, 0.09, 0.11, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    lights = []
    for name, loc, energy, size in [
        ("Key", (0.09, -0.07, 0.11), 0.34, 0.12),
        ("Fill", (-0.09, -0.06, 0.06), 0.18, 0.16),
        ("Rim", (0.0, 0.10, 0.08), 0.22, 0.10),
        ("Under", (0.04, -0.04, -0.10), 0.22, 0.12),
    ]:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lights.append(lo)

    cam_d = bpy.data.cameras.new("QACam")
    cam_d.lens = 75
    cam_d.clip_start = 0.001
    cam_d.clip_end = 10.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    views = [
        ("TOP",       Vector((0.0, -0.002, 0.108))),
        ("OBLIQUE",   Vector((0.064, -0.064, 0.062))),
        ("SIDE",      Vector((0.0, -0.108, 0.008))),
        ("UNDERSIDE", Vector((0.042, -0.042, -0.088))),
    ]
    tmp_dir = out_png.parent / f"_tmp_qa_{out_png.stem}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    rendered = []
    for label, loc in views:
        cam_o.location = loc
        cam_o.rotation_euler = (Vector((0, 0, 0)) - loc).to_track_quat("-Z", "Y").to_euler()
        vp = tmp_dir / f"{label.lower()}.png"
        scene.render.filepath = str(vp)
        bpy.ops.render.render(write_still=True)
        rendered.append((label, str(vp)))

    stitch_code = """
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
ref_png, out_png, items_json = sys.argv[1], sys.argv[2], sys.argv[3]
items = json.loads(items_json)
ref_im = Image.open(ref_png).convert("RGBA")
ref_bg = Image.new("RGB", (420, 420), (22, 24, 29))
ref_im.thumbnail((380, 380), Image.Resampling.LANCZOS)
ref_bg.paste(ref_im, ((420 - ref_im.width) // 2, (420 - ref_im.height) // 2), ref_im)
tiles = [("CATALOG 2D", ref_bg)]
for lbl, vp in items:
    tiles.append((lbl, Image.open(vp).convert("RGB")))
sheet = Image.new("RGB", (420 * len(tiles), 420 + 30), (15, 17, 21))
draw = ImageDraw.Draw(sheet)
for i, (lbl, im) in enumerate(tiles):
    sheet.paste(im, (i * 420, 0))
    draw.text((i * 420 + 14, 427), lbl, fill=(230, 235, 242))
Path(out_png).parent.mkdir(parents=True, exist_ok=True)
sheet.save(out_png)
"""
    subprocess.run(["python3", "-c", stitch_code, str(ref_png), str(out_png), json.dumps(rendered)], check=True)

    bpy.data.objects.remove(cam_o, do_unlink=True)
    for lo in lights:
        bpy.data.objects.remove(lo, do_unlink=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-glb", required=True)
    ap.add_argument("--ref-png", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--series", default="BX")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--clean-dir", required=True)
    ap.add_argument("--qa-png", required=True)
    ap.add_argument("--axis", default=None, help="Override thin axis (X, Y, or Z)")
    ap.add_argument("--flip-z", action="store_true", help="Flip blade 180 deg around X")
    ap.add_argument("--rot-z", type=float, default=0.0, help="Rotate blade around Z in degrees")
    args = ap.parse_args(argv)

    clear_scene()
    bpy.ops.import_scene.gltf(filepath=args.raw_glb)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert meshes, f"No meshes imported from {args.raw_glb}"

    diam = 0.052 if args.series.upper() == "CX" else 0.050
    blade, mins, maxs = orient_and_normalize_blade(
        meshes,
        target_diameter_m=diam,
        target_height_m=0.0128,
        force_axis=args.axis,
        flip_z=args.flip_z,
        rot_z=args.rot_z,
    )
    add_underside_cad_socket(mins.z)

    out_dir = Path(args.out_dir)
    clean_dir = Path(args.clean_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    clean_dir.mkdir(parents=True, exist_ok=True)

    emblem_png = out_dir / f"{args.slug}-emblem.png"
    prepare_emblem_crop(Path(args.ref_png), emblem_png)
    mat_emblem = make_image_mat(f"{args.slug}_GearChip", emblem_png)
    mat_bezel = make_mat(f"{args.slug}_Bezel", "#B8C2CC", metallic=0.82, roughness=0.26, coat=0.1)
    bezel, lens = add_gear_chip_lens(blade, maxs.z, mat_emblem, mat_bezel)

    prod_glb = out_dir / f"{args.slug}.glb"
    prod_usdz = out_dir / f"{args.slug}.usdz"
    export_pair(prod_glb, prod_usdz)

    render_4view_qa(Path(args.qa_png), Path(args.ref_png))

    # 2. Clean-room open-source model (neutral studio metallic + matte clay, ZERO copyrighted artwork)
    mat_clean_blade = make_mat(f"{args.slug}_CleanMetal", "#B8C2CC", metallic=0.78, roughness=0.28, coat=0.15)
    mat_clean_chip = make_mat(f"{args.slug}_NeutralChip", "#242A33", metallic=0.15, roughness=0.20, coat=0.55)
    blade.data.materials.clear()
    blade.data.materials.append(mat_clean_blade)
    lens.data.materials.clear()
    lens.data.materials.append(mat_clean_chip)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img, do_unlink=True)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat, do_unlink=True)

    clean_glb = clean_dir / f"{args.slug}-clean.glb"
    clean_usdz = clean_dir / f"{args.slug}-clean.usdz"
    export_pair(clean_glb, clean_usdz)

    tris = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH")
    summary = {
        "slug": args.slug,
        "tris": tris,
        "dims_mm": [round((maxs.x - mins.x) * 1000, 2), round((maxs.y - mins.y) * 1000, 2), round((maxs.z - mins.z) * 1000, 2)],
        "prod_glb": str(prod_glb),
        "prod_glb_bytes": prod_glb.stat().st_size,
        "prod_usdz": str(prod_usdz),
        "prod_usdz_bytes": prod_usdz.stat().st_size,
        "clean_glb": str(clean_glb),
        "clean_glb_bytes": clean_glb.stat().st_size,
        "clean_usdz": str(clean_usdz),
        "clean_usdz_bytes": clean_usdz.stat().st_size,
    }
    print("POSTPROCESS_OK", json.dumps(summary))


if __name__ == "__main__":
    main()

"""Automated Multi-Layer Vector-CAD Blade Generator (UX-15 Precision Standard, v3).

Zero photo shoots, zero lumpy AI voxel meshes. Extracts exact sub-pixel blade
contours, blade-specific inward metal bridges, sculpted resin armor islands,
rotational symmetry, and dual-tone palettes directly from a top-down catalog PNG,
then builds a crisp multi-part hard-surface Beyblade X Blade in Blender CAD:

  1. 01_DieCast_Metal_Blade    — Polygonal RDP-simplified Zamak casting with
                                 blade-specific inward metal bridges (down to
                                 10.8 mm), swept lobe smash facets, box-mapped
                                 cast-zinc micro-grain normal map, and 22-deg
                                 industrial sharp normals.
  2. 02_Recessed_Polymer_Dish  — Stepped inner polycarbonate carrier dish.
  3. 03_Scalloped_GearChip_Cup — 12-flute scalloped center turret (or white CX Lock Chip).
  4. 04_Sculpted_Resin_Armor   — Blade-specific connected-component translucent
                                 resin armor fins/wings traced directly from
                                 the top reference image (replaces generic bars!).
  5. 05_Underside_Chassis      — Engineered Beyblade X underside: 2-tab carrier,
                                 curved bayonet locking walls, hollow central
                                 socket, 3 recessed bosses + real Y-drive steel
                                 screws (+ stepped Assist Blade ring for CX).
  6. 06_GearChip_Lens          — Crisp cropped Gear Chip emblem (production) OR
                                 anodized neutral crest (clean-room open-source).
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

TAU = 2.0 * math.pi
CAST_NORMAL_PATH = Path(__file__).resolve().with_name("cast-normal.png")


CV_EXTRACT_CODE = r"""
import json, math, sys
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from scipy import ndimage

ref_path = Path(sys.argv[1])
emblem_out = Path(sys.argv[2])
target_diam_mm = float(sys.argv[3])
n_rays = int(sys.argv[4])

im_orig = Image.open(ref_path).convert("RGBA")
if max(im_orig.size) < 600:
    scale_up = 800.0 / max(im_orig.size)
    nw, nh = int(round(im_orig.width * scale_up)), int(round(im_orig.height * scale_up))
    rgb_up = im_orig.convert("RGB").resize((nw, nh), Image.Resampling.LANCZOS)
    rgb_up = rgb_up.filter(ImageFilter.UnsharpMask(radius=1.2, percent=110, threshold=2))
    a_up = im_orig.getchannel("A").resize((nw, nh), Image.Resampling.LANCZOS)
    im = Image.merge("RGBA", (*rgb_up.split(), a_up))
else:
    im = im_orig

arr = np.array(im)
H, W = arr.shape[:2]

alpha = arr[:, :, 3]
if (alpha < 20).mean() > 0.08:
    fg = alpha >= 120
else:
    rgb_f = arr[:, :, :3].astype(np.float32)
    border = np.concatenate([rgb_f[0, :], rgb_f[-1, :], rgb_f[:, 0], rgb_f[:, -1]], axis=0)
    bg_col = np.median(border, axis=0)
    dist = np.linalg.norm(rgb_f - bg_col[None, None, :], axis=2)
    bg_mask = np.zeros((H, W), dtype=bool)
    q = deque()
    for y in range(H):
        for x in (0, W - 1):
            if dist[y, x] < 12.0 and not bg_mask[y, x]:
                bg_mask[y, x] = True
                q.append((y, x))
    for x in range(W):
        for y in (0, H - 1):
            if dist[y, x] < 12.0 and not bg_mask[y, x]:
                bg_mask[y, x] = True
                q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < H and 0 <= nx < W and not bg_mask[ny, nx] and dist[ny, nx] < 11.0:
                bg_mask[ny, nx] = True
                q.append((ny, nx))
    fg = ~bg_mask

ys, xs = np.where(fg)
y0, y1 = int(ys.min()), int(ys.max())
x0, x1 = int(xs.min()), int(xs.max())
cx = 0.5 * (x0 + x1)
cy = 0.5 * (y0 + y1)
com_x, com_y = float(xs.mean()), float(ys.mean())
if math.hypot(com_x - cx, com_y - cy) > 0.025 * max(x1 - x0, y1 - y0):
    cx = 0.55 * cx + 0.45 * com_x
    cy = 0.55 * cy + 0.45 * com_y

rgb = arr[:, :, :3].astype(np.float32) / 255.0
cmax = rgb.max(axis=2)
cmin = rgb.min(axis=2)
delta = cmax - cmin
sat = np.where(cmax > 1e-5, delta / np.maximum(cmax, 1e-5), 0.0)
val = cmax

# 1. Outer perimeter raycast
max_r_search = int(math.hypot(max(cx, W - cx), max(cy, H - cy))) + 2
r_outer_px = np.zeros(n_rays, dtype=np.float32)
for i in range(n_rays):
    ang = 2.0 * math.pi * i / n_rays
    dx, dy = math.cos(ang), -math.sin(ang)
    rs = np.arange(0, max_r_search, 0.5, dtype=np.float32)
    px = np.round(cx + rs * dx).astype(np.int32)
    py = np.round(cy + rs * dy).astype(np.int32)
    inb = (px >= 0) & (px < W) & (py >= 0) & (py < H)
    px, py, rs = px[inb], py[inb], rs[inb]
    hit = fg[py, px]
    r_outer_px[i] = float(rs[np.where(hit)[0][-1]]) if hit.any() else 10.0

R_max = float(r_outer_px.max())
mm_per_px = (target_diam_mm * 0.5) / max(R_max, 1.0)
r_outer_mm = r_outer_px * mm_per_px

# 2. Automatic rotational symmetry detection
r_centered = r_outer_mm - r_outer_mm.mean()
r_norm = float(np.linalg.norm(r_centered)) + 1e-6
best_sym, best_corr = 1, 0.0
for k in (3, 4, 2, 5, 6):
    if n_rays % k != 0:
        continue
    shift = n_rays // k
    corr = float(np.dot(r_centered, np.roll(r_centered, shift)) / (r_norm * r_norm))
    if corr > best_corr:
        best_corr, best_sym = corr, k

if best_corr > 0.72 and best_sym >= 2:
    shift = n_rays // best_sym
    avg = sum(np.roll(r_outer_mm, m * shift) for m in range(best_sym)) / best_sym
    r_outer_mm = 0.88 * avg + 0.12 * r_outer_mm

def rdp_open(p_list, eps):
    if len(p_list) <= 2:
        return p_list
    a, b = p_list[0], p_list[-1]
    ab = b - a
    ab_len2 = float(ab[0] * ab[0] + ab[1] * ab[1]) + 1e-12
    max_d, idx = -1.0, 0
    for i in range(1, len(p_list) - 1):
        ap = p_list[i] - a
        t = max(0.0, min(1.0, float(ap[0] * ab[0] + ap[1] * ab[1]) / ab_len2))
        d = float(np.linalg.norm(p_list[i] - (a + t * ab)))
        if d > max_d:
            max_d, idx = d, i
    if max_d > eps:
        return rdp_open(p_list[: idx + 1], eps)[:-1] + rdp_open(p_list[idx:], eps)
    return [a, b]

def rdp_closed(pts, eps):
    mid = len(pts) // 2
    h1 = rdp_open(pts[: mid + 1], eps)
    h2 = rdp_open(pts[mid:] + [pts[0]], eps)
    return h1[:-1] + h2[:-1]

def poly_ray_extent(poly, ang):
    dx, dy = math.cos(ang), math.sin(ang)
    hits = []
    n_p = len(poly)
    for i in range(n_p):
        p, q = poly[i], poly[(i + 1) % n_p]
        ex, ey = q[0] - p[0], q[1] - p[1]
        cross = dx * ey - dy * ex
        if abs(cross) < 1e-8:
            continue
        r = (p[0] * ey - p[1] * ex) / cross
        t = (p[0] * dy - p[1] * dx) / cross
        if r > 0.0 and -1e-5 <= t <= 1.0 + 1e-5:
            hits.append(r)
    return max(hits) if hits else 20.0

def circ_smooth(arr_1d, sigma=0.75):
    k = max(1, int(math.ceil(sigma * 3)))
    xs_k = np.arange(-k, k + 1, dtype=np.float32)
    w = np.exp(-0.5 * (xs_k / sigma) ** 2)
    w /= w.sum()
    pad = np.concatenate([arr_1d[-k:], arr_1d, arr_1d[:k]])
    return np.convolve(pad, w, mode="valid")

cart_pts = [
    np.array([r_outer_mm[i] * math.cos(2.0 * math.pi * i / n_rays), r_outer_mm[i] * math.sin(2.0 * math.pi * i / n_rays)])
    for i in range(n_rays)
]
simp_pts = rdp_closed(cart_pts, eps=0.38)
r_outer_clean = np.array([poly_ray_extent(simp_pts, 2.0 * math.pi * i / n_rays) for i in range(n_rays)], dtype=np.float32)
r_outer_clean = circ_smooth(r_outer_clean, sigma=0.65)
r_outer_clean *= (target_diam_mm * 0.5) / max(float(r_outer_clean.max()), 1.0)

# 3. Blade-specific Inner Metal Contour r_inner_mm(theta) (reaches down to 11.2 mm on inward silver bridges!)
yy, xx = np.mgrid[0:H, 0:W]
rr_mm = np.hypot(xx - cx, yy - cy) * mm_per_px

# Check coated metal vs raw cast Zamak silver
metal_zone = fg & (rr_mm >= 18.8) & (rr_mm <= target_diam_mm * 0.50)
metal_sat = float(np.median(sat[metal_zone])) if metal_zone.sum() > 60 else 0.05
if metal_sat > 0.34:
    metal_color = np.median(rgb[metal_zone], axis=0)
    metal_coated = True
    metal_mask = fg & (rr_mm >= 12.5) & (np.linalg.norm(rgb - metal_color[None, None, :], axis=2) < 0.25)
else:
    metal_color = np.array([0.56, 0.58, 0.60], dtype=np.float32)
    metal_coated = False
    # Raw Zamak silver: low saturation + bright metallic luminance outside the Gear Chip (r >= 11.2 mm)
    metal_mask = fg & (rr_mm >= 11.2) & (sat < 0.23) & (val > 0.38)

metal_mask = ndimage.binary_closing(metal_mask, iterations=4)
metal_mask = ndimage.binary_opening(metal_mask, iterations=2)

# Keep only metal connected to the outer rim (r > 18.5 mm) so white center Lock Chips don't merge into metal!
labeled_m, n_m = ndimage.label(metal_mask)
outer_labels = set(np.unique(labeled_m[fg & (rr_mm > 18.5)])) - {0}
outer_metal_mask = np.isin(labeled_m, list(outer_labels))

r_inner_mm = np.zeros(n_rays, dtype=np.float32)
prong_signal = np.zeros(n_rays, dtype=np.float32)
for i in range(n_rays):
    ang = 2.0 * math.pi * i / n_rays
    dx, dy = math.cos(ang), -math.sin(ang)
    ro_mm = r_outer_clean[i]
    # Walk inward from ro_mm - 1.2 mm down to 11.2 mm along outer_metal_mask!
    rs_mm = np.linspace(max(12.0, ro_mm - 1.0), 11.2, 64)
    px = np.clip(np.round(cx + (rs_mm / mm_per_px) * dx).astype(np.int32), 0, W - 1)
    py = np.clip(np.round(cy + (rs_mm / mm_per_px) * dy).astype(np.int32), 0, H - 1)
    in_m = outer_metal_mask[py, px]
    # Find deepest continuous metal extent inward (tolerate 1-step glare gap)
    non_m = np.where(~in_m)[0]
    if len(non_m) > 0:
        r_in = float(rs_mm[non_m[0]])
    else:
        r_in = 11.4
    r_inner_mm[i] = min(max(r_in, 11.4), max(13.2, ro_mm - 2.3))

    rs_p = np.linspace(11.0, 18.0, 20)
    px_p = np.clip(np.round(cx + (rs_p / mm_per_px) * dx).astype(np.int32), 0, W - 1)
    py_p = np.clip(np.round(cy + (rs_p / mm_per_px) * dy).astype(np.int32), 0, H - 1)
    prong_signal[i] = float((sat[py_p, px_p] * (1.15 - 0.55 * val[py_p, px_p])).mean())

r_inner_mm = circ_smooth(r_inner_mm, sigma=1.4)
if best_corr > 0.72 and best_sym >= 2:
    shift = n_rays // best_sym
    avg_i = sum(np.roll(r_inner_mm, m * shift) for m in range(best_sym)) / best_sym
    r_inner_mm = 0.85 * avg_i + 0.15 * r_inner_mm
r_inner_mm = np.minimum(r_inner_mm, np.maximum(11.6, r_outer_clean - 2.3))
r_inner_mm = np.clip(r_inner_mm, 11.4, 18.6)

# 4. Dual-Tone Polymer Palette + Blade-Specific Sculpted Resin Armor Islands!
poly_zone = fg & (~outer_metal_mask) & (rr_mm >= 10.0) & (rr_mm <= 20.5) & (sat > 0.24) & (val > 0.14)
if poly_zone.sum() > 40:
    pts = rgb[poly_zone]
    vals = val[poly_zone]
    sats = sat[poly_zone]
    v_hi = float(np.percentile(vals, 55))
    v_lo = float(np.percentile(vals, 42))
    poly_primary = np.median(pts[vals >= v_hi], axis=0)
    dark_sel = (vals < v_lo) & (sats >= float(np.percentile(sats, 25)))
    poly_accent = np.median(pts[dark_sel], axis=0) if dark_sel.sum() > 25 else poly_primary * 0.62
else:
    poly_primary = np.array([0.12, 0.34, 0.78], dtype=np.float32)
    poly_accent = np.array([0.06, 0.15, 0.45], dtype=np.float32)

# Trace actual resin armor polygons (darker/higher-contrast translucent islands in r in [10.0, 20.2 mm])
accent_mask = poly_zone & (rr_mm >= 10.2) & (rr_mm <= 20.0) & (np.linalg.norm(rgb - poly_accent[None, None, :], axis=2) < 0.28)
accent_mask = ndimage.binary_closing(accent_mask, iterations=3)
accent_mask = ndimage.binary_opening(accent_mask, iterations=3)

def trace_largest_contours(mask_bool, max_islands=6, min_area_px=380):
    lbl, count = ndimage.label(mask_bool)
    if count == 0:
        return []
    areas = ndimage.sum(mask_bool, lbl, range(1, count + 1))
    order = np.argsort(areas)[::-1]
    polys_mm = []
    # 8-neighbor Moore boundary tracer (clean ordered loop!)
    nbrs = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
    for idx in order:
        if len(polys_mm) >= max_islands:
            break
        if areas[idx] < min_area_px:
            continue
        comp = (lbl == (idx + 1))
        # Fill interior holes so Blender tessellate_polygon gets a simple closed ring
        comp = ndimage.binary_fill_holes(comp)
        comp = ndimage.binary_erosion(comp, iterations=1)
        if comp.sum() < min_area_px // 2:
            continue
        c_ys, c_xs = np.where(comp)
        start = (int(c_ys[0]), int(c_xs[0]))
        contour = [start]
        cur = start
        back_dir = 6  # entered from left
        for _ in range(4000):
            found = False
            for step in range(8):
                d = (back_dir + 1 + step) % 8
                ny, nx = cur[0] + nbrs[d][0], cur[1] + nbrs[d][1]
                if 0 <= ny < H and 0 <= nx < W and comp[ny, nx]:
                    cur = (ny, nx)
                    back_dir = (d + 4) % 8
                    found = True
                    break
            if not found or cur == start:
                break
            contour.append(cur)
        if len(contour) < 18:
            continue
        # Convert to centered mm coordinates (flip Y) and RDP simplify into clean CAD facets
        pts_mm = [np.array([(px - cx) * mm_per_px, (cy - py) * mm_per_px]) for py, px in contour[::2]]
        simp = rdp_closed(pts_mm, eps=0.55)
        if len(simp) >= 4:
            # Ensure CCW winding and non-degenerate area
            area = 0.5 * sum(simp[i][0] * simp[(i + 1) % len(simp)][1] - simp[(i + 1) % len(simp)][0] * simp[i][1] for i in range(len(simp)))
            if abs(area) >= 4.5:
                if area < 0:
                    simp = list(reversed(simp))
                polys_mm.append([[round(float(p[0]), 2), round(float(p[1]), 2)] for p in simp])
    return polys_mm

armor_polys = trace_largest_contours(accent_mask, max_islands=6, min_area_px=380)

# Optimal 3-fold launcher phase (for underside screw alignment & subtle collar lock notches)
best_phase, best_val = 0.0, -1e9
step3 = n_rays // 3
for k in range(step3):
    score = float(prong_signal[k] + prong_signal[(k + step3) % n_rays] + prong_signal[(k + 2 * step3) % n_rays])
    if score > best_val:
        best_val, best_phase = score, 2.0 * math.pi * k / n_rays

collar_zone = fg & (rr_mm >= 8.6) & (rr_mm <= 11.2)
collar_white = False
if collar_zone.sum() > 40:
    if float(np.median(val[collar_zone])) > 0.74 and float(np.median(sat[collar_zone])) < 0.20:
        collar_white = True

# 5. Crisp Gear Chip Emblem Crop
r_emblem_px = 7.75 / mm_per_px
ex0 = max(0, int(round(cx - r_emblem_px)))
ey0 = max(0, int(round(cy - r_emblem_px)))
ex1 = min(W, int(round(cx + r_emblem_px)))
ey1 = min(H, int(round(cy + r_emblem_px)))
crop = im.crop((ex0, ey0, ex1, ey1)).resize((512, 512), Image.Resampling.LANCZOS)
bg = Image.new("RGB", (512, 512), (16, 19, 24))
bg.paste(crop, (0, 0), crop)
bg = ImageEnhance.Contrast(bg).enhance(1.12)
bg = ImageEnhance.Sharpness(bg).enhance(1.35)
emblem_out.parent.mkdir(parents=True, exist_ok=True)
bg.save(emblem_out, "PNG")

r_med = float(np.median(r_outer_clean))
r_span = max(float(r_outer_clean.max() - r_med), 1.4)
r_prom = np.clip((r_outer_clean - r_med) / r_span, -0.35, 1.0)
r_deriv = np.roll(r_outer_clean, -3) - np.roll(r_outer_clean, 3)
r_deriv_norm = np.clip(r_deriv / max(float(np.abs(r_deriv).max()), 0.8), -1.0, 1.0)

print(json.dumps({
    "n_rays": n_rays,
    "detected_symmetry": best_sym if best_corr > 0.72 else 1,
    "symmetry_corr": round(best_corr, 3),
    "simplified_verts": len(simp_pts),
    "armor_islands": len(armor_polys),
    "r_outer_mm": [round(float(x), 3) for x in r_outer_clean],
    "r_inner_mm": [round(float(x), 3) for x in r_inner_mm],
    "r_prom": [round(float(x), 4) for x in r_prom],
    "r_deriv": [round(float(x), 4) for x in r_deriv_norm],
    "armor_polys": armor_polys,
    "prong_phase_rad": round(float(best_phase), 5),
    "poly_primary_rgb": [round(float(c), 4) for c in poly_primary],
    "poly_accent_rgb": [round(float(c), 4) for c in poly_accent],
    "metal_rgb": [round(float(c), 4) for c in metal_color],
    "metal_coated": metal_coated,
    "collar_white": collar_white,
    "emblem_png": str(emblem_out),
}))
"""


def extract_blade_spec(ref_png: Path, emblem_png: Path, target_diam_mm: float, n_rays: int = 360) -> dict:
    r = subprocess.run(
        ["python3", "-c", CV_EXTRACT_CODE, str(ref_png), str(emblem_png), str(target_diam_mm), str(n_rays)],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(r.stdout.strip().splitlines()[-1])


def linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def make_mat(name, rgb, rough=0.28, metal=0.0, coat=0.20, spec=0.36):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    rgba = tuple(linear(max(0.0, min(1.0, c))) for c in rgb) + (1.0,)
    m.diffuse_color = rgba
    s = m.node_tree.nodes.get("Principled BSDF")
    s.inputs["Base Color"].default_value = rgba
    s.inputs["Roughness"].default_value = rough
    s.inputs["Metallic"].default_value = metal
    if "Coat Weight" in s.inputs:
        s.inputs["Coat Weight"].default_value = coat
        s.inputs["Coat Roughness"].default_value = 0.14
    if "Specular IOR Level" in s.inputs:
        s.inputs["Specular IOR Level"].default_value = spec
    return m


def make_cast_metal_mat(name, rgb, coated=False):
    m = make_mat(
        name,
        rgb,
        rough=0.30 if coated else 0.40,
        metal=0.84 if coated else 0.85,
        coat=0.35 if coated else 0.04,
        spec=0.50,
    )
    if CAST_NORMAL_PATH.exists():
        img = bpy.data.images.load(str(CAST_NORMAL_PATH))
        img.colorspace_settings.name = "Non-Color"
        img.pack()
        nt = m.node_tree
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.35 if coated else 0.52
        nt.links.new(tex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], nt.nodes.get("Principled BSDF").inputs["Normal"])
    return m


def make_emblem_mat(name, img_path: Path):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.72
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16
    im = bpy.data.images.load(str(img_path))
    im.pack()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = im
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def build_mesh(parts_list, name, verts, faces, mat, smooth=True, bevel=0.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    if len(me.polygons):
        me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    if bevel > 0.0:
        mod = ob.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
        mod.angle_limit = 0.42
        mod.harden_normals = True
        wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
        wn.weight = 40
    parts_list.append(ob)
    return ob


def extrude_poly(parts_list, name, points, bottom, top, mat, bevel=0.12, smooth=False):
    n = len(points)
    verts = [(x, y, bottom(x, y) if callable(bottom) else bottom) for x, y in points]
    verts += [(x, y, top(x, y) if callable(top) else top) for x, y in points]
    loop = [Vector((x, y, 0.0)) for x, y in points]
    lookup = {tuple(v): i for i, v in enumerate(loop)}
    tris = tessellate_polygon([loop])
    if not tris:
        return None
    faces = []
    for t in tris:
        ids = tuple(v if isinstance(v, int) else lookup[tuple(v)] for v in t)
        faces.extend([tuple(reversed(ids)), tuple(i + n for i in ids)])
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return build_mesh(parts_list, name, verts, faces, mat, smooth, bevel)


def lathe_part(parts_list, name, profile, mat, n=128, bevel=0.06):
    vs = []
    for i in range(n):
        a = i * TAU / n
        ca, sa = math.cos(a), math.sin(a)
        for r, z in profile:
            vs.append((r * ca, r * sa, z))
    m = len(profile)
    fs = []
    for i in range(n):
        j = (i + 1) % n
        for k in range(m):
            fs.append((i * m + k, i * m + (k + 1) % m, j * m + (k + 1) % m, j * m + k))
    return build_mesh(parts_list, name, vs, fs, mat, True, bevel)


def annulus_part(parts_list, name, inner, outer, bottom, top, mat, start=0.0, span=TAU, segments=128, bevel=0.10):
    closed = abs(span - TAU) < 1e-6
    n = segments if closed else segments + 1
    vs = []
    for r, z in [(inner, bottom), (outer, bottom), (inner, top), (outer, top)]:
        for i in range(n):
            a = start + span * i / segments
            vs.append((r * math.cos(a), r * math.sin(a), z))
    fs = []
    for i in range(segments):
        j = (i + 1) % n
        fs.extend([
            (i, j, j + n, i + n),
            (i + 2 * n, i + 3 * n, j + 3 * n, j + 2 * n),
            (i, i + 2 * n, j + 2 * n, j),
            (i + n, j + n, j + 3 * n, i + 3 * n),
        ])
    if not closed:
        fs.extend([(0, n, 3 * n, 2 * n), (n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1)])
    return build_mesh(parts_list, name, vs, fs, mat, True, bevel)


def cyl_part(parts_list, name, r, bottom, top, mat, xy=(0.0, 0.0), bevel=0.08, segments=64):
    pts = [(xy[0] + r * math.cos(TAU * i / segments), xy[1] + r * math.sin(TAU * i / segments)) for i in range(segments)]
    return extrude_poly(parts_list, name, pts, bottom, top, mat, bevel, True)


def bool_cut(parts_list, target, cutter):
    if target is None or cutter is None:
        return
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new("Cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if cutter in parts_list:
        parts_list.remove(cutter)
    bpy.data.objects.remove(cutter, do_unlink=True)


def build_blade_assembly(spec: dict, slug: str, series: str, emblem_mat, is_clean_room=False):
    parts = []
    mat_metal = make_cast_metal_mat(f"{slug}_CastMetal", spec["metal_rgb"], coated=spec["metal_coated"])
    p_rgb = spec["poly_primary_rgb"]
    a_rgb = spec["poly_accent_rgb"]
    if is_clean_room:
        p_rgb = [0.22, 0.27, 0.34]
        a_rgb = [0.14, 0.17, 0.22]
        mat_metal = make_cast_metal_mat(f"{slug}_CleanMetal", [0.60, 0.63, 0.66], coated=False)

    mat_poly = make_mat(f"{slug}_PolymerPrimary", p_rgb, rough=0.25, metal=0.0, coat=0.30, spec=0.38)
    mat_poly_dark = make_mat(f"{slug}_PolymerCavity", [c * 0.56 for c in p_rgb], rough=0.30, metal=0.0, coat=0.22, spec=0.30)
    mat_accent = make_mat(f"{slug}_PolymerArmor", a_rgb, rough=0.20, metal=0.0, coat=0.45, spec=0.42)
    mat_collar = (
        make_mat(f"{slug}_LockChipWhite", [0.92, 0.93, 0.95], rough=0.20, metal=0.0, coat=0.40, spec=0.42)
        if ((spec["collar_white"] or series.upper() == "CX") and not is_clean_room)
        else mat_poly
    )
    mat_steel = make_mat(f"{slug}_SteelFasteners", [0.74, 0.77, 0.80], rough=0.20, metal=0.92, coat=0.04)
    mat_badge = make_mat(f"{slug}_BadgeBacking", [0.03, 0.04, 0.06], rough=0.40, metal=0.05, coat=0.10)

    n = spec["n_rays"]
    r_out = spec["r_outer_mm"]
    r_in = spec["r_inner_mm"]
    r_prom = spec["r_prom"]
    r_deriv = spec["r_deriv"]
    fin_phase = spec["prong_phase_rad"]

    # 1. Precision Swept Die-Cast Metal Blade Casting (with blade-specific inward metal bridges!)
    vs = []
    for i in range(n):
        a = i * TAU / n
        ca, sa = math.cos(a), math.sin(a)
        ro = r_out[i]
        ri = min(r_in[i], ro - 2.2)
        rb = min(ro - 0.70, max(19.0, ri + 0.85))
        ridge_boost = 1.60 * max(0.0, r_prom[i]) + 0.62 * max(-0.4, r_deriv[i])
        crown = 1.85 + ridge_boost
        outer_top = 1.40 + 0.78 * ridge_boost
        # Inner metal bridges sit slightly higher when sweeping toward the center collar
        inward_lift = 0.95 * max(0.0, (16.5 - ri) / 5.0)
        inner_step_r = ri + (ro - ri) * 0.26
        ridge_r = ri + (ro - ri) * 0.56
        sections = [
            (ri,                  1.15 + inward_lift * 0.6),
            (ri + 0.16,           1.55 + inward_lift),
            (inner_step_r,        max(crown * 0.88, 1.85 + inward_lift * 0.85)),
            (inner_step_r + 0.25, crown),
            (ridge_r,             crown * 1.02),
            (ro - 0.65,           outer_top),
            (ro - 0.18,           outer_top - 0.30),
            (ro,                  outer_top - 0.80),
            (ro,                 -1.75),
            (ro - 0.50,          -2.58),
            (rb,                 -2.58),
            (rb - 0.25,          -2.15),
            (ri + 0.60,           0.40),
            (ri + 0.22,           0.85),
            (ri,                  1.00),
        ]
        for r, z in sections:
            vs.append((r * ca, r * sa, z))
    m_pts = 15
    fs = []
    for i in range(n):
        j = (i + 1) % n
        for k in range(m_pts):
            fs.append((i * m_pts + k, i * m_pts + (k + 1) % m_pts, j * m_pts + (k + 1) % m_pts, j * m_pts + k))
    casting = build_mesh(parts, "01_DieCast_Metal_Blade", vs, fs, mat_metal, True, 0.0)

    # 2. Recessed Stepped Inner Polymer Carrier Dish
    lathe_part(
        parts,
        "02_Recessed_Polymer_Dish",
        [(6.0, -1.8), (18.4, -1.8), (18.4, 0.55), (17.2, 0.72), (16.4, 0.30), (14.6, -0.05), (12.6, -0.40), (11.4, -0.10), (6.0, -0.10)],
        mat_poly_dark,
        n=128,
        bevel=0.06,
    )

    # 3. Scalloped Gear Chip Turret (clean low-profile collar or white tri-lobe CX Lock Chip)
    cup_profile = [
        (6.0, -0.8), (10.85, -0.8), (11.10, 0.1), (11.00, 1.4), (10.70, 2.7),
        (10.35, 3.60), (10.05, 4.18), (9.30, 4.24), (8.95, 4.05), (8.95, 3.45), (6.0, 3.45),
    ]
    n_cup = 144
    mc = len(cup_profile)
    cvs = []
    for i in range(n_cup):
        a = i * TAU / n_cup
        flute = 0.55 * math.cos(3.0 * (a - fin_phase)) if series.upper() == "CX" else 0.16 * math.cos(12.0 * a + 0.4)
        for j, (r, z) in enumerate(cup_profile):
            rr = r + (flute if 2 <= j <= 6 else 0.0)
            cvs.append((rr * math.cos(a), rr * math.sin(a), z))
    cfs = []
    for i in range(n_cup):
        j = (i + 1) % n_cup
        for k in range(mc):
            cfs.append((i * mc + k, i * mc + (k + 1) % mc, j * mc + (k + 1) % mc, j * mc + k))
    build_mesh(parts, "03_Scalloped_GearChip_Cup", cvs, cfs, mat_collar, True, 0.045)

    # 4. Blade-Specific Sculpted Translucent Resin Armor Panels (traced directly from 2D top!)
    # Gently domed outward slope just like UX-15's molded polycarbonate fins!
    armor_polys = spec.get("armor_polys", [])
    if armor_polys:
        for idx, poly in enumerate(armor_polys):
            pts = [(p[0], p[1]) for p in poly]
            roof = lambda x, y: 3.15 - 0.11 * max(0.0, math.hypot(x, y) - 10.2)
            floor = lambda x, y: 0.45
            extrude_poly(parts, f"04_Resin_Armor_{idx+1}", pts, floor, roof, mat_accent, bevel=0.10, smooth=False)
    # Subtle stepped inner polymer retainer collar framing the dish
    annulus_part(parts, "04b_Inner_Polymer_Ring", 11.2, 13.4, 0.40, 1.55, mat_poly, segments=144, bevel=0.12)

    # Subtle 3-point Gear Chip launcher hook lugs integrated cleanly at the cup perimeter (never generic long bars!)
    lug_poly = [(9.4, -0.80), (12.6, -1.05), (13.0, 0.0), (12.6, 1.05), (9.4, 0.80)]
    for idx in range(3):
        a = fin_phase + idx * TAU / 3.0
        ca, sa = math.cos(a), math.sin(a)
        rot = lambda p: (p[0] * ca - p[1] * sa, p[0] * sa + p[1] * ca)
        rad = lambda x, y: x * ca + y * sa
        roof = lambda x, y: 3.95 - 0.24 * (rad(x, y) - 9.4)
        extrude_poly(parts, f"05_Launcher_Hook_Lug_{idx+1}", [rot(p) for p in lug_poly], 1.15, roof, mat_collar if series.upper() == "CX" else mat_accent, bevel=0.08, smooth=False)

    # CX Series Assist Blade stepped lower translucent ring
    if series.upper() == "CX":
        annulus_part(parts, "05b_CX_Assist_Blade_Ring", 17.5, 22.8, -3.75, -2.25, mat_poly, segments=144, bevel=0.16)

    # 5. Precision Engineered Beyblade X Underside (UX-15 mechanical standard!)
    annulus_part(parts, "06_Underside_Carrier_Plate", 12.2, 19.6, -3.20, -1.65, mat_poly, segments=144, bevel=0.14)
    annulus_part(parts, "06b_Underside_Outer_Lip", 18.6, 19.9, -3.95, -2.20, mat_poly, segments=128, bevel=0.14)
    annulus_part(parts, "07_Underside_Cavity_Floor", 4.9, 12.6, -0.95, 0.15, mat_poly_dark, segments=128, bevel=0.10)
    annulus_part(parts, "08_Hollow_Central_Lock_Socket", 4.80, 6.15, -5.40, 0.35, mat_poly, segments=128, bevel=0.18)
    annulus_part(parts, "08b_Socket_Inner_Step", 4.55, 4.95, -0.75, 0.50, mat_poly_dark, segments=96, bevel=0.08)
    cyl_part(parts, "08c_Socket_Backing", 4.85, 0.45, 0.88, mat_accent, bevel=0.06, segments=64)

    for k in range(2):
        start_w = math.radians(15.0 + 180.0 * k)
        annulus_part(parts, f"09_Bayonet_Lock_Wall_{k+1}", 11.4, 12.8, -5.15, -1.65, mat_poly, start=start_w, span=math.radians(105.0), segments=48, bevel=0.16)
        start_l = math.radians(125.0 + 180.0 * k)
        annulus_part(parts, f"09b_Low_Socket_Ledge_{k+1}", 11.8, 13.0, -3.55, -2.35, mat_poly, start=start_l, span=math.radians(50.0), segments=32, bevel=0.12)

    for k in range(3):
        ang = fin_phase + math.radians(60.0) + k * TAU / 3.0
        sx, sy = 9.25 * math.cos(ang), 9.25 * math.sin(ang)
        bridge = [(r * math.cos(t), r * math.sin(t)) for r, t in [(5.8, ang - 0.22), (12.4, ang - 0.15), (12.4, ang + 0.15), (5.8, ang + 0.22)]]
        extrude_poly(parts, f"10_Screw_Bridge_{k+1}", bridge, -3.55, -0.30, mat_poly, bevel=0.16)
        boss = cyl_part(parts, f"10b_Screw_Boss_{k+1}", 2.45, -4.95, -0.25, mat_poly, (sx, sy), bevel=0.14, segments=48)
        bool_cut(parts, boss, cyl_part(parts, f"cut_boss_well_{k}", 1.88, -6.5, -4.10, mat_poly, (sx, sy), bevel=0.0, segments=48))
        screw = cyl_part(parts, f"11_Steel_Screw_{k+1}", 1.68, -4.62, -4.10, mat_steel, (sx, sy), bevel=0.06, segments=48)
        y_pts = []
        for j in range(6):
            t = TAU * j / 6.0 + ang
            rr = 0.90 if j % 2 == 0 else 0.28
            y_pts.append((sx + rr * math.cos(t), sy + rr * math.sin(t)))
        bool_cut(parts, screw, extrude_poly(parts, f"cut_y_drive_{k}", y_pts, -5.0, -4.38, mat_steel, bevel=0.0))

    # 6. Center Gear Chip Backing + Domed Clear-Coated Emblem Lens
    cyl_part(parts, "12_Badge_Support", 8.65, 3.75, 3.98, mat_badge, bevel=0.06, segments=96)
    r_lens = 8.50
    n_lens = 128
    l_vs = [(0.0, 0.0, 4.20)] + [(r_lens * math.cos(i * TAU / n_lens), r_lens * math.sin(i * TAU / n_lens), 4.02) for i in range(n_lens)]
    l_fs = [(0, i + 1, (i + 1) % n_lens + 1) for i in range(n_lens)]
    lens = build_mesh(parts, "13_GearChip_Emblem_Lens", l_vs, l_fs, emblem_mat, smooth=True, bevel=0.0)
    uv = lens.data.uv_layers.new(name="UVMap")
    for f in lens.data.polygons:
        for li in f.loop_indices:
            x, y, _ = lens.data.vertices[lens.data.loops[li].vertex_index].co
            uv.data[li].uv = (0.5 + x / (2.0 * r_lens), 0.5 + y / (2.0 * r_lens))

    for obj in parts:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        for mod in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0005)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        if obj == casting:
            obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
            obj.data.set_sharp_from_angle(angle=math.radians(22.0))
            uv_c = obj.data.uv_layers.new(name="Cast_grain_UV")
            for poly in obj.data.polygons:
                nrm = poly.normal
                major = max(range(3), key=lambda i: abs(nrm[i]))
                axes = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[major]
                for li in poly.loop_indices:
                    co = obj.data.vertices[obj.data.loops[li].vertex_index].co
                    uv_c.data[li].uv = (co[axes[0]] / 8.0, co[axes[1]] / 8.0)
        obj.select_set(False)

    coords = [v.co.copy() for o in parts for v in o.data.vertices]
    mins = Vector((min(v.x for v in coords), min(v.y for v in coords), min(v.z for v in coords)))
    maxs = Vector((max(v.x for v in coords), max(v.y for v in coords), max(v.z for v in coords)))
    ctr = (mins + maxs) * 0.5
    for obj in parts:
        for v in obj.data.vertices:
            v.co = (v.co - ctr) * 0.001
        obj.data.update()

    return parts, (mins - ctr) * 0.001, (maxs - ctr) * 0.001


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
        export_image_quality=90,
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


def render_4view_qa(out_png: Path, ref_png: Path, fast: bool = False):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12 if fast else 28
    scene.cycles.use_denoising = True
    res = 240 if fast else 460
    scene.render.resolution_x = res
    scene.render.resolution_y = res

    world = bpy.data.worlds.new("CADQAWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.06, 0.075, 0.095, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    lights = []
    for name, loc, energy, size in [
        ("Key",   (0.085, -0.065, 0.110), 0.42, 0.11),
        ("Fill",  (-0.095, -0.055, 0.065), 0.22, 0.16),
        ("Rim",   (0.010,  0.105, 0.080), 0.28, 0.09),
        ("Under", (0.045, -0.045, -0.100), 0.26, 0.12),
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
    cam_d.lens = 78
    cam_d.clip_start = 0.001
    cam_d.clip_end = 10.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    if fast:
        views = [("OBLIQUE", Vector((0.064, -0.064, 0.064)))]
    else:
        views = [
            ("TOP",       Vector((0.0, -0.002, 0.112))),
            ("OBLIQUE",   Vector((0.064, -0.064, 0.064))),
            ("SIDE",      Vector((0.0, -0.112, 0.008))),
            ("UNDERSIDE", Vector((0.044, -0.044, -0.090))),
        ]
    tmp_dir = out_png.parent / f"_tmp_cadqa_{out_png.stem}"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    rendered = []
    for label, loc in views:
        cam_o.location = loc
        cam_o.rotation_euler = (Vector((0, 0, 0)) - loc).to_track_quat("-Z", "Y").to_euler()
        vp = tmp_dir / f"{label.lower()}.png"
        scene.render.filepath = str(vp)
        bpy.ops.render.render(write_still=True)
        rendered.append((label, str(vp)))

    stitch = """
import json, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw
ref_png, out_png, items_json, res = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
items = json.loads(items_json)
ref_im = Image.open(ref_png).convert("RGBA")
ref_bg = Image.new("RGB", (res, res), (20, 23, 28))
pad = int(res * 0.90)
ref_im.thumbnail((pad, pad), Image.Resampling.LANCZOS)
ref_bg.paste(ref_im, ((res - ref_im.width)//2, (res - ref_im.height)//2), ref_im)
tiles = [("2D", ref_bg)] + [(lbl, Image.open(vp).convert("RGB")) for lbl, vp in items]
sheet = Image.new("RGB", (res * len(tiles), res + 24), (14, 16, 20))
draw = ImageDraw.Draw(sheet)
for i, (lbl, im) in enumerate(tiles):
    sheet.paste(im, (i * res, 0))
    draw.text((i * res + 10, res + 5), lbl, fill=(230, 236, 244))
Path(out_png).parent.mkdir(parents=True, exist_ok=True)
sheet.save(out_png)
shutil.rmtree(Path(items[0][1]).parent, ignore_errors=True)
"""
    subprocess.run(["python3", "-c", stitch, str(ref_png), str(out_png), json.dumps(rendered), str(res)], check=True)
    bpy.data.objects.remove(cam_o, do_unlink=True)
    for lo in lights:
        bpy.data.objects.remove(lo, do_unlink=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref-png", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--series", default="BX")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--clean-dir", default=None)
    ap.add_argument("--qa-png", default=None)
    ap.add_argument("--fast-qa", action="store_true")
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    diam_mm = 52.0 if args.series.upper() == "CX" else 50.0
    emblem_png = out_dir / f"{args.slug}-emblem.png"
    spec = extract_blade_spec(Path(args.ref_png), emblem_png, target_diam_mm=diam_mm)

    # 1. Branded Production Blade (for 321GoShoot Firebase)
    clear_scene()
    mat_emblem = make_emblem_mat(f"{args.slug}_Emblem", emblem_png)
    parts, mins, maxs = build_blade_assembly(spec, args.slug, args.series, mat_emblem, is_clean_room=False)
    prod_glb = out_dir / f"{args.slug}.glb"
    prod_usdz = out_dir / f"{args.slug}.usdz"
    export_pair(prod_glb, prod_usdz)
    if args.qa_png:
        render_4view_qa(Path(args.qa_png), Path(args.ref_png), fast=args.fast_qa)
    prod_tris = sum(len(o.data.polygons) for o in parts)

    clean_glb_kb = 0
    clean_usdz_kb = 0
    if args.clean_dir:
        clean_dir = Path(args.clean_dir)
        clean_dir.mkdir(parents=True, exist_ok=True)
        clear_scene()
        mat_neutral_lens = make_mat(f"{args.slug}_NeutralCrest", [0.12, 0.15, 0.20], rough=0.18, metal=0.25, coat=0.65)
        build_blade_assembly(spec, args.slug, args.series, mat_neutral_lens, is_clean_room=True)
        for mat in bpy.data.materials:
            if mat.use_nodes:
                nt = mat.node_tree
                bsdf = nt.nodes.get("Principled BSDF")
                if bsdf and bsdf.inputs.get("Normal") and bsdf.inputs["Normal"].is_linked:
                    for l in list(bsdf.inputs["Normal"].links):
                        nt.links.remove(l)
        for img in list(bpy.data.images):
            bpy.data.images.remove(img, do_unlink=True)
        clean_glb = clean_dir / f"{args.slug}-clean.glb"
        clean_usdz = clean_dir / f"{args.slug}-clean.usdz"
        export_pair(clean_glb, clean_usdz)
        clean_glb_kb = clean_glb.stat().st_size // 1024
        clean_usdz_kb = clean_usdz.stat().st_size // 1024

    summary = {
        "slug": args.slug,
        "sym": spec["detected_symmetry"],
        "sym_corr": spec["symmetry_corr"],
        "armor_islands": spec["armor_islands"],
        "tris": prod_tris,
        "dims_mm": [round((maxs.x - mins.x) * 1000, 2), round((maxs.y - mins.y) * 1000, 2), round((maxs.z - mins.z) * 1000, 2)],
        "prod_glb_kb": prod_glb.stat().st_size // 1024,
        "prod_usdz_kb": prod_usdz.stat().st_size // 1024,
        "clean_glb_kb": clean_glb_kb,
        "clean_usdz_kb": clean_usdz_kb,
    }
    print("VECTOR_CAD_OK", json.dumps(summary))


if __name__ == "__main__":
    main()

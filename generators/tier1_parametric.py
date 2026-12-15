"""Tier 1 Parametric CAD Generator for Beyblade X Ratchets & Bits.

Generates clean-room, manifold, bevelled Blender CAD meshes for every
Beyblade X Ratchet (N-HH) and Bit archetype, exports paired GLB (Android/Web)
and USDZ (iOS RealityKit) in Y-up meters, and optionally renders Cycles QA sheets.

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tier1_parametric.py -- \
    --out /path/to/out --mode pilot|all --render-qa
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


# ---------------------------------------------------------------------------
# Color & Material Helpers (Pure PBR Principled BSDF, zero external textures)
# ---------------------------------------------------------------------------

def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def make_material(name, hex_color, metallic=0.0, roughness=0.22, coat=0.35, coat_rough=0.08):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba(hex_color)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    elif "Clearcoat" in bsdf.inputs:
        bsdf.inputs["Clearcoat"].default_value = coat
        bsdf.inputs["Clearcoat Roughness"].default_value = coat_rough
    return mat


def finalize_mesh_obj(name, bm, mat, smooth_angle_deg=34.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)

    # Smooth shading + clean EdgeSplit modifier for crisp mechanical highlights
    n_polys = len(mesh.polygons)
    if n_polys:
        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.split_angle = math.radians(smooth_angle_deg)
    mod.use_edge_angle = True

    # Apply modifier cleanly so exported GLB/USDZ has baked normals and exact tris
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)
    return obj


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


# ---------------------------------------------------------------------------
# Iconic Beyblade X Colorways for Clean-Room & Catalog Parts
# ---------------------------------------------------------------------------

RATCHET_PALETTES = {
    "3-60": ("#1E6FD9", "#13294B"),  # Dran Sword Cobalt Blue / Navy
    "4-60": ("#D92B2B", "#2B1115"),  # Hells Scythe Crimson / Dark
    "4-70": ("#E03E3E", "#261215"),  # Scarlet Red / Charcoal
    "4-80": ("#E5A910", "#3B2A0A"),  # Wizard Arrow Gold / Amber
    "3-80": ("#1FA662", "#113324"),  # Knight Shield Emerald / Forest
    "5-60": ("#E6511A", "#2E150B"),  # Leon Claw / Fire Orange
    "5-70": ("#F2C21A", "#1C2430"),  # Wizard Rod Bright Yellow / Slate
    "5-80": ("#2C7BD9", "#1B2838"),  # Whale / Cobalt
    "9-60": ("#D41E2B", "#1E1E24"),  # Phoenix Wing Red / Obsidian
    "9-70": ("#2456C8", "#161B26"),  # Metallic Cobalt
    "9-80": ("#6D38C9", "#1F1436"),  # Purple Translucent
    "1-60": ("#1194D4", "#0D2438"),  # Dran Buster Cyan / Deep Blue
    "1-80": ("#D9385A", "#26121A"),  # Crimson Magenta
    "2-60": ("#1B56B8", "#0F1E38"),  # Cobalt Dragoon Deep Blue
    "2-70": ("#388E3C", "#132B17"),  # Jade
    "2-80": ("#7A46C7", "#1F1530"),  # Violet
    "6-60": ("#1E84E5", "#15253B"),  # Dran Brave Sky Blue
    "6-70": ("#E08A1A", "#2E1D08"),  # Amber
    "6-80": ("#3A9D8F", "#122B28"),  # Teal
    "7-60": ("#2768B8", "#162030"),  # Silver Wolf / Steel Blue
    "7-70": ("#C7362A", "#261312"),  # Crimson
    "7-80": ("#4E5D6C", "#1B2127"),  # Gunmetal
    "0-60": ("#DCE3EC", "#2A323D"),  # Pearl Silver
    "0-70": ("#C8D4E2", "#1E2836"),  # Frost Silver
    "0-80": ("#7C8FA6", "#1C232B"),  # Ghost Circle Smoke
    "3-70": ("#E8EDF2", "#28303B"),  # UX-17 Pearl White / Slate
    "3-85": ("#2F8F9D", "#122A2E"),  # Teal
    "4-50": ("#E05A2B", "#261510"),  # Ember
    "4-55": ("#C93B6B", "#29121C"),  # Ruby
    "1-50": ("#0FA3B1", "#10282C"),  # Aqua
    "1-70": ("#2868D6", "#142038"),  # Royal Blue
    "5-50": ("#D68C18", "#2B1E08"),  # Ochre
    "7-55": ("#5B6E82", "#1B232B"),  # Titanium Blue
    "8-70": ("#8E44AD", "#23142B"),  # Amethyst
    "8-80": ("#2C8C68", "#122920"),  # Seafoam
    "9-65": ("#B82538", "#210F14"),  # Garnet
    "M-65": ("#9DA8B4", "#1F242B"),  # Die-Cast Metal Silver
    "M-85": ("#8D98A5", "#1C2128"),  # Die-Cast Metal Silver
}

BIT_SPECS = {
    # code: (tip_style, gear_teeth, height_mode, burst_ring, primary_hex, tip_metal)
    # Attack Flats
    "F":  ("flat",       12, "std",   "wide", "#1E74E0", False),
    "LF": ("flat",       12, "low",   "wide", "#7E3AF2", False),
    "UF": ("flat",       12, "under", "wide", "#E03131", False),
    "FF": ("free_flat",  12, "std",   "wide", "#1C7ED6", False),
    "GF": ("flat",       16, "std",   "wide", "#D92B2B", False),
    "R":  ("rush",       10, "std",   "wide", "#1971C2", False),
    "LR": ("rush",       10, "low",   "wide", "#2B4EC7", False),
    "A":  ("accel",      12, "std",   "wide", "#0CA6E8", False),
    "RA": ("rubber_flat",12, "std",   "wide", "#22252A", False),
    "V":  ("vortex",     12, "std",   "wide", "#1C7ED6", False),
    "C":  ("cyclone",    12, "std",   "wide", "#2167C7", False),
    "L":  ("level",      16, "std",   "wide", "#C92A2A", False),
    "J":  ("flat",       16, "std",   "wide", "#DCE3EB", False),
    "Q":  ("quake",      12, "std",   "wide", "#E8590C", False),
    "K":  ("kick",       12, "std",   "wide", "#E6492D", False),
    "Z":  ("zap",        16, "std",   "wide", "#F59F00", False),
    "E":  ("elevate",    12, "std",   "wide", "#1098AD", False),
    # Balance Taper / Point / Hexa
    "T":  ("taper",      12, "std",   "wide", "#D92B2B", False),
    "HT": ("taper",      12, "high",  "wide", "#E8590C", False),
    "P":  ("point",      12, "std",   "wide", "#E03131", False),
    "GP": ("point",      16, "std",   "wide", "#D9480F", False),
    "TP": ("trans_point",12, "std",   "wide", "#7048E8", False),
    "U":  ("unite",      12, "std",   "wide", "#1971C2", False),
    "H":  ("hexa",       16, "std",   "wide", "#E03131", False),
    "M":  ("point",      12, "std",   "wide", "#862E9C", False),
    "TK": ("taper",      12, "std",   "wide", "#2F9E44", False),
    "MT": ("taper",      12, "std",   "wide", "#9EA9B5", True),
    "LP": ("point",      12, "low",   "wide", "#1E6FD9", False),
    "LC": ("cyclone",    12, "low",   "wide", "#0B7285", False),
    "DS": ("accel",      12, "std",   "wide", "#D6336C", False),
    # Stamina Ball / Orb / Glide
    "B":  ("ball",       12, "std",   "thin", "#F0B400", False),
    "DB": ("disc_ball",  12, "std",   "thin", "#E6B400", False),
    "FB": ("free_ball",  12, "std",   "thin", "#748CAB", False),
    "GB": ("ball",       16, "std",   "thin", "#2F9E44", False),
    "WB": ("wide_ball",  12, "std",   "thin", "#3B82F6", False),
    "O":  ("orb",        12, "std",   "thin", "#20C997", False),
    "LO": ("orb",        12, "low",   "thin", "#12B886", False),
    "MO": ("orb",        12, "std",   "thin", "#A2ADB8", True),
    "G":  ("glide",      12, "std",   "thin", "#EDF2F7", False),
    "WW": ("disc_ball",  12, "std",   "thin", "#E2E8F0", False),
    # Defense Needle / Spike / Dot / Wedge
    "N":  ("needle",     12, "std",   "thin", "#2F9E44", False),
    "HN": ("needle",     12, "high",  "thin", "#2B8A3E", False),
    "UN": ("needle",     12, "under", "thin", "#5C7CFA", False),
    "GN": ("needle",     16, "std",   "thin", "#0CA678", False),
    "MN": ("needle",     12, "std",   "thin", "#B8C2CC", True),
    "S":  ("spike",      12, "std",   "thin", "#495057", False),
    "BS": ("bound_spike",12, "std",   "thin", "#15AABF", False),
    "D":  ("dot",        12, "std",   "thin", "#37B24D", False),
    "W":  ("wedge",      12, "std",   "thin", "#5F3DC4", False),
    "I":  ("flat",       12, "std",   "wide", "#4C6EF5", False),
    "Y":  ("taper",      12, "std",   "wide", "#FAB005", False),
    # CX / Extended Gear & Mode-Shift Bits
    "GU": ("unite",      16, "std",   "wide", "#1E88E5", False),
    "GR": ("rush",       10, "std",   "wide", "#D92B2B", False),
    "NR": ("orb",        12, "low",   "thin", "#2F9E44", False),
    "OP": ("trans_point",12, "std",   "wide", "#2B303A", False),
    "TR": ("accel",      16, "std",   "wide", "#C92A2A", False),
}


# ---------------------------------------------------------------------------
# Geometry Builders (in meters, Z-up in Blender -> exported Y-up)
# ---------------------------------------------------------------------------

def add_lathe_profile(bm, profile_rz, segments=64, offset_z=0.0):
    """Revolve a closed (r, z) polyline around Z to form a clean manifold solid."""
    rings = []
    for r, z in profile_rz:
        if r <= 1e-6:
            v = bm.verts.new((0.0, 0.0, z + offset_z))
            rings.append([v])
        else:
            ring = []
            for i in range(segments):
                ang = 2.0 * math.pi * i / segments
                ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z + offset_z)))
            rings.append(ring)

    for idx in range(len(rings) - 1):
        r0, r1 = rings[idx], rings[idx + 1]
        if len(r0) == 1 and len(r1) == 1:
            continue
        elif len(r0) == 1:
            c = r0[0]
            for i in range(segments):
                bm.faces.new((c, r1[(i + 1) % segments], r1[i]))
        elif len(r1) == 1:
            c = r1[0]
            for i in range(segments):
                bm.faces.new((r0[i], r0[(i + 1) % segments], c))
        else:
            for i in range(segments):
                ni = (i + 1) % segments
                bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))


def ratchet_outer_radius(theta, teeth, is_metal=False):
    """Return physical outer radius (meters) at angle theta for N-tooth Ratchet."""
    r_base = 0.0148 if not is_metal else 0.0158
    if teeth == 0:
        return 0.0166 + 0.00035 * math.cos(6 * theta)
    if teeth == 1:
        # Authentic 1-60 / 1-80 asymmetric single heavy protrusion + counter-balance ridge
        c = math.cos(theta)
        lobe = max(0.0, c) ** 2.6 * 0.0052
        counter = max(0.0, -c) ** 4.0 * 0.0014
        return r_base + lobe + counter
    wave = math.cos(teeth * theta)
    ridge = (0.5 * (wave + 1.0)) ** 2.0
    amp = 0.0040 if teeth <= 4 else (0.0032 if teeth <= 6 else 0.0024)
    skew = 0.00055 * math.sin(teeth * theta) * ridge
    return r_base + amp * ridge + skew


def build_ratchet(code, out_glb, out_usdz):
    clear_scene()
    parts = code.split("-")
    is_metal = parts[0] == "M"
    teeth = 6 if is_metal else int(parts[0])
    height_code = int(parts[1])  # 50..85
    # Real physical ring height scaling in meters
    ring_h = (height_code / 10.0) * 0.001  # e.g., 60 -> 6.0 mm
    ring_h = max(0.0048, min(0.0088, ring_h))
    r_inner = 0.0102

    outer_hex, core_hex = RATCHET_PALETTES.get(code, ("#2C6FD1", "#1B2430"))
    mat_outer = make_material(
        f"Ratchet_{code}_Outer",
        outer_hex,
        metallic=0.88 if is_metal else 0.05,
        roughness=0.20 if is_metal else 0.16,
        coat=0.15 if is_metal else 0.75,
        coat_rough=0.05,
    )
    mat_core = make_material(
        f"Ratchet_{code}_Core",
        core_hex,
        metallic=0.04,
        roughness=0.34,
        coat=0.20,
    )
    mat_steel = make_material(
        f"Ratchet_{code}_Fasteners",
        "#C8D0D8",
        metallic=0.92,
        roughness=0.22,
        coat=0.0,
    )

    # 1. Outer Ring with beveled top/bottom chamfer and N sculpted lobes
    bm_outer = bmesh.new()
    segs = 144
    z_bot = -ring_h * 0.5
    z_top = ring_h * 0.5
    bev = 0.00055

    # Build 4 vertical levels on outer wall (bot-chamfer, bot-shoulder, top-shoulder, top-chamfer)
    # and 2 inner wall levels -> closed manifold ring!
    levels = [
        (z_bot,       -bev * 0.85, r_inner + 0.0003),
        (z_bot + bev,  0.0,        r_inner),
        (z_top - bev,  0.0,        r_inner),
        (z_top,       -bev * 0.85, r_inner + 0.0003),
    ]
    out_rings = []
    in_rings = []
    for z, dr, ri in levels:
        oring, iring = [], []
        for i in range(segs):
            th = 2.0 * math.pi * i / segs
            ro = ratchet_outer_radius(th, teeth, is_metal=is_metal) + dr
            oring.append(bm_outer.verts.new((ro * math.cos(th), ro * math.sin(th), z)))
            iring.append(bm_outer.verts.new((ri * math.cos(th), ri * math.sin(th), z)))
        out_rings.append(oring)
        in_rings.append(iring)

    for lvl in range(len(levels) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm_outer.faces.new((out_rings[lvl][i], out_rings[lvl][ni], out_rings[lvl + 1][ni], out_rings[lvl + 1][i]))
            bm_outer.faces.new((in_rings[lvl][ni], in_rings[lvl][i], in_rings[lvl + 1][i], in_rings[lvl + 1][ni]))
    # Top & bottom caps
    for i in range(segs):
        ni = (i + 1) % segs
        bm_outer.faces.new((out_rings[-1][i], out_rings[-1][ni], in_rings[-1][ni], in_rings[-1][i]))
        bm_outer.faces.new((in_rings[0][i], in_rings[0][ni], out_rings[0][ni], out_rings[0][i]))

    finalize_mesh_obj(f"Ratchet_{code}_Outer", bm_outer, mat_outer, smooth_angle_deg=32.0)

    # 2. Inner Locking Core + Stepped Bayonet Collar + Central Bit Socket Bore
    bm_core = bmesh.new()
    bore_r = 0.0044
    collar_top = z_top + 0.0024
    core_bot = z_bot - 0.0004
    # Lathe hollow stepped core (inner bore -> top bayonet collar -> outer lip -> bottom)
    profile = [
        (bore_r,          core_bot),
        (bore_r,          collar_top - 0.0004),
        (bore_r + 0.0004, collar_top),
        (0.0086,          collar_top),
        (0.0090,          collar_top - 0.0005),
        (0.0090,          z_top + 0.0003),
        (r_inner + 0.0006, z_top + 0.0002),
        (r_inner + 0.0006, z_bot - 0.0001),
        (0.0076,          core_bot),
        (bore_r,          core_bot),
    ]
    add_lathe_profile(bm_core, profile, segments=64)

    # Add two opposing Beyblade X bayonet locking lugs protruding radially from collar
    for side in (-1.0, 1.0):
        res = bmesh.ops.create_cube(bm_core, size=1.0)
        verts = res["verts"]
        sx, sy, sz = 0.0036, 0.0044, 0.0014
        for v in verts:
            v.co.x = v.co.x * sx + side * 0.0092
            v.co.y = v.co.y * sy
            v.co.z = v.co.z * sz + (collar_top - 0.0011)

    # Add internal burst-resistance tabs inside bore (2 nubs)
    for side in (-1.0, 1.0):
        res = bmesh.ops.create_cube(bm_core, size=1.0)
        for v in res["verts"]:
            v.co.x = v.co.x * 0.0010
            v.co.y = v.co.y * 0.0012 + side * (bore_r - 0.0003)
            v.co.z = v.co.z * (ring_h * 0.55)

    finalize_mesh_obj(f"Ratchet_{code}_Core", bm_core, mat_core, smooth_angle_deg=30.0)

    # 3. Two Recessed Stainless Steel Rivet Heads at ±Y on outer core shoulder
    bm_steel = bmesh.new()
    for side in (-1.0, 1.0):
        for z_face in (z_top + 0.00035, z_bot - 0.00035):
            bmesh.ops.create_cone(
                bm_steel,
                cap_ends=True,
                cap_tris=False,
                segments=24,
                radius1=0.0013,
                radius2=0.0012,
                depth=0.0005,
                matrix=Matrix.Translation((0.0, side * 0.0114, z_face)),
            )
    finalize_mesh_obj(f"Ratchet_{code}_Fasteners", bm_steel, mat_steel, smooth_angle_deg=35.0)

    export_pair(out_glb, out_usdz)


def build_pinion_gear(bm, z_bot, z_top, teeth=12, r_root=0.0044, r_tip=0.00585, twist_rad=0.0):
    """Build a crisp involute-style Xtreme Dash pinion gear ring."""
    pts_per_tooth = 4
    total_pts = teeth * pts_per_tooth
    z_levels = [z_bot, z_bot + 0.00025, z_top - 0.00025, z_top]
    dr_levels = [-0.0002, 0.0, 0.0, -0.0002]

    rings = []
    for li, (z, dr) in enumerate(zip(z_levels, dr_levels)):
        frac = (z - z_bot) / max(1e-6, z_top - z_bot)
        ring = []
        for i in range(total_pts):
            sub = i % pts_per_tooth
            tooth_idx = i // pts_per_tooth
            base_ang = (tooth_idx / teeth) * 2.0 * math.pi + twist_rad * frac
            step = (2.0 * math.pi) / teeth
            if sub == 0:
                ang, r = base_ang + 0.06 * step, r_root
            elif sub == 1:
                ang, r = base_ang + 0.24 * step, r_tip + dr
            elif sub == 2:
                ang, r = base_ang + 0.56 * step, r_tip + dr
            else:
                ang, r = base_ang + 0.74 * step, r_root
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        rings.append(ring)

    # Outer gear walls
    for li in range(len(rings) - 1):
        for i in range(total_pts):
            ni = (i + 1) % total_pts
            bm.faces.new((rings[li][i], rings[li][ni], rings[li + 1][ni], rings[li + 1][i]))
    # Top and bottom cap to center
    c_bot = bm.verts.new((0.0, 0.0, z_bot))
    c_top = bm.verts.new((0.0, 0.0, z_top))
    for i in range(total_pts):
        ni = (i + 1) % total_pts
        bm.faces.new((c_bot, rings[0][ni], rings[0][i]))
        bm.faces.new((c_top, rings[-1][i], rings[-1][ni]))


def build_bit(code, out_glb, out_usdz):
    clear_scene()
    tip_style, teeth, height_mode, burst_ring, primary_hex, tip_metal = BIT_SPECS.get(
        code, ("flat", 12, "std", "wide", "#2B6CB0", False)
    )

    h_shift = {"under": -0.0020, "low": -0.0012, "std": 0.0, "high": 0.0016}[height_mode]
    # Center vertically around Z=0: total length ~26.5 mm (+h_shift)
    # Top shaft sits around +0.0132 m; tip touches bottom around -0.0132 m - h_shift
    z_top = 0.0132
    z_ring_top = 0.0068
    z_ring_bot = 0.0030
    z_gear_top = 0.0016
    z_gear_bot = -0.0026
    z_tip_bot = -0.0130 - h_shift

    mat_main = make_material(
        f"Bit_{code}_Body",
        primary_hex,
        metallic=0.04,
        roughness=0.22,
        coat=0.55,
        coat_rough=0.06,
    )
    mat_tip = (
        make_material(f"Bit_{code}_MetalTip", "#C5CED6", metallic=0.92, roughness=0.18, coat=0.05)
        if tip_metal
        else (
            make_material(f"Bit_{code}_RubberTip", "#1E2024", metallic=0.0, roughness=0.78, coat=0.0)
            if tip_style == "rubber_flat"
            else mat_main
        )
    )
    mat_accent = make_material(f"Bit_{code}_Collar", "#232830", metallic=0.08, roughness=0.35, coat=0.25)

    # 1. Upper Shaft + Burst-Resistance Ring + Lower Base Stem
    bm_body = bmesh.new()
    r_shaft = 0.00335
    r_burst = 0.00445 if burst_ring == "wide" else 0.00375
    r_collar = 0.00455

    # Shaft from z_gear_bot up to z_top
    shaft_profile = [
        (0.0,       z_gear_bot),
        (r_collar,  z_gear_bot),
        (r_collar,  z_gear_top),
        (r_shaft,   z_gear_top + 0.0004),
        (r_shaft,   z_ring_bot - 0.0003),
        (r_burst,   z_ring_bot),
        (r_burst,   z_ring_top),
        (r_shaft,   z_ring_top + 0.0003),
        (r_shaft,   z_top - 0.0006),
        (r_shaft - 0.0005, z_top),
        (0.0,       z_top),
    ]
    add_lathe_profile(bm_body, shaft_profile, segments=64)

    # Dual vertical alignment fins on top insertion shaft
    for side in (-1.0, 1.0):
        res = bmesh.ops.create_cube(bm_body, size=1.0)
        for v in res["verts"]:
            v.co.x = v.co.x * 0.0011 + side * (r_shaft + 0.0003)
            v.co.y = v.co.y * 0.0012
            v.co.z = v.co.z * 0.0048 + (z_top - 0.0034)

    # Xtreme Dash Pinion Gear
    twist = 0.55 if tip_style in ("vortex", "cyclone") else 0.0
    build_pinion_gear(bm_body, z_gear_bot, z_gear_top, teeth=teeth, r_root=0.00435, r_tip=0.00585, twist_rad=twist)

    # Special wide outer collars for Disc Ball / Elevate / Free Flat / Free Ball
    if tip_style == "disc_ball":
        disc_prof = [
            (0.0046, z_gear_bot - 0.0028),
            (0.0112, z_gear_bot - 0.0024),
            (0.0114, z_gear_bot - 0.0014),
            (0.0110, z_gear_bot - 0.0008),
            (0.0046, z_gear_bot - 0.0010),
            (0.0046, z_gear_bot - 0.0028),
        ]
        add_lathe_profile(bm_body, disc_prof, segments=72)
    elif tip_style == "elevate":
        # Wide tapered guide skirt characteristic of Elevate (E)
        skirt_prof = [
            (0.0044, z_gear_bot - 0.0062),
            (0.0098, z_gear_bot - 0.0032),
            (0.0102, z_gear_bot - 0.0012),
            (0.0044, z_gear_bot - 0.0004),
            (0.0044, z_gear_bot - 0.0062),
        ]
        add_lathe_profile(bm_body, skirt_prof, segments=72)
    elif tip_style in ("free_flat", "free_ball"):
        bm_collar = bmesh.new()
        col_prof = [
            (0.0046, z_gear_bot - 0.0048),
            (0.0076, z_gear_bot - 0.0044),
            (0.0078, z_gear_bot - 0.0016),
            (0.0046, z_gear_bot - 0.0012),
            (0.0046, z_gear_bot - 0.0048),
        ]
        add_lathe_profile(bm_collar, col_prof, segments=64)
        finalize_mesh_obj(f"Bit_{code}_FreeCollar", bm_collar, mat_accent, smooth_angle_deg=32.0)

    finalize_mesh_obj(f"Bit_{code}_Body", bm_body, mat_main, smooth_angle_deg=32.0)

    # 2. Tip Geometry (distinct sculpted tip per Bit archetype!)
    bm_tip = bmesh.new()
    z_neck = z_gear_bot
    z_mid = 0.5 * (z_neck + z_tip_bot)

    if tip_style in ("flat", "free_flat", "rubber_flat", "rush", "vortex", "cyclone", "kick"):
        r_tip = {"rush": 0.0033, "accel": 0.0048, "rubber_flat": 0.0046}.get(tip_style, 0.0041)
        prof = [
            (0.0,          z_tip_bot + 0.00055),  # recessed center dimple
            (r_tip * 0.42, z_tip_bot + 0.00055),
            (r_tip * 0.55, z_tip_bot),
            (r_tip - 0.0003, z_tip_bot),
            (r_tip,        z_tip_bot + 0.00045),
            (r_tip + 0.0005, z_mid),
            (0.0046,       z_neck),
            (0.0,          z_neck),
        ]
        add_lathe_profile(bm_tip, prof, segments=64)
    elif tip_style == "accel":
        prof = [
            (0.0,     z_tip_bot + 0.0005),
            (0.0024,  z_tip_bot + 0.0005),
            (0.0028,  z_tip_bot),
            (0.0052,  z_tip_bot),
            (0.0055,  z_tip_bot + 0.0006),
            (0.0052,  z_mid),
            (0.0046,  z_neck),
            (0.0,     z_neck),
        ]
        add_lathe_profile(bm_tip, prof, segments=64)
    elif tip_style in ("level", "zap"):
        # Multi-step concentric flat ring (Level / Zap)
        prof = [
            (0.0,    z_tip_bot),
            (0.0020, z_tip_bot),
            (0.0022, z_tip_bot + 0.0008),
            (0.0040, z_tip_bot + 0.0009),
            (0.0042, z_tip_bot + 0.0020),
            (0.0056, z_tip_bot + 0.0022),
            (0.0056, z_mid + 0.001),
            (0.0046, z_neck),
            (0.0,    z_neck),
        ]
        add_lathe_profile(bm_tip, prof, segments=64)
    elif tip_style in ("taper", "trans_point"):
        prof = [
            (0.0,    z_tip_bot + 0.00025),
            (0.0014, z_tip_bot + 0.00025),
            (0.0018, z_tip_bot),
            (0.0026, z_tip_bot),
            (0.0048, z_mid + 0.0005),
            (0.0046, z_neck),
            (0.0,    z_neck),
        ]
        add_lathe_profile(bm_tip, prof, segments=64)
    elif tip_style in ("point", "unite"):
        prof = [
            (0.0,    z_tip_bot - 0.0004),  # sharp center point
            (0.0009, z_tip_bot + 0.0003),
            (0.0018, z_tip_bot + 0.0003),
            (0.0038, z_tip_bot + 0.0004),
            (0.0045, z_tip_bot + 0.0016),
            (0.0046, z_neck),
            (0.0,    z_neck),
        ]
        add_lathe_profile(bm_tip, prof, segments=64)
    elif tip_style == "hexa":
        # Authentic 6-sided hexagonal prism tapering into a point!
        prof = [
            (0.0,    z_tip_bot - 0.0003),
            (0.0012, z_tip_bot + 0.0006),
            (0.0044, z_tip_bot + 0.0036),
            (0.0049, z_mid + 0.0012),
            (0.0046, z_neck),
            (0.0,    z_neck),
        ]
        add_lathe_profile(bm_tip, prof, segments=6)  # crisp 6-sided hexagonal tip!
    elif tip_style == "quake":
        # Eccentric off-center flat attack tip!
        prof = [
            (0.0,    z_tip_bot),
            (0.0032, z_tip_bot),
            (0.0036, z_tip_bot + 0.0008),
            (0.0038, z_mid),
            (0.0044, z_neck),
            (0.0,    z_neck),
        ]
        add_lathe_profile(bm_tip, prof, segments=48)
        # Shift bottom vertices asymmetrically for authentic Quake jump profile
        for v in bm_tip.verts:
            if v.co.z < z_neck - 0.001:
                t = (z_neck - v.co.z) / max(1e-6, z_neck - z_tip_bot)
                v.co.x += 0.0018 * t
                v.co.z += 0.0008 * (v.co.x / 0.005) * t
    elif tip_style in ("ball", "disc_ball", "free_ball", "wide_ball", "orb", "glide"):
        r_ball = {
            "orb": 0.0025,
            "ball": 0.0038,
            "disc_ball": 0.0038,
            "free_ball": 0.0037,
            "wide_ball": 0.0046,
            "glide": 0.0054,
        }[tip_style]
        z_center = z_tip_bot + r_ball
        prof = []
        steps = 12
        for s in range(steps + 1):
            phi = -math.pi * 0.5 + (math.pi * 0.52) * (s / steps)
            prof.append((max(0.0, r_ball * math.cos(phi)), z_center + r_ball * math.sin(phi)))
        prof.extend([(0.0046, z_neck), (0.0, z_neck)])
        add_lathe_profile(bm_tip, prof, segments=64)
    elif tip_style in ("needle", "spike", "bound_spike", "dot", "wedge"):
        r_pt = {"needle": 0.0005, "spike": 0.00035, "bound_spike": 0.0006, "dot": 0.0011, "wedge": 0.0006}[tip_style]
        segs_tip = 64 if tip_style != "wedge" else 24
        prof = [
            (0.0,    z_tip_bot),
            (r_pt,   z_tip_bot + 0.00035),
            (0.0034, z_tip_bot + 0.0045),
            (0.0046, z_neck),
            (0.0,    z_neck),
        ]
        add_lathe_profile(bm_tip, prof, segments=segs_tip)
        if tip_style == "dot":
            # Add small tactile friction micro-dots around the defense dome
            for k in range(8):
                ang = 2.0 * math.pi * k / 8
                bmesh.ops.create_icosphere(
                    bm_tip,
                    subdivisions=2,
                    radius=0.00045,
                    matrix=Matrix.Translation((0.0021 * math.cos(ang), 0.0021 * math.sin(ang), z_tip_bot + 0.0022)),
                )
    else:  # elevate tip core
        prof = [
            (0.0,    z_tip_bot),
            (0.0026, z_tip_bot),
            (0.0032, z_tip_bot + 0.0012),
            (0.0045, z_neck),
            (0.0,    z_neck),
        ]
        add_lathe_profile(bm_tip, prof, segments=64)

    finalize_mesh_obj(f"Bit_{code}_Tip", bm_tip, mat_tip, smooth_angle_deg=28.0 if tip_style == "hexa" else 34.0)
    export_pair(out_glb, out_usdz)


def export_pair(out_glb: Path, out_usdz: Path):
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    out_usdz.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")

    # Export GLB (Y-up, glTF 2.0, embedded binary)
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )

    # Export USDZ (Y-up, meters, RealityKit / ARKit compatible)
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


def render_qa_turnaround(out_png: Path, cam_dist=0.056, elev_deg=30.0):
    """Render a crisp studio Cycles/EEVEE thumbnail of the currently built part."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = False

    # Studio neutral dark slate world (accurate exposure for rich polymer colors)
    world = bpy.data.worlds.new("QAWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.045, 0.050, 0.060, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    # Key + Fill + Rim area lights tuned for 3-5 cm macro studio scale
    for name, loc, energy, size in [
        ("Key", (0.08, -0.07, 0.09), 0.28, 0.09),
        ("Fill", (-0.08, -0.05, 0.04), 0.11, 0.12),
        ("Rim", (0.0, 0.09, 0.06), 0.22, 0.07),
    ]:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lobj)
        lobj.location = loc
        direction = Vector((0, 0, 0)) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # Camera (set near clip to 1 mm for 3-5 cm Beyblade parts!)
    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = 72
    cam_data.clip_start = 0.001
    cam_data.clip_end = 10.0
    cam_obj = bpy.data.objects.new("QACam", cam_data)
    scene.collection.objects.link(cam_obj)
    rad = math.radians(elev_deg)
    cam_loc = Vector((cam_dist * math.cos(rad) * 0.72, -cam_dist * math.cos(rad) * 0.72, cam_dist * math.sin(rad)))
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = (Vector((0, 0, 0)) - cam_loc).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    out_png.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["pilot", "all"], default="pilot")
    ap.add_argument("--render-qa", action="store_true")
    args = ap.parse_args(argv)

    out_root = Path(args.out)
    if args.mode == "pilot":
        ratchets = ["3-60", "9-60", "1-60", "0-80", "M-85"]
        bits = ["F", "B", "H", "DB", "E", "MN", "Q", "R"]
    else:
        ratchets = sorted(RATCHET_PALETTES.keys())
        bits = sorted(BIT_SPECS.keys())

    manifest = {"ratchets": [], "bits": []}

    for code in ratchets:
        slug = f"ratchet-{code.lower()}"
        glb = out_root / "ratchets" / f"{slug}.glb"
        usdz = out_root / "ratchets" / f"{slug}.usdz"
        build_ratchet(code, glb, usdz)
        if args.render_qa:
            render_qa_turnaround(out_root / "qa" / f"{slug}.png", cam_dist=0.086, elev_deg=38.0)
        tris = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH")
        manifest["ratchets"].append({
            "code": code,
            "slug": slug,
            "glb": str(glb),
            "usdz": str(usdz),
            "tris": tris,
            "glb_bytes": glb.stat().st_size,
            "usdz_bytes": usdz.stat().st_size,
        })
        print(f"[RATCHET] {code:6s} tris={tris:5d} glb={glb.stat().st_size//1024:3d}KB usdz={usdz.stat().st_size//1024:3d}KB")

    for code in bits:
        slug = f"bit-{code.lower()}"
        glb = out_root / "bits" / f"{slug}.glb"
        usdz = out_root / "bits" / f"{slug}.usdz"
        build_bit(code, glb, usdz)
        if args.render_qa:
            render_qa_turnaround(out_root / "qa" / f"{slug}.png", cam_dist=0.078, elev_deg=18.0)
        tris = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH")
        manifest["bits"].append({
            "code": code,
            "slug": slug,
            "glb": str(glb),
            "usdz": str(usdz),
            "tris": tris,
            "glb_bytes": glb.stat().st_size,
            "usdz_bytes": usdz.stat().st_size,
        })
        print(f"[BIT]     {code:6s} tris={tris:5d} glb={glb.stat().st_size//1024:3d}KB usdz={usdz.stat().st_size//1024:3d}KB")

    (out_root / "tier1_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"DONE: {len(manifest['ratchets'])} ratchets, {len(manifest['bits'])} bits.")


if __name__ == "__main__":
    main()

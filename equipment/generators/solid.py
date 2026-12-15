"""Small indexed-mesh construction kit. Design in mm, Z up. Write Y-up metres."""

from collections import defaultdict
from math import cos, sin, pi, tau, atan2, hypot
import bpy
import bmesh

PALETTE = {
    "ice": "c2e8f8",
    "glass": "b7d9eb",
    "smoke": "5a6471",
    "carbon": "21242c",
    "black": "15181e",
    "ink": "0a0d12",
    "slate": "465060",
    "gunmetal": "686e77",
    "satin": "a8b1b7",
    "alloy": "d8e3e8",
    "white": "edf1f6",
    "mist": "d7e0e9",
    "acid": "abec21",
    "lime": "7dde12",
    "green": "35b83a",
    "jade": "00a389",
    "turquoise": "06bbaf",
    "teal": "10827f",
    "moss": "62ad62",
    "yellow": "ffca09",
    "gold": "efb64c",
    "orange": "ff690d",
    "amber": "fb9222",
    "silver": "a7b3c4",
    "red": "e22024",
    "ruby": "a90820",
    "pink": "ff2269",
    "magenta": "dd1788",
    "blue": "2263cf",
    "navy": "192a60",
    "cyan": "10bade",
    "sky": "188bea",
    "royal": "2d3ed6",
    "violet": "7042bd",
    "indigo": "4a46cd",
    "lilac": "9882fd",
    "denim": "2a4362",
    "pearl": "fbfcff",
    "soft": "34373c",
    "cord": "b2b9bd",
}
MATERIALS = {}
BATCH = defaultdict(lambda: [[], []])


def clear():
    BATCH.clear()
    MATERIALS.clear()
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for store in (bpy.data.meshes, bpy.data.materials):
        for item in list(store):
            if item.users == 0:
                store.remove(item)


def material(name):
    if name in MATERIALS:
        return MATERIALS[name]
    base, _, finish = name.partition(":")
    rgb = PALETTE[base]
    alpha = dict(clear=0.135, tinted=0.36, resin=0.8, film=0.35).get(finish, 1)
    metal = 0.71 if base in ("silver", "alloy", "gunmetal", "gold", "satin") else 0.02
    rough = dict(
        clear=0.12, tinted=0.16, resin=0.21, matte=0.65, gloss=0.18, fabric=0.84
    ).get(finish, 0.29 if base not in ("soft", "cord") else 0.58)
    if finish == "fabric":
        metal = 0
    color = tuple((int(rgb[k : k + 2], 16) / 255) ** 2.2 for k in (0, 2, 4)) + (1.0,)
    mat = bpy.data.materials.new(name=name.replace(":", "_"))
    mat.use_nodes = True
    mat.diffuse_color = color[:3] + (alpha,)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for key, value in (
        ("Base Color", color),
        ("Alpha", alpha),
        ("Metallic", metal),
        ("Roughness", rough),
    ):
        bsdf.inputs[key].default_value = value
    if alpha < 1:
        mat.surface_render_method = "BLENDED"
        mat.show_transparent_back = False
        mat.use_backface_culling = True
    MATERIALS[name] = mat
    return mat


def add(group, paint, vertices, faces):
    vs, fs = BATCH[group, paint]
    base = len(vs)
    vs.extend(vertices)
    fs.extend(tuple(i + base for i in face) for face in faces)


def finish(mirror=False):
    for (group, paint), (vs, fs) in BATCH.items():
        name = group + "__" + paint.replace(":", "_")
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(
            [
                (x * (-0.001 if mirror else 0.001), y * 0.001, z * 0.001)
                for x, y, z in vs
            ],
            [],
            fs,
        )
        if mesh.validate():
            raise ValueError(f"degenerate mesh: {name}")
        bm = bmesh.new()
        bm.from_mesh(mesh)
        # The open dish has no enclosed volume. Keep its authored upward winding.
        if group != "ContactBowl":
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for face in bm.faces:
            face.smooth = True
        for edge in bm.edges:
            edge.smooth = edge.calc_face_angle(pi) < 0.59
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.materials.append(material(paint))
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.select_set(True)
    bpy.context.view_layer.update()


def polar(r, angle):
    return r * cos(angle), r * sin(angle)


def move(x, y, u, v, angle=0):
    return x + u * cos(angle) - v * sin(angle), y + u * sin(angle) + v * cos(angle)


def circular(x, y, rx, ry, n=48, yaw=0):
    return [
        move(x, y, rx * cos(i * tau / n), ry * sin(i * tau / n), yaw) for i in range(n)
    ]


def rounded(x, y, w, d, r, yaw=0, n=5):
    """Rounded rectangle sampled ccw, including tangencies."""
    r = min(r, w * 0.499, d * 0.499)
    if r < 0.0001:
        return [
            move(x, y, a * w / 2, b * d / 2, yaw)
            for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))
        ]
    pts = []
    for k, (a, b) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1):
            u, v = polar(r, (k + i / n) * pi / 2)
            pts.append(move(x, y, a * (w / 2 - r) + u, b * (d / 2 - r) + v, yaw))
    return pts


def layer(points, z):
    return [(x, y, z) for x, y in points]


def shell(group, paint, rings, loop=False, capped=True):
    """Loft equal-length sections. A closed profile can be hollow."""
    n = len(rings[0])
    m = len(rings)
    assert n >= 3 and all(len(row) == n for row in rings)
    faces = []
    for i in range(m if loop else m - 1):
        a, b = i * n, (i + 1) % m * n
        faces.extend((a + j, a + (j + 1) % n, b + (j + 1) % n, b + j) for j in range(n))
    if not loop and capped:
        faces += [tuple(reversed(range(n))), tuple(range((m - 1) * n, m * n))]
    add(group, paint, [p for ring in rings for p in ring], faces)


def box(g, p, x, y, z, w, d, h, r=0, bevel=0, yaw=0, n=4):
    b = min(bevel, 0.44 * min(w, d, h), r * 0.85 if r else bevel)
    sections = (
        [(0, 0), (h, 0)]
        if not b
        else [
            (0, b),
            (b * 0.35, b * 0.22),
            (b, 0),
            (h - b, 0),
            (h - b * 0.35, b * 0.22),
            (h, b),
        ]
    )
    shell(
        g,
        p,
        [
            layer(rounded(x, y, w - 2 * i, d - 2 * i, r - i, yaw, n), z + k)
            for k, i in sections
        ],
    )


def frame(g, p, x, y, z, w, d, h, r, thickness, yaw=0, n=5):
    a = rounded(x, y, w, d, r, yaw, n)
    b = rounded(
        x, y, w - 2 * thickness, d - 2 * thickness, max(0.01, r - thickness), yaw, n
    )
    shell(g, p, [layer(a, z), layer(a, z + h), layer(b, z + h), layer(b, z)], loop=True)


def plate(g, p, points, z, h):
    shell(g, p, [layer(points, z), layer(points, z + h)])


def disk(g, p, x, y, z, r, h, n=40, bevel=0, ry=None, yaw=0):
    b = min(bevel, h * 0.45, r * 0.45)
    profile = [(0, 0), (h, 0)] if not b else [(0, b), (b, 0), (h - b, 0), (h, b)]
    shell(
        g,
        p,
        [
            layer(circular(x, y, r - i, (ry or r) - i, n, yaw), z + k)
            for k, i in profile
        ],
    )


def ring(g, p, x, y, z, r, inner, h, n=48, ry=None):
    a = circular(x, y, r, ry or r, n)
    b = circular(x, y, inner, (ry or r) * inner / r, n)
    shell(g, p, [layer(a, z), layer(a, z + h), layer(b, z + h), layer(b, z)], loop=True)


def path(g, p, points, r, n=8, closed=False):
    """Tube on a polyline, with longitudinal seam in the horizontal plane."""
    sections = []
    for i, (x, y, z) in enumerate(points):
        x1, y1, z1 = points[i - 1] if i or closed else points[0]
        x2, y2, z2 = (
            points[(i + 1) % len(points)]
            if closed
            else points[min(i + 1, len(points) - 1)]
        )
        a = atan2(y2 - y1, x2 - x1)
        b = atan2(z2 - z1, hypot(x2 - x1, y2 - y1))
        sections.append(
            [
                (
                    x + r * (-sin(a) * cos(t) - cos(a) * sin(b) * sin(t)),
                    y + r * (cos(a) * cos(t) - sin(a) * sin(b) * sin(t)),
                    z + r * cos(b) * sin(t),
                )
                for t in (j * tau / n for j in range(n))
            ]
        )
    shell(g, p, sections, loop=closed)


def screw(x, y, z, r=1.7):
    disk("Socket", "ink", x, y, z - 0.26, r * 1.27, 0.31, 16)
    disk("Fastener", "satin", x, y, z, r, 0.24, 16, 0.08)
    for a in (0.3, 0.3 + pi / 2):
        box("Drive", "slate", x, y, z + 0.24, 1.34 * r, 0.27 * r, 0.06, yaw=a)

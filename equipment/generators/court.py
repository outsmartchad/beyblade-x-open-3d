"""Court profiles and exchange data, no Blender import.

Plan view looks down +Y towards the origin. +X is right, +Z is the front.
Each open segment is specified relative to the front or the back in plan.
All dimensions are independent estimates in millimetres. They are deliberately
editable, so a measured profile can replace any one of these prototypes.
"""

from math import pi, tau, sin, cos, exp, radians, hypot, atan2

# shell width, length, track semi axes, dish depth, offset to rear, windows
# Angles are counter-clockwise from the right. Zero degrees is 3 o'clock.
FRONT = [(270, 18, "xtreme"), (227, 12, "over"), (313, 12, "over")]
PROFILES = {
    "standard": (438, 438, 168, 168, 30, 9, FRONT),
    "wide": (
        590,
        432,
        229,
        171,
        29,
        11,
        [(270, 16, "over"), (39, 12, "xtreme"), (141, 12, "xtreme")],
    ),
    "double": (436, 438, 166, 165, 32, 9, FRONT),
    "infinity": (
        371,
        482,
        139,
        191,
        27,
        0,
        [
            (90, 17, "xtreme"),
            (270, 17, "xtreme"),
            (55, 12, "over"),
            (125, 12, "over"),
            (235, 12, "over"),
            (305, 12, "over"),
        ],
    ),
    "compact": (349, 444, 134, 168, 28, 8, FRONT),
    "bucket": (334, 334, 127, 127, 24, 0, []),
    "folding": (359, 359, 139, 139, 25, 4, FRONT),
    "drop": (368, 432, 141, 160, 31, 7, FRONT),
    "sneak": (365, 423, 139, 159, 29, 5, FRONT),
}
# The ring samples also define the triangles exported into the visual GLB.
N = 240
BANDS = [i / 24 for i in range(1, 25)]


def offset(a, b):
    return atan2(sin(a - b), cos(a - b))


def bell(a, b, w, p=2):
    return exp(-((abs(offset(a, b)) / w) ** p))


def make(layout):
    w, d, rx, rz, depth, rear, exits = PROFILES[layout]
    points = []
    edges = []
    for i in range(N):
        t = i * tau / N
        x, z = rx * cos(t), -rz * sin(t)
        # An inward cam on the rear line, two opposing cams on infinity.
        if layout == "infinity":
            x *= 1 - 0.16 * bell(t, 0, 0.16, 4) - 0.16 * bell(t, pi, 0.16, 4)
            x *= 1 + 0.063 * (sin(2 * t) ** 2)
        elif layout == "wide":
            z += 23 * bell(t, pi / 2, 0.24, 6) - 27 * bell(t, -pi / 2, 0.4, 6)
            z -= 12 * bell(t, 0.68, 0.3) + 12 * bell(t, pi - 0.68, 0.3)
        elif layout == "bucket":
            f = (cos(t) ** 8 + sin(t) ** 8) ** (-1 / 8)
            x, z = x * f, z * f
        else:
            z += 29 * bell(t, pi / 2, 0.145, 4)
            z -= 3.8 * (bell(t, pi / 2 - 0.28, 0.17) + bell(t, pi / 2 + 0.28, 0.17))
            x *= 1 + 0.012 * cos(4 * t)
        if i % (N // 2) == 0:
            z = 0
        points.append([round(x, 4), round(z, 4)])
        u = t + pi / N
        edges.append(
            next(
                (
                    kind
                    for start, span, kind in exits
                    if abs(offset(u, radians(start))) < radians(span)
                ),
                "wall",
            )
        )
    rings = []
    for q in BANDS:
        # Flatter central spin zone and banked perimeter. Radial progression
        # stays strictly increasing even at the rear deflector.
        h = depth * (0.70 * q**2 + 0.30 * q**4)
        if layout == "double":
            h += 2.8 * exp(-(((q - 0.47) / 0.065) ** 2))
        if layout == "drop":
            h += 3.5 * exp(-(((q - 0.77) / 0.078) ** 2))
        if layout == "sneak":
            h -= 1.6 * exp(-(((q - 0.81) / 0.085) ** 2))
        rings.append([round(q, 7), round(h, 5)])
    court = dict(
        schema="321goshoot.court/1",
        layout=layout,
        units="mm",
        axes="Y up, +Z front",
        measured=False,
        footprint=[w, d],
        rearOffset=rear,
        track=points,
        gates=edges,
        # Keep the hub of the dish circular under the cams.
        bias=[round((x / rx) ** 2 + (z / rz) ** 2 - 1, 6) for x, z in points],
        profile=rings,
        toothHeight=0 if layout == "bucket" else 6.5,
        guardOffset=24,
        guardHeight=54 if layout != "bucket" else 66,
        secondaryRadius=0.47 if layout == "double" else None,
        secondaryHeight=6.5 if layout == "double" else 0,
    )
    court["guard"] = barriers(court)
    if layout not in ("folding", "bucket"):
        court["cover"] = dict(
            opening=[min(w * 0.332, 161), min(d * 0.324, 149)]
            if layout != "infinity"
            else [124, 145],
            centerZ=rear * 0.45,
            underside=depth + court["guardHeight"] + 9,
        )
    return court


def at(court, i, distance=0, y=0):
    """Point offset from the track in the horizontal local normal direction."""
    line = court["track"]
    x, z = line[i % N]
    x1, z1 = line[(i - 1) % N]
    x2, z2 = line[(i + 1) % N]
    L = hypot(z2 - z1, x2 - x1)
    return x - (z2 - z1) * distance / L, -z - (x2 - x1) * distance / L, y


def surface(court):
    verts = [(0.0, 0.0, 0.0)]
    faces = []
    last = None
    for q, h in court["profile"]:
        start = len(verts)
        verts.extend(
            (q * x, -q * z, h * (1 + f * (1 - q * q) ** 2))
            for (x, z), f in zip(court["track"], court["bias"])
        )
        for j in range(N):
            a, b = j, (j + 1) % N
            if last is None:
                faces.append((0, start + a, start + b))
            else:
                faces.extend(
                    ((last + a, start + a, start + b), (last + a, start + b, last + b))
                )
        last = start
    return verts, faces


def perimeter(court, i, inset):
    """Ray from playable centre to the shell, including chamfered corners."""
    w, d = court["footprint"]
    x, z = court["track"][i % N]
    y = -z
    a, b = w / 2 - inset, d / 2 - inset
    dy = court["rearOffset"]
    cut = min(w, d) * 0.085
    t = min(
        a / max(0.001, abs(x)),
        (b - (dy if y > 0 else -dy)) / max(0.001, abs(y)),
        (a + b - cut - (dy if y > 0 else -dy)) / (abs(x) + abs(y)),
    )
    return x * t, y * t


def barriers(court):
    points = []
    for i, (x, z) in enumerate(court["track"]):
        r = hypot(x, z)
        bx, by = perimeter(court, i, 12)
        t = (
            min(1 + court["guardOffset"] / r, hypot(bx, by) / r)
            if court["layout"] != "bucket"
            else hypot(bx, by) / r
        )
        points.append([round(x * t, 4), round(z * t, 4)])
    return points

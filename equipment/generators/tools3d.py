"""Logo-free, nonfunctional display models of field accessories, dimensions in mm."""

from math import sin, cos, pi, tau
from solid import (
    plate,
    box,
    shell,
    frame,
    disk,
    ring,
    move,
    layer,
    path,
    circular,
    screw,
)


def armor(g, p, x, y, z, outline, h, b=1, scale=1):
    radius = max(max(abs(a), abs(b)) for a, b in outline)
    shrink = 1 - b / radius
    levels = [(0, shrink), (b, 1), (h - b, scale), (h, scale * shrink)]
    shell(
        g, p, [[(x + u * k, y + v * k, z + dz) for u, v in outline] for dz, k in levels]
    )


def slots(x, y, z, n, span, w, depth, yaw=0, color="soft"):
    for i in range(n):
        a, b = move(x, y, 0, span * ((i + 0.5) / n - 0.5), yaw)
        box("Tread", color, a, b, z, w, 0.52 * span / n, depth, 0.44, 0.18, yaw, 2)


def arrow(g, p, x, y, z, s=1, yaw=0):
    plate(
        g,
        p,
        [
            move(x, y, s * u, s * v, yaw)
            for u, v in ((-3, -4), (3, 0), (-3, 4), (-3, 1.9), (-0.28, 0), (-3, -1.9))
        ],
        z,
        0.24,
    )


def drive(x, y, z, color, small=False):
    """Exposed underside. Omit the internal mechanism."""
    size = 0.82 if small else 1
    disk("Hub", "ink", x, y, z - 3, 17 * size, 3.2, 48, 0.5)
    disk("Coupling", color, x, y, z - 6, 14.5 * size, 4, 48, 0.55)
    ring("Coupling", "slate", x, y, z - 6.3, 12.7 * size, 10.2 * size, 1, 36)
    ring("Boss", color, x, y, z - 8, 7.1 * size, 4.7 * size, 2, 24)
    disk("Axle", "satin", x, y, z - 7.65, 3.25 * size, 2.6, 12, 0.3)
    for k in range(3):
        a = k * tau / 3
        px, py = move(x, y, 11 * size, 0, a)
        disk("Clutch", color, px, py, z - 7, 3.5, 3.2, 16, 0.5)
        poly = [
            move(x, y, u * size, v * size, a)
            for u, v in ((9, -4), (13, -4), (14, 1), (12, 3), (9, 2))
        ]
        plate("Fork", color, poly, z - 12, 6.2)
        plate(
            "Lip",
            color,
            [
                move(x, y, u * size, v * size, a)
                for u, v in ((9, -2), (14, -2), (13, 5), (10, 6))
            ],
            z - 13,
            2,
        )
    for i in range(12):
        a = tau * i / 12
        u, v = move(x, y, 15.6 * size, 0, a)
        box("Mechanism", "carbon", u, v, z - 4, 2.6, 2.8, 2, 0.4, 0.24, a, 2)


def dock(x, y, z, color):
    for s in [-1, 1]:
        box("AccessoryLock", color, x, y + 5 * s, z, 21, 3, 4, 0.8, 0.5)
        box("AccessoryLip", "slate", x, y + 6 * s, z + 2.1, 17, 3, 2.2, 0.8, 0.4)
    for s in [-1, 1]:
        disk("LockCatch", "carbon", x + s * 6, y, z, 2.5, 1.3, 20, 0.3)


def bar(x, y, z, c, s=1):
    box("TBar", c, x + 2 * s, y, z - 3.75 * s, 8 * s, 34 * s, 7.5 * s, 3 * s, 1.2 * s)
    box(
        "TBarInset",
        c,
        x + 2 * s,
        y,
        z + 3.3 * s,
        4.4 * s,
        26 * s,
        1.2 * s,
        1.7 * s,
        0.44 * s,
    )
    disk("Stop", c, x + 2 * s, y, z - 5 * s, 6.1 * s, 10 * s, 32, 0.9 * s)
    disk("StopRing", c, x + 2 * s, y, z + 5 * s, 4.6 * s, 0.75 * s, 24, 0.2 * s)
    disk("StopCap", "carbon", x + 2 * s, y, z + 5.75 * s, 2 * s, 0.5 * s, 16, 0.2 * s)
    for side in (-1, 1):
        for i in range(4):
            box(
                "TBarRib",
                c,
                x + 2 * s,
                y + side * (8 + i * 2.3) * s,
                z - 3 * s,
                9.1 * s,
                1.2 * s,
                6 * s,
                0.55 * s,
                0.32 * s,
            )


def pull(x, y, z, color, style, short=False):
    """Display poses of a flexible toothed strip, loop, long T or sculpted fin."""
    long = style in ("hold", "long", "clip")
    length = (206 if long else 151) if not short else 121
    length += 18 if style == "dragon" else 0
    width = 4.4 if short else 5.7

    def center(u):
        k = max(0, -u - 32) / (length - 32)
        return (x + u, y - 18 * k * k, z - 3.2 * k**3)

    def edge(u, w, h):
        xx, yy, zz = center(u)
        return (xx, yy + w, zz + h)

    positions = [-length + i * (length + 46) / 56 for i in range(57)]
    shell(
        "Ripcord",
        color,
        [
            [
                edge(u, k * width, a)
                for k, a in (
                    (-0.44, -1.5),
                    (0.4, -1.5),
                    (0.5, -1.1),
                    (0.5, 1.1),
                    (0.4, 1.5),
                    (-0.44, 1.5),
                )
            ]
            for u in positions
        ],
    )
    for i in range(int((length + 40) / 3.2)):
        u = -length + 2 + i * 3.2
        a, b, h = center(u)
        shape = [
            (a - 1.34, b - width * 0.39),
            (a - 0.6, b - width * 0.75),
            (a + 0.77, b - width * 0.75),
            (a + 1.22, b - width * 0.39),
        ]
        plate("CordTeeth", color, shape, h - 1.45, 2.9)
    path("Spine", color, [edge(t, 1, 1.4) for t in positions], 0.42, 5)
    x1, y1, z1 = center(-length)
    disk("EndCap", color, x1, y1, z1 - 1.6, 3.26, 3.2, 16, 0.4)
    disk("EndPunch", "ink", x1, y1, z1 + 1.6, 1.34, 0.19, 12)
    if long:
        bar(x + 48, y, z, color)
    elif style == "dragon":
        # Three pairs of abstract fins. No printed graphics or emblems.
        x += 43
        armor(
            "HandleBlock",
            color,
            x + 9,
            y,
            z - 4,
            [(-10, -4), (-2, -6), (14, -3), (20, 0), (14, 3), (-2, 6), (-10, 4)],
            8,
            0.8,
        )
        for side in (-1, 1):
            for i in range(3):
                a = x + 8 * i
                plate(
                    "Fin",
                    color,
                    [
                        (a + u, y + side * v)
                        for u, v in ((0, 3), (2, 7), (12, 16 - i * 2), (10, 6), (14, 3))
                    ],
                    z - 2,
                    5,
                )
                plate(
                    "FinInlay",
                    "navy",
                    [
                        (a + u, y + side * v)
                        for u, v in ((3, 6), (10, 13 - i * 2), (8, 6))
                    ],
                    z + 3,
                    0.5,
                )
            disk("Index", "alloy", x + 8, y + 3 * side, z + 4, 1.4, 0.6, 12)
    elif short:
        box("PullTab", color, x + 48, y, z - 2, 9, 19, 4, 2, 0.7)
        disk("TabCap", color, x + 48, y, z + 2, 3, 1.4, 14, 0.3)
    else:
        shell(
            "Loop",
            color,
            [
                layer([(x + u, y + v) for u, v in shape], z + level)
                for level, shape in [
                    (
                        -2.7,
                        [
                            (41, -4),
                            (53, -11),
                            (76, -11),
                            (84, -5),
                            (84, 5),
                            (76, 11),
                            (53, 11),
                            (41, 4),
                        ],
                    ),
                    (
                        2.7,
                        [
                            (41, -4),
                            (53, -11),
                            (76, -11),
                            (84, -5),
                            (84, 5),
                            (76, 11),
                            (53, 11),
                            (41, 4),
                        ],
                    ),
                    (
                        2.7,
                        [
                            (49, -2),
                            (55, -7),
                            (74, -7),
                            (79, -4),
                            (79, 4),
                            (74, 7),
                            (55, 7),
                            (49, 2),
                        ],
                    ),
                    (
                        -2.7,
                        [
                            (49, -2),
                            (55, -7),
                            (74, -7),
                            (79, -4),
                            (79, 4),
                            (74, 7),
                            (55, 7),
                            (49, 2),
                        ],
                    ),
                ]
            ],
            loop=True,
        )
        for side in (-1, 1):
            for k in range(6):
                box(
                    "LoopRidge",
                    color,
                    x + 55 + k * 3.5,
                    y + side * 10.5,
                    z - 2,
                    1.3,
                    2.2,
                    4,
                    0.4,
                    0.34,
                )


def winder(row):
    fam = row["family"]
    c, p, a = row["colors"]
    small = fam == "entry"
    x = 52 if fam == "long" else (32 if small else 28)
    if small:
        box("Puck", c, x, 0, 0, 40, 35, 12, 6, 1.3)
        box("Belt", a, x, 0, 10, 41, 36, 3, 5, 0.7)
        box("Top", c, x, 0, 13, 38, 32, 6, 4, 1.2)
        box("Insert", a, x, 0, 19, 29, 7, 1, 1.2, 0.32)
        slots(x, 0, 20, 3, 6, 19, 0.6, 0.02, c)
        for s in (-1, 1):
            screw(x - 13, 10 * s, 19, 1.3)
            box("Rivet", c, x + 13, 10 * s, 18, 5, 5, 2, 2, 0.4)
        pull(x, 0, 7, p, fam, True)
        drive(x, 0, 0, a, True)
        return
    shape = [
        (-30, -15),
        (-24, -21),
        (-13, -21),
        (-9, -24),
        (16, -24),
        (19, -20),
        (27, -20),
        (31, -15),
        (31, 14),
        (25, 20),
        (16, 20),
        (12, 23),
        (-9, 23),
        (-15, 20),
        (-25, 20),
        (-30, 14),
    ]
    armor("LowerShell", c, x, 0, 0, shape, 9.3, 1.25)
    armor("PartingLine", "ink", x, 0, 9.2, shape, 1.25, 0.28)
    armor("TopShell", c, x, 0, 10.4, shape, 12.8, 1.3, 0.94)
    for s in (-1, 1):
        box("Feed", a, x + s * 30, 0, 10.4, 4, 14, 9, 1, 0.68)
        box("FeedOpening", "ink", x + s * 32, 0, 12.1, 1, 9, 5.7, 0.34, 0.2)
        for sx in (-1, 1):
            screw(x + sx * 20, 14.8 * s, 23.2)
            box("Bridge", c, x + sx * 23, 10 * s, 22.7, 5, 5, 1.5, 1, 0.6)
        box("SidePort", a, x + 2, s * 22.5, 4.8, 23, 6, 12, 1.6, 0.65)
        box("LockOpening", "ink", x + 2, s * 25.4, 8, 16, 1.5, 5, 1, 0.45)
        for k in range(-2, 3):
            box("LatchTeeth", c, x + 2 + k * 3, s * 26, 6.8, 1.4, 1.7, 8, 0.5, 0.35)
    dock(x, 19, 6, c)
    box("Inset", a, x, 0, 23, 54, 15, 1, 3, 0.42)
    plate(
        "Cover",
        c,
        [
            (x + u, v)
            for u, v in (
                (-24, -6),
                (-10, -6),
                (-6, -9),
                (15, -9),
                (24, -5),
                (24, 5),
                (14, 9),
                (-6, 9),
                (-10, 6),
                (-24, 6),
            )
        ],
        24,
        0.9,
    )
    box("Catch", a, x + 9, 0, 24.9, 21, 13, 1.2, 3, 0.45)
    screw(x + 7, 0, 26.1, 1.85)
    arrow("Direction", "satin", x - 1, 0, 26.15, 0.8)
    for s in (-1, 1):
        slots(x - 7, s * 15, 23.2, 4, 11, 8, 0.68, pi / 2, a)
    disk("Release", a, x - 16, 0, 24.9, 4.6, 2.6, 24, 0.5)
    disk("ReleaseButton", "soft", x - 16, 0, 27.5, 3.4, 0.6, 20, 0.16)
    pull(x, 0, 15, p, fam)
    drive(x, 0, 0, a)


def build(row):
    cat = row["category"]
    if cat == "launcher":
        if row["family"] == "string":
            string_launcher(row)
        elif row["family"] in ("hold", "clip"):
            extended(row)
        else:
            winder(row)
    elif cat == "case":
        case(row)
    elif cat == "pass":
        battle_pass(row)
    elif cat == "sticker":
        sheet(row)
    elif cat == "grip":
        grip(row)
    else:
        raise ValueError(cat)


def string_launcher(row):
    c, p, a = row["colors"]
    left = row.get("spin") == "left"
    x = -6
    poly = [
        (-45, -14),
        (-40, -20),
        (-9, -20),
        (-5, -23),
        (20, -23),
        (23, -20),
        (35, -20),
        (42, -14),
        (42, 14),
        (35, 20),
        (23, 20),
        (20, 23),
        (-5, 23),
        (-9, 20),
        (-40, 20),
        (-45, 14),
    ]
    armor("Casing", c, x, 0, 0, poly, 10, 0.95, 0.98)
    armor("Seam", "ink", x, 0, 9.7, poly, 1.35, 0.28, 0.985)
    armor("Upper", c, x, 0, 11, poly, 14.5, 1.75, 0.97)
    # Flat back and bevelled side rails around the handle aperture.
    for side in (-1, 1):
        s = side * 17.5
        box("Shoulder", c, x - 6, s, 22.8, 62, 5.5, 4.15, 1.5, 0.56)
        for j in (-27, -20, 21):
            box("ShoulderCap", c, x + j, s, 26.7, 5, 4, 1.5, 0.75, 0.35)
        box("ShoulderPort", a, x + 11, side * 22, 3.8, 22, 5, 14, 1, 0.5)
        box("Dock", c, x + 10, side * 23.7, 2.7, 26, 4.4, 14, 1, 0.45)
        box("DockWindow", "ink", x + 10, side * 25.8, 5, 16, 0.9, 9, 0.34, 0.21)
        for k in (-1, 1):
            box("Latch", a, x + 10 + k * 8, side * 26, 8, 3, 2, 5, 0.58, 0.38)
        for i in range(4):
            box("Flute", c, x - 32 + i * 3, side * 20.2, 5.8, 1.4, 1.7, 10, 0.42, 0.3)
        screw(x - 37, side * 13, 25.45)
        screw(x + 31, side * 13, 25.45)
    if left:
        armor(
            "Spine",
            a,
            x,
            0,
            25.2,
            [
                (-34, -5),
                (-27, -10),
                (-15, -10),
                (-9, -13),
                (13, -13),
                (28, -7),
                (32, 0),
                (28, 7),
                (13, 13),
                (-9, 13),
                (-15, 10),
                (-27, 10),
                (-34, 5),
            ],
            1.8,
            0.48,
        )
        box("Inset", c, x - 28, 0, 27, 16, 15, 1, 2, 0.4)
        slots(x - 28, 0, 27.8, 7, 14, 14, 0.44, pi / 2, p)
    else:
        armor(
            "Spine",
            a,
            x,
            0,
            25.2,
            [
                (-42, -8),
                (-36, -10),
                (19, -10),
                (31, -7),
                (38, -7),
                (38, 7),
                (31, 7),
                (19, 10),
                (-36, 10),
                (-42, 8),
            ],
            1.7,
            0.44,
        )
        box("Rail", a, x - 15, 0, 26.8, 45, 16, 0.65, 1.25, 0.22)
        for i in range(8):
            col = p if "gold" in row["colors"] else a
            box(
                "SpineVents",
                col,
                x - 35 + i * 1.8,
                0,
                27.43,
                1.2,
                14,
                0.36,
                0.44,
                0.11,
                -0.14,
                2,
            )
    for y in [-4.5, 4.5]:
        disk("Window", "ink", x + 14, y, 26.9, 2.25, 0.25, 18)
        disk("Indicator", "satin", x + 14, y, 27.1, 1.4, 0.3, 16)
    arrow("Direction", p, x + 23, 0, 27.1, 0.66)
    box("CordPort", a, x + 42, 0, 7, 5.5, 11, 11, 2, 0.84)
    # A bowed external cord and a ribbed tee.
    path(
        "Cord",
        "cord",
        [
            (x + 43 + 20 * t, -2 * sin(pi * t), 13 - 3 * sin(pi * t))
            for t in (i / 15 for i in range(16))
        ],
        1.18,
    )
    box("ReelStop", c, x + 47, 0, 9, 8, 7.5, 8, 2, 0.86)
    bar(x + 63, 0, 13, p, 0.87)
    drive(x + 13, 0, 0, c)
    for side in (-1, 1):
        box("Undercut", c, x - 26, side * 9, -1.2, 29, 6, 2, 1.4, 0.44)


def grip(row):
    c, p, a = row["colors"]
    basic = row["family"] == "rigid"
    soft = row["family"] == "rubber"
    poly = [
        (-74, -5),
        (-69, -11),
        (-54, -12),
        (-46, -15),
        (12, -16),
        (21, -20),
        (26, -23),
        (65, -23),
        (70, -18),
        (70, 18),
        (65, 23),
        (26, 23),
        (21, 20),
        (12, 16),
        (-46, 15),
        (-54, 12),
        (-69, 11),
        (-74, 5),
    ]
    armor("LowerGrip", c, 0, 0, 0, poly, 13.4, 2.3, 1.02)
    armor("Seam", "ink", 0, 0, 13.4, poly, 1.1, 0.26)
    armor("UpperGrip", c, 0, 0, 14.5, poly, 13, 2.3, 0.96)
    for sign in (-1, 1):
        pts = [
            (-67, 7),
            (-52, 10),
            (-48, 12),
            (13, 14),
            (24, 20),
            (41, 20),
            (38, 16),
            (21, 13),
            (12, 10),
            (-41, 8),
            (-53, 5),
            (-66, 4),
        ]
        plate("Inlay", p, [(x, y * sign) for x, y in pts], 27.2, 1.2)
        box("Edge", p, -14, sign * 15, 6, 61, 4, 13, 1.5, 0.75, 0.007 * sign)
        if soft:
            for i in range(16):
                box(
                    "RubberRidge",
                    p,
                    -42 + i * 3.8,
                    sign * 17.1,
                    6.4,
                    1.9,
                    2.1,
                    12,
                    0.75,
                    0.4,
                    0.14 * sign,
                    2,
                )
        if not basic:
            plate(
                "Flex",
                p,
                [
                    (u, v * sign)
                    for u, v in (
                        (-68, 6),
                        (-61, 10),
                        (-45, 15),
                        (-39, 15),
                        (-39, 12),
                        (-48, 10),
                    )
                ],
                16.5,
                9.5,
            )
            box("BladeGuard", p, 35, sign * 21.7, 9, 21, 4, 15, 1.4, 0.75)
        for u, v in [(-58, 7), (54, 17)]:
            screw(u, sign * v, 27.55, 1.38)
        box("Shoe", c, 54, sign * 13, -3.3, 30, 7, 5, 1, 0.9)
        box("ShoeLip", a, 54, sign * 12, -4, 29, 4, 2, 1, 0.45)
    if basic:
        box("Recess", p, -11, 0, 27.5, 107, 10, 1, 3, 0.4)
        box("Rail", c, -9, 0, 28.4, 90, 6, 0.9, 2, 0.4)
        slots(-53, 0, 29.2, 6, 13, 6, 0.7, pi / 2, p)
    else:
        plate(
            "Channel",
            a,
            [
                (-67, -5),
                (-17, -6),
                (31, -6),
                (39, -10),
                (66, -10),
                (66, 10),
                (39, 10),
                (31, 6),
                (-17, 6),
                (-67, 5),
            ],
            27.5,
            1.25,
        )
        box("HandleLatch", p, -40, 0, 28.65, 55, 9, 1.8, 2.5, 0.7)
        slots(-24, 0, 30.3, 7, 16, 7.6, 0.82, pi / 2, c)
        box("Thumb", a, -6, 0, 28.5, 13, 10, 3, 3, 0.78)
        slots(-6, 0, 31.3, 4, 9, 8, 0.4, pi / 2, "soft")
        arrow("Point", c, 49, 0, 28.75, 0.9)
    box("End", c, -69, 0, 5.5, 13, 15, 17, 4, 1.4)
    disk("EndRing", a, -67, 0, 22, 3.8, 5.9, 24, 0.5)
    disk("EndHole", "ink", -67, 0, 27.8, 2.25, 0.34, 20)
    dock(51, 0, -4, c)


def extended(row):
    c, p, a = row["colors"]
    clip = row["family"] == "clip"
    x = 13
    shape = [
        (-91, -12),
        (-83, -17),
        (-35, -17),
        (-29, -14),
        (-11, -14),
        (-4, -20),
        (18, -21),
        (22, -23),
        (62, -23),
        (68, -18),
        (68, 18),
        (62, 23),
        (22, 23),
        (18, 21),
        (-4, 20),
        (-11, 14),
        (-29, 14),
        (-35, 17),
        (-83, 17),
        (-91, 12),
    ]
    armor("Handle", c, x, 0, 0, shape, 14, 1.7)
    armor("Seam", a, x, 0, 13.8, shape, 1.6, 0.6)
    armor("Top", c, x, 0, 15.2, shape, 14, 1.65, 0.97)
    plate(
        "Plate",
        a if not clip else p,
        [
            (x + u, v)
            for u, v in (
                (-86, -5),
                (-65, -7),
                (-19, -6),
                (-10, -9),
                (26, -9),
                (32, -11),
                (61, -11),
                (61, 11),
                (32, 11),
                (26, 9),
                (-10, 9),
                (-19, 6),
                (-65, 7),
                (-86, 5),
            )
        ],
        29.2,
        0.85,
    )
    for s in [-1, 1]:
        box("SideLock", c, x + 31, 22 * s, 3, 28, 5, 18, 1, 0.5)
        box("Port", a, x + 31, 24.5 * s, 8, 16, 1, 6, 0.25, 0.21)
        box("Pad", a if not clip else c, x - 56, 16 * s, 4, 53, 5, 20, 2, 0.84)
        for j in range(12):
            box(
                "PadRibs",
                a if not clip else c,
                x - 79 + j * 4.3,
                18.6 * s,
                6,
                2.4,
                1.5,
                16,
                0.65,
                0.35,
                0.13 * s,
                2,
            )
        screw(x + 52, 16 * s, 29.2)
        screw(x - 73, 10 * s, 29.2)
    if clip:
        disk("Pin", c, x - 87, 0, -1, 6, 32, 24, 0.8)
        disk("PinWell", "carbon", x - 87, 0, 31, 3, 0.35, 20)
        box("Gate", c, x - 89, 0, 9, 10, 31, 13, 3, 0.86)
        box("Latch", "slate", x - 63, 0, 30, 41, 10, 1.9, 2, 0.65)
    else:
        slots(x - 52, 0, 30, 18, 59, 11, 0.82, pi / 2, c)
        box("Lever", a, x - 12, 0, 30, 12, 11, 4, 2, 0.7)
    disk("Window", "ink", x + 34, 0, 30, 6.2, 0.5, 32)
    screw(x + 34, 0, 30.6)
    arrow("Pointer", "white", x + 44, 0, 30.2, 0.75)
    pull(x + 31, 0, 13.7, p, row["family"])
    drive(x + 33, 0, 0, c)


def battle_pass(row):
    c, p, a = row["colors"]
    outline = [
        (-57, -12),
        (-51, -18),
        (40, -18),
        (53, -15),
        (57, -8),
        (57, 9),
        (51, 16),
        (42, 18),
        (-51, 18),
        (-57, 12),
    ]
    armor("PassShell", c, 0, 0, 0, outline, 7.6, 1.3)
    armor("Gasket", "ink", 0, 0, 7.4, outline, 1.25, 0.36)
    armor("UpperFrame", c, 0, 0, 8.6, outline, 4.45, 0.87, 0.995)
    box("Recess", "smoke", -1, 0, 12.7, 104, 30, 1, 3, 0.42)
    box("Backing", p + ":matte", -3, 0, 13.6, 97, 26, 1, 2, 0.42)
    # Leave the device label blank, with an abstract registration line.
    plate("Edge", "satin", [(-47, -10), (7, -10), (11, -8), (-46, -8)], 14.6, 0.22)
    for i in range(3):
        plate(
            "Mark",
            a,
            [(1 + i * 4, 11), (3 + i * 4, 11), (15 + i * 4, -11), (13 + i * 4, -11)],
            14.6,
            0.23,
        )
    plate(
        "SensorPanel",
        c,
        [(9, -12), (40, -12), (47, -7), (47, 10), (20, 10)],
        14.6,
        0.34,
    )
    box("Window", "ink", 26, 0, 14.94, 20, 17, 0.9, 2.65, 0.36)
    box("OpticalFace", "smoke:resin", 26, 0, 15.78, 17, 14, 0.76, 2.85, 0.3)
    for i in range(4):
        x = 39 + i * 2
        box("LED", a if i == 0 else "mist", x, 3, 15, 1.02, 3.5, 0.52, 0.34, 0.18)
    box("Screen", "glass:clear", 0, 0, 16.6, 105, 30.2, 0.72, 3.2, 0.29)
    frame("ScreenLip", c, 0, 0, 13, 109, 34.1, 4.52, 4.9, 2.4)
    frame("ClearEdge", "ice:tinted", 0, 0, 17.43, 107, 32, 0.45, 4.4, 0.95)
    for s in (-1, 1):
        box("Bumper", c, -53, s * 8, 10.8, 8, 12, 7, 2.4, 0.85)
        box("SideLock", c, -14, 18 * s, 2.2, 19, 3, 4.9, 1, 0.62)
        box("SideKey", c, 25, 18 * s, 2, 25, 4, 6, 1.35, 0.66)
        box("SensorFoot", "white", 27, 19 * s, -4, 12, 12, 5, 1.2, 0.45)
        box("Slide", "white", 27, 25 * s, -5, 15, 4, 9, 1, 0.4)
        for i in (-1, 1):
            box("Clip", "mist", 27 + 5.5 * i, 28 * s, -6, 3.8, 5, 5, 1, 0.35)
        for u in [-46, 44]:
            disk("ScrewWell", "slate", u, 11 * s, -0.8, 2.4, 1, 20, 0.22)
            disk("Screw", "satin", u, 11 * s, -0.95, 1.7, 0.44, 16, 0.18)
    box("BatteryDoor", "carbon", -13, 0, -0.95, 62, 25, 1, 2, 0.44)
    frame("BatterySeam", "ink", -13, 0, -1.2, 61, 24, 0.41, 2, 0.68)
    slots(11, 0, -1.68, 5, 7, 12, 0.68, pi / 2, "slate")
    box("BackCatch", "ink", 31, 0, -4, 22, 21, 4.4, 3, 0.67)
    disk("OpticalSocket", "ice:resin", 31, 0, -4.7, 6.2, 1.1, 27, 0.4)
    box("Power", "slate", -34, -18, 4, 13, 3.7, 4.7, 1.44, 0.63)
    slots(-34, -18.3, 8.6, 6, 10, 3.6, 0.7, pi / 2, "carbon")


def rotate_new(before, theta, y0, z0):
    from solid import BATCH

    for key, (vs, _) in BATCH.items():
        k = before.get(key, 0)
        vs[k:] = [
            (
                x,
                y0 + (y - y0) * cos(theta) - (z - z0) * sin(theta),
                z0 + (y - y0) * sin(theta) + (z - z0) * cos(theta),
            )
            for x, y, z in vs[k:]
        ]


def snapshot():
    from solid import BATCH

    return {k: len(v[0]) for k, v in BATCH.items()}


def pad(x, y, z, rx, ry, r, c, depth):
    # Square foam tile with a round opening and a recessed bottom.
    n = 48
    outer = []
    for i in range(n):
        a = tau * i / n
        u, v = cos(a), sin(a)
        k = 1 / max(abs(u), abs(v))
        outer.append((x + u * k * rx, y + v * k * ry))
    shell(
        "Insert",
        c,
        [
            layer(outer, z),
            layer(outer, z + depth),
            layer(circular(x, y, r + 1, r + 1, n), z + depth),
            layer(circular(x, y, r, r, n), z + depth - 1),
            layer(circular(x, y, r, r, n), z),
        ],
        loop=True,
    )
    disk("PocketFloor", "soft", x, y, z - 0.35, r + 0.21, 1.2, 48, 0.35)
    ring("PocketLiner", "carbon", x, y, z + 0.7, r - 0.1, r - 2.2, 0.75, 40)


def case(row):
    c, p, a = row["colors"]
    family = row["family"]
    if family != "zip":
        box("Tray", c, 0, 0, 0, 185, 68, 5, 2, 0.85)
        frame("Wall", c, 0, 0, 3, 185, 68, 41, 2.3, 2.2)
        for x in (-30, 30):
            box("Divider", a, x, 0, 5, 1.55, 63, 36, 0.65, 0.34)
        for x in (-60, 0, 60):
            ring("Seat", a, x, 0, 5, 23.5, 20.5, 1.6, 44)
        if family == "sleeve":
            # Storage sleeve with a half-open inner drawer.
            box("Sleeve", c, 0, 22, 45, 189, 68, 2, 1, 0.42)
            box("Back", c, 0, 55, 1, 189, 2, 45, 0.8, 0.48)
            for sign in (-1, 1):
                box("EndPanel", c, sign * 93.5, 22, 1, 2, 66, 45, 0.8, 0.48)
            for i in range(3):
                box("Index", p, 60 * (i - 1), 3, 47, 23, 2, 0.31, 0.7, 0.08)
            for i in (-1, 1):
                box("Catch", a, i * 83, -34, 19, 6, 3, 9, 0.92, 0.46)
        else:
            # Three independent presentation flaps, slightly offset angles.
            for i, x in enumerate((-61.3, 0, 61.3)):
                start = snapshot()
                box("Lid", c, x, 0, 44, 60.7, 67, 2.8, 2.25, 0.44)
                box("Tab", c, x, -36, 41, 27, 9, 4, 2, 0.55)
                box("TabLine", a, x, -38.5, 45, 19, 1.8, 0.38, 0.8, 0.16)
                plate(
                    "ColourPanel",
                    p,
                    [
                        (x - 29, -29),
                        (x + 11, -29),
                        (x + 29, 15),
                        (x + 29, 30),
                        (x - 29, 30),
                    ],
                    46.82,
                    0.29,
                )
                plate(
                    "Stripe",
                    a,
                    [(x + 11, -29), (x + 16, -29), (x + 30, 7), (x + 30, 15)],
                    46.83,
                    0.3,
                )
                for k in range(i + 1):
                    box(
                        "Count",
                        a,
                        x - 10 + k * 5,
                        -5,
                        47.12,
                        2.8,
                        12,
                        0.3,
                        0.55,
                        0.09,
                        -0.28,
                    )
                    box(
                        "InnerCount",
                        p,
                        x - 8 + k * 5,
                        -10,
                        43.6,
                        2.8,
                        12,
                        0.42,
                        0.55,
                        0.09,
                        -0.28,
                    )
                rotate_new(start, -(0.26, 0.68, 1.13)[i], 33, 44)
                box("Hinge", a, x, 33, 41, 54, 2.7, 4, 1, 0.56)
        return
    # Eight foam nests, eight bit recesses, a long accessory channel,
    # fabric zipper bands and open mesh lid.
    w, d = 304, 224
    skin = c + ":fabric"
    box("Shell", skin, 0, 0, 0, w, d, 15, 23, 5.5)
    frame("Textile", skin, 0, 0, 11, w, d, 39, 23, 9)
    frame("Zipper", a, 0, 0, 47, w + 1, d + 1, 5, 24, 6)
    frame("Piping", p, 0, 0, 49, w + 2, d + 2, 2, 25, 2)
    box("Floor", "soft", 0, 0, 12, w - 17, d - 17, 3.7, 17, 1)
    for y in (-64, 0):
        for x in (-107, -43, 21, 85):
            pad(x, y, 15, 32, 32, 27.45, "carbon:matte", 28)
    for i in range(8):
        pad(128, -88 + i * 16, 15, 11, 8, 6.78, "soft", 28)
    frame("GearTray", "carbon:matte", 0, 64, 15, 276, 62, 29, 9, 5)
    box("GearWell", "ink", 0, 64, 15.5, 266, 52, 1.7, 6, 0.68)
    box("Slot", "soft", 51, 64, 17, 4.8, 54, 26, 1, 0.55)
    frame("Handle", skin, 0, -129, 15, 124, 47, 9, 18, 8)
    box("Strap", skin, 0, -148.5, 14, 76, 11, 12, 5, 2.7)
    for s in (-1, 1):
        box("Root", a, s * 57, -113, 12, 20, 7.5, 17, 1, 0.7)
        for k in range(37):
            box(
                "ZipTeeth",
                p,
                s * (w / 2 + 0.8),
                5 * k - 90,
                47,
                2.2,
                2.6,
                3,
                0.42,
                0.25,
            )
        box("Slider", a, 23 * s, -114, 44, 14, 5, 8, 2, 0.65)
        frame("ZipperPull", a, 33 * s, -124, 45, 24, 9, 2.65, 3, 1.95, -s * 0.56)
    before = snapshot()
    box("Lid", skin, 0, d + 2, 33, w, d, 16, 24, 6)
    frame("LidEdge", a, 0, d + 2, 46, w, d, 8, 23, 8)
    box("Lining", "soft:fabric", 0, d + 2, 49, w - 19, d - 22, 3, 16, 1)
    for i in range(-19, 20):
        x = i * 6.55
        box("Net", "ink", x, d - 30, 52, 1.7, 116, 2, 0.64, 0.3)
    for i in range(20):
        box("Weft", "ink", 0, d - 84 + i * 5.7, 53, 255, 1.6, 1.27, 0.54, 0.25)
    box("Elastic", "ink", 0, d + 28, 51.5, 272, 10, 6, 3, 0.94)
    for i in range(-18, 19):
        box("Stitch", a, i * 7, d + 29, 57.5, 4, 1, 0.63, 0.36, 0.2)
    rotate_new(before, 1.12, d / 2 + 1, 48)
    box("Hinge", skin, 0, d / 2 + 1, 43, w - 65, 15, 14, 6, 1.66)


def sheet(row):
    # Generic white die-cut blanks. No licensed illustrations or printed marks.
    c, p, a = row["colors"]
    fam = row["family"]
    box("Backing", p, 0, 0, 0, 112, 152, 0.67, 3, 0.16)
    frame("CutBorder", a, 0, 0, 0.67, 106, 146, 0.16, 2, 0.29)
    if fam == "emblems":
        for i in range(8):
            x = (i % 3 - 1) * 34 + (17 if i > 5 else 0)
            y = 46 - (i // 3) * 46
            disk("Contour", a, x, y, 0.65, 14.8, 0.36, 12, 0.14)
            disk("Blank", c, x, y, 1, 14.4, 0.4, 12, 0.16)
    elif fam == "marks":
        for i in range(36):
            x = (i % 6 - 2.5) * 16
            y = 18 - (i // 6) * 15
            disk("Circle", a, x, y, 0.65, 6.4, 0.36, 18, 0.12)
            disk("Blank", c, x, y, 0.99, 6, 0.36, 18, 0.12)
        for y in (41, 57):
            box("Label", c, 0, y, 0.66, 92, 13, 0.65, 2, 0.22)
    else:
        labels = fam == "labels"
        for i in range(2 if labels else 3):
            x = (i - (0.5 if labels else 1)) * (49 if labels else 33)
            w = 45 if labels else 30
            box("Cut", a, x, -31, 0.67, w, 63, 0.4, 1, 0.14)
            box("Blank", c, x, -31, 1, w - 1, 62, 0.4, 0.8, 0.12)
        box("Cut", a, 0, 36, 0.67, 45 if labels else 83, 56, 0.4, 1, 0.14)
        box("Blank", c, 0, 36, 1, 44 if labels else 82, 55, 0.4, 0.8, 0.12)

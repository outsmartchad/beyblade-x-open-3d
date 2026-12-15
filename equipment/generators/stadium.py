"""Procedural arenas. The dish and boundary samples are shared with the solver."""

from math import pi, tau, hypot, cos, sin, atan2
from solid import shell, frame, box, path, disk, ring, add, move, screw, plate
from court import N, surface, perimeter


def groups(gates):
    start = next((i for i, v in enumerate(gates) if gates[i - 1] != v), 0)
    i = start
    while i < start + N:
        v = gates[i % N]
        j = i + 1
        while j < start + N and gates[j % N] == v:
            j += 1
        yield v, list(range(i, j + 1))
        i = j


def stadium(c, row):
    layout = c["layout"]
    body, rack, trim = row["colors"]
    w, d = c["footprint"]
    cy = -c["rearOffset"]
    base = -32 if layout == "double" else -19
    floor = c["profile"][-1][1]
    cover = floor + c["guardHeight"]
    bucket = layout == "bucket"
    folding = layout == "folding"
    glass = "smoke:clear" if body in ("black", "carbon", "slate") else "glass:clear"
    dark = "black" if body in ("black", "carbon", "slate") else "satin"

    def polar(i, dr, z):
        x, v = c["track"][i % N]
        s = 1 + dr / hypot(x, v)
        return (s * x, -s * v, z)

    def outer(i, inset, z):
        return (*perimeter(c, i, inset), z)

    def guard(i, inset, z):
        x, v = c["guard"][i % N]
        s = 1 + inset / hypot(x, v)
        return (s * x, -s * v, z)

    def loop(g, p, fn):
        shell(g, p, [fn(i) for i in range(N)], loop=True)

    def rail(g, paint, samples, h, scale=1):
        def r(i, off, z):
            x, y, _ = polar(i, off / scale, z)
            return (x * scale, y * scale, z)

        # A web with a raised wear strip, and individual truncated teeth.
        shell(
            g,
            paint,
            [
                [
                    r(i, 0, h - 0.65),
                    r(i, 5.5, h - 0.65),
                    r(i, 5.5, h + 4.7),
                    r(i, 4.4, h + 6.5),
                    r(i, 0.3, h + 6.5),
                    r(i, 0, h + 5.8),
                ]
                for i in samples
            ],
        )
        for i, j in zip(samples, samples[1:]):
            a, b = r(i, 0, h), r(j, 0, h)
            px, py = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = hypot(dx, dy)
            yaw = atan2(dy, dx)
            shape = [
                (-0.36 * L, -0.24),
                (0.36 * L, -0.24),
                (0.22 * L, 1.65),
                (-0.22 * L, 1.65),
            ]
            plate(
                g + "Teeth",
                paint,
                [move(px, py, x, y, yaw) for x, y in shape],
                h + 0.15,
                5.5,
            )

    # Functional surface. Preserve this indexed triangulation, including the
    # diagonal of each quad. Discrete contacts use those very same triangles.
    verts, faces = surface(c)
    add("ContactBowl", body + ":matte", verts, faces)

    # The moulded underside closes below the dish without covering the exits.
    shell(
        "LowerShell",
        body,
        [
            [polar(i, 0, floor - 0.24) for i in range(N)],
            [polar(i, 0.3, base + 9) for i in range(N)],
            [polar(i, -3, base + 4) for i in range(N)],
        ],
        capped=False,
    )
    shell(
        "Sole",
        body,
        [
            [polar(i, -3, base + 4) for i in range(N)],
            [polar(i, -5, base + 2) for i in range(N)],
        ],
    )
    for rad in (0.28, 0.61, 0.91):
        path(
            "MouldRings",
            body,
            [(x * rad, -z * rad, base + 1.6) for x, z in c["track"]],
            0.84,
            5,
            True,
        )
    # Distinct planar benches at each pocket. The low continuous strip at
    # each exit can be cleared by an airborne or energetic top.
    for kind, indices in groups(c["gates"]):
        if kind == "wall":
            shell(
                "Apron",
                body,
                [
                    [
                        polar(i, 0, floor),
                        outer(i, 10, floor + 1),
                        outer(i, 10, floor - 2),
                        polar(i, 0, floor - 3),
                    ]
                    for i in indices
                ],
            )
            shell(
                "InnerFence",
                body,
                [
                    [
                        guard(i, 0, floor),
                        guard(i, 0, floor + 12),
                        guard(i, 3, floor + 17),
                        guard(i, 5.8, floor + 17),
                        guard(i, 5.8, floor),
                    ]
                    for i in indices
                ],
            )
            shell(
                "UpperGuard",
                body if bucket else glass,
                [
                    [
                        guard(i, 0, floor + 14),
                        guard(i, 0, cover - 8),
                        guard(i, 3, cover - 7),
                        guard(i, 3, floor + 14),
                    ]
                    for i in indices
                ],
            )
        else:
            key = "Over" if kind == "over" else "Xtreme"
            z0 = base + 6 if kind == "over" else base + 2
            shell(
                key + "Pocket",
                body,
                [
                    [
                        polar(i, 0, floor - 1),
                        polar(i, 5, z0),
                        outer(i, 9, z0),
                        outer(i, 9, z0 - 3),
                        polar(i, 2, z0 - 3),
                        polar(i, -0.6, floor - 3),
                    ]
                    for i in indices
                ],
            )
            shell(
                key + "Sill",
                rack,
                [
                    [
                        polar(i, 0, floor - 0.9),
                        polar(i, 5, floor - 0.9),
                        polar(i, 5, floor + 1.2),
                        polar(i, 2, floor + 1.7),
                        polar(i, 0, floor + 0.7),
                    ]
                    for i in indices
                ],
            )
            # Groove on the dropped floor. One bar for over, two for Xtreme.
            for off in [17] if kind == "over" else [14, 20]:
                path(
                    key + "Index",
                    trim,
                    [outer(i, off, z0 + 0.25) for i in indices[2:-2]],
                    1,
                    6,
                )
            for i in (indices[0], indices[-1]):
                j = i + (0.62 if i == indices[0] else -0.62)
                side = [
                    polar(i, 1, z0),
                    outer(i, 9, z0),
                    outer(i, 9, floor + 12),
                    polar(i, 1, floor + 6),
                ]
                shell(
                    "PocketDivider",
                    body,
                    [
                        side,
                        [
                            polar(round(j), 1, z0),
                            outer(round(j), 9, z0),
                            outer(round(j), 9, floor + 12),
                            polar(round(j), 1, floor + 6),
                        ],
                    ],
                )
            shell(
                key + "Arch",
                glass,
                [
                    [
                        guard(i, 1, cover - 12),
                        guard(i, 1, cover - 5),
                        guard(i, 4, cover - 4),
                        guard(i, 4, cover - 11),
                    ]
                    for i in indices
                ],
            )
        if not bucket and kind == "wall":
            rail("XLine", rack, indices, floor)
    if layout == "double":
        h = c["profile"][10][1]
        rail("CentreLine", "red", list(range(N + 1)), h, 0.47)
        path(
            "LiftSeam",
            "ink",
            [(x * 0.51, -z * 0.51, h + 0.65) for x, z in c["track"]],
            1,
            6,
            True,
        )
        box("LiftMotor", dark, 0, cy, base - 8, 153, 121, 11, 18, 2)
        box("BatteryLid", "carbon", 0, cy, base - 9, 102, 87, 3, 9, 1)
        for a in (-1, 1):
            screw(a * 66, cy, base + 3)
    if layout == "drop":
        for rad in (0.81, 0.87):
            path(
                "UpperDeck",
                rack,
                [(x * rad, -z * rad, floor + 42) for x, z in c["track"]],
                2,
                8,
                True,
            )
        loop(
            "DropDeck",
            glass,
            lambda i: [
                (c["track"][i][0] * u, -c["track"][i][1] * u, z)
                for u, z in (
                    (0.81, floor + 42),
                    (1.1, cover - 3),
                    (1.1, cover - 6),
                    (0.81, floor + 39),
                )
            ],
        )
    if layout == "sneak":
        for sign in (-1, 1):
            start = 0 if sign == 1 else N // 2
            shell(
                "Tunnel",
                dark,
                [
                    [
                        polar(i, 16, floor + 6),
                        polar(i, 22, cover - 8),
                        polar(i, -34, cover - 16),
                        polar(i, -32, cover - 20),
                        polar(i, 14, cover - 12),
                    ]
                    for i in range(start - 12, start + 13)
                ],
            )
    # Foot, upturned lip and shell ribs.
    loop(
        "Flange",
        body,
        lambda i: [
            outer(i, 0, floor + 4),
            outer(i, 2, floor + 7),
            outer(i, 10, floor + 7),
            outer(i, 12, floor - 2),
            outer(i, 9, floor - 4),
            outer(i, 6, floor + 2),
            outer(i, 0, floor + 1),
        ],
    )
    for kind, indices in groups(c["gates"]):
        if kind != "xtreme":
            shell(
                "Skirt",
                body,
                [
                    [
                        outer(i, 5, floor + 2),
                        outer(i, 10, base + 7),
                        outer(i, 14, base + 7),
                        outer(i, 9, floor + 2),
                    ]
                    for i in indices
                ],
            )
        else:
            shell(
                "ExitRamp",
                body,
                [
                    [
                        outer(i, 10, base + 2),
                        outer(i, -4, base + 1),
                        outer(i, -3, base - 2),
                        outer(i, 12, base - 2),
                    ]
                    for i in indices
                ],
            )
    if not bucket:
        for k in range(0, N, 4):
            if c["gates"][k] != "wall":
                continue
            x, y, _ = outer(k, 6, floor - 5)
            a, b, _ = outer(k + 1, 6, floor - 5)
            box(
                "MouldLug",
                body,
                x,
                y,
                base + 10,
                1.5,
                4,
                floor - base - 17,
                0.5,
                0.3,
                atan2(b - y, a - x),
            )
    loop(
        "BaseSeam",
        dark,
        lambda i: [
            outer(i, 9, base + 8),
            outer(i, 11, base + 4),
            outer(i, 15, base + 4),
            outer(i, 15, base + 8),
        ],
    )
    if not bucket and not folding:
        # Taper from the polygonal foot to a raised circular shoot opening.
        a, b = c["cover"]["opening"]

        def inner(i, r, z):
            t = i * tau / N
            return ((a + r) * cos(t), (b + r) * sin(t) - c["cover"]["centerZ"], z)

        loop(
            "Canopy",
            glass,
            lambda i: [
                outer(i, 4, floor + 6),
                outer(i, 7, floor + 41),
                outer(i, 16, cover + 7),
                inner(i, 25, cover + 18),
                inner(i, 6, cover + 22),
                inner(i, 0, cover + 19),
                inner(i, 0, cover + 16),
                inner(i, 6, cover + 19),
                inner(i, 25, cover + 15),
                outer(i, 18, cover + 4),
                outer(i, 10, floor + 40),
                outer(i, 7, floor + 6),
            ],
        )
        path(
            "ShootRim",
            "ice:resin",
            [inner(i, 2, cover + 19) for i in range(N)],
            2,
            8,
            True,
        )
        path(
            "LidEdge",
            "ice:tinted",
            [outer(i, 16, cover + 7) for i in range(N)],
            1.4,
            6,
            True,
        )
        for i in (16, 44, 76, 104, 136, 164, 196, 224):
            path(
                "Flutes",
                glass,
                [
                    outer(i, 6, floor + 12),
                    outer(i, 9, floor + 41),
                    outer(i, 17, cover + 7),
                    inner(i, 32, cover + 16),
                ],
                2.25,
                7,
            )
    elif folding:
        # Folding carry version, box walls, hinged corner straps and handle.
        for k in range(4):
            yaw = k * pi / 2
            x, y = move(0, cy, 0, d / 2 - 6, yaw)
            box(
                "Panel",
                "red" if k % 2 else "black",
                x,
                y,
                floor - 21,
                w - 43,
                10,
                104,
                3,
                1.6,
                yaw,
            )
            for i in (-1, 1):
                u, v = move(x, y, i * (w / 2 - 33), 0, yaw)
                disk("Hinge", dark, u, v, base + 6, 9, 130, 14, 1)
            for i in range(-4, 5):
                u, v = move(x, y, 0, 5.2, yaw)
                box(
                    "Corrugation",
                    dark,
                    u,
                    v,
                    floor + 28 + 7 * i,
                    w - 71,
                    1.8,
                    2,
                    0.7,
                    0.4,
                    yaw,
                )
        frame("CarryLoop", "black", 0, cy + d / 2 + 10, cover + 7, 102, 40, 7, 15, 8)
    else:
        loop(
            "BucketLip",
            body,
            lambda i: [
                outer(i, 5, floor),
                outer(i, 0, cover + 1),
                outer(i, 0, cover + 5),
                outer(i, 12, cover + 5),
                outer(i, 12, floor),
            ],
        )
    for a in (-1, 1):
        for b in (-1, 1):
            x, y = a * (w / 2 - 43), cy + b * (d / 2 - 45)
            box(
                "Foot",
                body,
                x,
                y,
                base - (11 if bucket else 0),
                43,
                44,
                35 if bucket else 24,
                11,
                3,
            )
            box("Pad", dark, x, y, base - (12 if bucket else 1), 36, 36, 3, 9, 1)
            if not (bucket or folding):
                u, v = (
                    (a * (w / 2 - 10), cy + b * (d / 2 - 94))
                    if layout in ("infinity", "wide")
                    else (
                        a * (w / 2 - 96 if b < 0 else w / 2 - 57),
                        cy + b * (d / 2 - 11),
                    )
                )
                yaw = pi / 2 if layout in ("infinity", "wide") else 0
                box("ClipBase", dark, u, v, floor - 8, 21, 22, 14, 3, 1.1, yaw)
                box("Clip", trim, u, v, floor + 6, 16, 21, 6, 2, 1, yaw)
                for k in range(-2, 3):
                    px, py = move(u, v, 0, k * 2.6, yaw)
                    box(
                        "ClipRidge", trim, px, py, floor + 12, 12, 1.2, 1, 0.4, 0.2, yaw
                    )
    if bucket:
        for q in (0.38, 0.67):
            z = floor * (0.70 * q * q + 0.30 * q**4)
            ring("MouldStep", body, 0, 0, z, q * 127 + 1.3, q * 127 - 1.3, 1.5, 96)
    if layout == "wide":
        for sign in (-1, 1):
            x = sign * 173
            plate(
                "Position",
                "red",
                [(x - 6, -85), (x + 6, -85), (x, -73)],
                floor + 2,
                0.5,
            )
    if layout == "infinity":
        for i in (0, N // 2):
            path(
                "CamCrown",
                rack,
                [polar(j, 8, floor + 2) for j in range(i - 8, i + 9)],
                1.7,
                6,
            )

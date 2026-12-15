"""Generate neutral tri-lobed CX lock chips in Blender. All dimensions use millimeters before packaging."""

import argparse
import json
from math import pi, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from parts import Mould, offset_colour
from studio import empty_scene, inspect_meshes, mat, package


def angles(n, phase=0):
    return [phase + tau * i / n for i in range(n)]


def palette(j, geo, prefix):
    alloy, plastic, key = geo["alloy"], geo["polymer"], geo["accent"]
    metalchip = j["category"] == "lockChip" and j["family"] in ["Emperor", "Valkyrie"]
    return [
        mat(prefix + " Die casting", alloy, 0.29, 0.72, 0.17),
        mat(prefix + " Body", plastic, 0.295, 0.49 if metalchip else 0.075, 0.39),
        mat(prefix + " Insert", key, 0.24, 0.21, 0.37),
        mat(prefix + " Tooling", offset_colour(alloy, 0.62), 0.365, 0.68, 0.13),
        mat(prefix + " Return", offset_colour(plastic, 0.62, 0.025), 0.3, 0.15, 0.22),
        mat(prefix + " Parting line", "17202e", 0.41, 0.45, 0.12),
        mat(prefix + " Milled land", "d5dfe4", 0.26, 0.75, 0.19),
        mat(prefix + " Lip", offset_colour(plastic, 1.17, 0.08), 0.22, 0.14, 0.36),
    ]


def disc(b, m, z, kind, brass=False):
    # Original index-wheel insert. No logos, insignia or lettering.
    ma, body, accent, shade, dark, ink, chrome, lip = m
    k = (
        7
        if kind in ["Emperor", "Valkyrie"]
        else 5
        if kind
        in [
            "Phoenix",
            "Hells",
            "Knight",
            "Whale",
            "Leon",
            "Bucks",
            "Cerberus",
            "Brachio",
            "Stun Medusa",
            "Cutter Shinobi",
            "Hack Viking",
        ]
        else 8
        if kind
        in [
            "Sol",
            "Wizard",
            "Wolf",
            "AFC",
            "NFC",
            "Perseus",
            "Tiga",
            "Kraken",
            "Ragna",
            "Enlil",
            "Gust Bat",
            "Rampart Aegis",
        ]
        else 6
    )
    b.turn(
        "Bezel seat",
        [
            (0, z - 0.92),
            (7.67, z - 0.92),
            (7.88, z - 0.45),
            (7.88, z - 0.12),
            (7.52, z + 0.11),
            (7.08, z + 0.11),
            (6.92, z - 0.06),
            (0, z - 0.06),
        ],
        ink,
        84,
        0,
    )
    b.turn(
        "Satin bezel",
        [
            (7.45, z - 0.22),
            (7.76, z - 0.22),
            (7.76, z + 0.038),
            (7.62, z + 0.19),
            (7.51, z + 0.19),
            (7.45, z + 0.116),
        ],
        chrome,
        96,
        0,
    )
    b.turn(
        "Inner dial",
        [
            (0, z - 0.08),
            (5.14, z - 0.08),
            (5.14, z + 0.06),
            (4.88, z + 0.25),
            (3.91, z + 0.27),
            (3.72, z + 0.13),
            (0, z + 0.13),
        ],
        dark,
        72,
        0,
    )
    b.ring("Fine keyline", 3.4, 3.59, z + 0.115, z + 0.2, accent, 0.027, n=64)
    for i, a in enumerate(angles(k, 0.15)):
        vane = [
            (4.14, -1.08),
            (4.54, -1.66),
            (6.86, -1.24),
            (6.61, 0.34),
            (6.22, 1.55),
            (5.41, 2.07),
            (5.75, 0.91),
            (5.76, 0.12),
        ]
        b.polygon(
            "Indexed iris",
            [(x, y * 6 / k) for x, y in vane],
            a,
            z - 0.075,
            z + 0.175,
            accent if i % 3 else lip,
            0.062,
        )
        b.radial(
            "Iris spline",
            a - 0.17,
            4.84,
            6.35,
            0.052,
            0.105,
            z + 0.136,
            z + 0.226,
            chrome,
            0.018,
            0.11,
        )
        b.ring(
            "Scale",
            6.96,
            7.28,
            z + 0.08,
            z + 0.168,
            accent if i % 2 == 0 else chrome,
            0.024,
            a + 0.05,
            tau / k - 0.16,
            9,
        )
        b.radial(
            "Graduation",
            a - 0.035,
            6.96,
            7.27,
            0.064,
            0.041,
            z + 0.05,
            z + 0.22,
            lip,
            0.025,
        )
    b.turn(
        "Crystal seat",
        [
            (0, z),
            (3.09, z),
            (3.09, z + 0.175),
            (2.62, z + 0.41),
            (2.54, z + 0.41),
            (2.54, z + 0.23),
            (0, z + 0.23),
        ],
        ma if brass else chrome,
        12,
        0,
    )
    b.turn(
        "Cut central lens",
        [
            (0, z + 0.20),
            (2.56, z + 0.20),
            (2.49, z + 0.32),
            (1.56, z + 0.63),
            (0, z + 0.66),
        ],
        accent,
        12,
        0,
    )


def chip(b, m, j):
    steel, body, accent, shade, dark, ink, chrome, lip = m
    f = j["family"]
    metal = f in ("Emperor", "Valkyrie")
    # Recessed socket, three separated double-stepped catches and the keyed skirt.
    b.turn(
        "Socket",
        [
            (5.82, 3.52),
            (7.35, 3.52),
            (7.7, 3.9),
            (7.7, 6.84),
            (7.98, 6.99),
            (7.98, 9.95),
            (8.78, 10.27),
            (8.78, 11.36),
            (5.62, 11.36),
            (5.62, 4.16),
        ],
        dark,
        90,
        0,
    )
    b.ring("Skirt bead", 7.47, 7.92, 5.04, 5.47, body, 0.078, n=84)
    b.ring("Bore land", 5.73, 6.27, 3.43, 3.77, lip, 0.06, n=84)
    for a in angles(3, 0.22):
        b.ring("Lock shoe", 7.4, 8.56, 3.22, 4.83, body, 0.095, a - 0.36, 0.72, 13)
        b.ring("Guide tooth", 7.63, 8.64, 5.81, 9.96, body, 0.074, a - 0.19, 0.38, 10)
        b.ring("Stop", 5.4, 6.9, 4.93, 6.64, ink, 0.06, a + 0.58, 0.42, 9)
        b.radial("Mould return", a, 6.87, 8.3, 0.68, 0.59, 3.13, 3.56, lip, 0.055)
        b.ring(
            "Internal chamfer", 5.25, 5.95, 7.11, 9.85, body, 0.055, a - 0.25, 0.5, 10
        )

    # A narrow break cut in each of the three tips. Sharp shoulder instead of a sinusoidal petal.
    def cap(a):
        t = (a - 0.225 + pi / 3) % (tau / 3) - pi / 3
        q = abs(t)
        l = max(0, min(1, (0.415 - q) / 0.343))
        p = 9.64 + l * (2.77 if not metal else 2.63) - 0.205 * max(0, 1 - q / 0.024)
        return [
            (7.54, 10.79),
            (8.01, 10.12),
            (8.76, 10.05),
            (p - 0.5, 10.24),
            (p, 10.73 + 0.22 * l),
            (p, 11.88 + 0.23 * l),
            (p - 0.39, 12.43 + 0.28 * l),
            (8.69, 12.74),
            (8.19, 12.74),
            (7.69, 12.38),
        ]

    b.sweep("Tri-lobed cap", cap, body, 264, 32, [(dark, [2, 3]), (lip, [5, 7])])
    b.turn(
        "Bezel",
        [
            (7.55, 11.19),
            (8.14, 11.19),
            (8.14, 12.56),
            (7.93, 12.74),
            (7.67, 12.74),
            (7.55, 12.62),
        ],
        chrome if metal else lip,
        90,
        0,
    )
    for a in angles(3, 0.225):
        b.radial("Witness", a, 10.58, 12.0, 0.16, 0.12, 12.47, 12.725, dark, 0.041)
        b.radial(
            "Fine witness", a, 11.55, 11.88, 0.09, 0.07, 12.69, 12.76, chrome, 0.02
        )
        if metal:
            b.ring(
                "Metal panel", 8.34, 9.67, 12.42, 12.8, steel, 0.068, a + 0.21, 1.5, 20
            )
            b.radial("Metal tab", a, 8.1, 10.1, 0.93, 0.47, 12.37, 12.82, accent, 0.065)
    if f == "Emperor":
        b.ring("Weight ring", 6.9, 8.02, 6.28, 8.6, steel, 0.09, n=80)
    disc(b, m, 12.62, f, metal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, required=True, help="Output outside models/"
    )
    parser.add_argument(
        "--code",
        action="append",
        help="One release code per flag. Default is every chip.",
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    dest = args.out.resolve()
    if dest.is_relative_to(HERE.parents[1] / "models"):
        parser.error("Use a separate output folder.")
    catalog = json.loads((HERE / "chips.json").read_bytes())
    codes = (
        list(dict.fromkeys(code.upper() for code in args.code))
        if args.code
        else list(catalog)
    )
    for code in codes:
        if code not in catalog:
            parser.error("Unknown chip " + code)
    for code in codes:
        job = catalog[code]
        slug = job["slug"]
        out = dest / slug
        out.mkdir(exist_ok=False, parents=True)
        empty_scene()
        chip(Mould(), palette(job, job, "lockChip"), job)
        summary = inspect_meshes()
        summary["sha256"] = package(out)
        for ext in ("glb", "usdz"):
            (out / ("model." + ext)).rename(out / (slug + "." + ext))
        (out / "specs.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(slug, summary["triangles"], "triangles", flush=True)


if __name__ == "__main__":
    main()

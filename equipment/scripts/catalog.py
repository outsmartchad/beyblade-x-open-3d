"""Verify the exported files and index their exact bytes. No dependencies."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
import struct
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


def ref(path):
    return {
        "path": "equipment/" + path.relative_to(ROOT).as_posix(),
        "bytes": path.stat().st_size,
        "sha256": sha256(path.read_bytes()).hexdigest(),
    }


def check(row, arkit):
    slug = row["slug"]
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
    glb, usd = [ROOT / "models" / (slug + "." + fmt) for fmt in ("glb", "usdz")]
    assert not glb.is_symlink() and not usd.is_symlink()
    with ZipFile(usd) as z:
        assert z.namelist() == [slug + ".usdc"] and z.testzip() is None, slug
        assert z.read(slug + ".usdc")[:8] == b"PXR-USDC", slug
    if arkit:
        test = subprocess.run(
            ["usdchecker", "--arkit", str(usd)], capture_output=True, text=True
        )
        if test.returncode != 0 or "Success!" not in test.stdout + test.stderr:
            raise RuntimeError(f"{slug}: {test.stdout[-750:]} {test.stderr[-300:]}")
    buf = glb.read_bytes()
    magic, ver, total, n, kind = struct.unpack_from("<4sIII4s", buf)
    assert (magic, ver, total, kind) == (b"glTF", 2, len(buf), b"JSON")
    doc = json.loads(buf[20 : 20 + n])
    assert not set(doc) & {
        "images",
        "textures",
        "cameras",
        "animations",
        "extensionsRequired",
    }
    assert len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0]
    assert all(set(s) <= {"name", "mesh"} for s in doc["nodes"])
    assert all("pbrMetallicRoughness" in p for p in doc["materials"])
    lo, hi = [float("inf")] * 3, [float("-inf")] * 3
    triangles = 0

    def stream(k):
        a = doc["accessors"][k]
        v = doc["bufferViews"][a["bufferView"]]
        assert "byteStride" not in v
        f = {5126: "fff", 5123: "H", 5125: "I"}[a["componentType"]]
        start = 28 + n + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return struct.iter_unpack(
            "<" + f,
            memoryview(buf)[start : start + struct.calcsize("<" + f) * a["count"]],
        )

    for m in doc["meshes"]:
        for p in m["primitives"]:
            assert p.get("mode", 4) == 4 and 0 <= p["material"] < len(doc["materials"])
            count = doc["accessors"][p["attributes"]["POSITION"]]["count"]
            for xyz in stream(p["attributes"]["POSITION"]):
                for k, x in enumerate(xyz):
                    assert isfinite(x) and abs(x) < 1, slug
                    lo[k], hi[k] = min(lo[k], x), max(hi[k], x)
            assert all(
                0.995 < x * x + y * y + z * z < 1.005
                for x, y, z in stream(p["attributes"]["NORMAL"])
            ), slug
            assert all(0 <= i < count for (i,) in stream(p["indices"]))
            idx = doc["accessors"][p["indices"]]["count"]
            assert idx % 3 == 0
            triangles += idx // 3
    assert triangles > 100 and min(b - a for a, b in zip(lo, hi)) > 0.0005
    item = {
        **row,
        "triangles": triangles,
        "materials": len(doc["materials"]),
        "sizeMm": [round((b - a) * 1000, 3) for a, b in zip(lo, hi)],
        "files": {"glb": ref(glb), "usdz": ref(usd)},
    }
    if row["category"] == "stadium":
        court = ROOT / "courts" / (row["layout"] + ".json")
        fixture = read(court)
        assert fixture["layout"] == row["layout"] and fixture["measured"] is False
        assert any(m["name"].startswith("ContactBowl__") for m in doc["meshes"])
        gates = fixture["gates"]
        zones = Counter(
            g for i, g in enumerate(gates) if g != "wall" and g != gates[i - 1]
        )
        item["zones"] = {k: zones[k] for k in ("over", "xtreme")}
        item["files"]["court"] = ref(court)
    return item


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--arkit", action="store_true")
    args = parser.parse_args()
    rows = read(ROOT / "catalog/products.json")
    assert len(rows) == len({r["slug"] for r in rows})
    with ThreadPoolExecutor(3) as pool:
        assets = list(pool.map(lambda r: check(r, args.arkit), rows))
    assert {
        s.name for s in (ROOT / "models").iterdir() if not s.name.startswith(".")
    } == {a["slug"] + "." + fmt for a in assets for fmt in ("glb", "usdz")}
    assert len({a["files"]["glb"]["sha256"] for a in assets}) == len(rows)
    layouts = {a["layout"] for a in assets if "layout" in a}
    assert {s.stem for s in (ROOT / "courts").glob("*.json")} == layouts
    manifest = {
        "schemaVersion": 1,
        "license": {"code": "MIT", "assets": "CC-BY-4.0"},
        "units": "m",
        "up": "Y",
        "measured": False,
        "counts": {
            "total": len(assets),
            "layouts": len(layouts),
            **Counter(r["category"] for r in rows),
        },
        "assets": assets,
    }
    target = ROOT / "manifest.json"
    if args.write:
        target.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    else:
        assert read(target) == manifest, (
            "Manifest drift. Inspect the sources before regenerating."
        )
    print(
        manifest["counts"],
        "ARKit checked" if args.arkit else "structural checks passed",
    )


if __name__ == "__main__":
    main()

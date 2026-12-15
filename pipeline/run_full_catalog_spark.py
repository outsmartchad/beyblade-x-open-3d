#!/usr/bin/env python3
"""Overnight Full-Catalog Runner for DGX Spark (GB10) Zero-Photo-Shoot 3D Pipeline.

Stages all remaining unmapped Blade / LockChip / MainBlade / AssistBlade catalog images
from Firebase (`knownBeyblades` + `beybladeParts`), deduplicates by physical mold name
to stay cleanly inside Firebase's 500-model manifest cap, runs TRELLIS.2 on `vincent_spark`,
post-processes in Blender (hybrid CAD socket + Gear Chip lens + clean-room export),
and prepares a ready-to-review `full_catalog_publish_plan.json`.

Usage:
  python3 run_full_catalog_spark.py --limit 50 --job-dir beyblade-batch-01
  python3 run_full_catalog_spark.py --all --job-dir beyblade-full-catalog
"""

import argparse
import json
import re
import subprocess
import urllib.request
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40] or "part"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", default="/tmp/firebase_catalog_audit.json")
    ap.add_argument("--job-dir", default="beyblade-batch-next")
    ap.add_argument("--limit", type=int, default=30, help="Max blades to stage in this run (0 = all)")
    ap.add_argument("--all", action="store_true", help="Stage all remaining unmapped unique blade molds")
    ap.add_argument("--skip-spark", action="store_true", help="Only stage images & metadata locally")
    args = ap.parse_args()

    audit = json.loads(Path(args.audit).read_text())
    mapped_beys = set((audit.get("manifest") or {}).get("beys", {}).keys())
    parts_by_id = {p["id"]: p for p in audit["parts"]}

    # Group unmapped blades by normalized mold name (prefer earliest flagship release per mold)
    seen_molds = {}
    for p in audit["parts"]:
        if p.get("category") != "blade":
            continue
        pid = p["id"]
        if pid in mapped_beys:
            continue
        url = p.get("imageUrl")
        if not url:
            continue
        mold = re.sub(r"\s*\(.*?\)", "", str(p.get("enName") or "")).strip().upper()
        if not mold or mold in ("■", pid.upper()):
            continue
        if mold not in seen_molds:
            code = str(p.get("setID") or p.get("series") or "BX").split()[0]
            seen_molds[mold] = {
                "slug": f"{slugify(code)}-{slugify(mold)}",
                "mold": mold,
                "part_id": pid,
                "bey_id": pid,
                "product_code": code,
                "series": str(p.get("series") or "BX").upper(),
                "image_url": url,
                "recolor_part_ids": [pid],
            }
        else:
            seen_molds[mold]["recolor_part_ids"].append(pid)

    candidates = list(seen_molds.values())
    if not args.all and args.limit > 0:
        candidates = candidates[: args.limit]

    stage_in = PIPELINE_DIR / f"{args.job_dir}_in"
    stage_raw = PIPELINE_DIR / f"{args.job_dir}_raw"
    stage_prod = PIPELINE_DIR / f"{args.job_dir}_prod"
    stage_clean = PIPELINE_DIR / f"{args.job_dir}_clean"
    stage_qa = PIPELINE_DIR / f"{args.job_dir}_qa"
    for d in (stage_in, stage_raw, stage_prod, stage_clean, stage_qa):
        d.mkdir(parents=True, exist_ok=True)

    print(f"Staging {len(candidates)} unique unmapped blade molds into {stage_in}...")
    for item in candidates:
        dst = stage_in / f"{item['slug']}.png"
        if not dst.exists():
            urllib.request.urlretrieve(item["image_url"], dst)
        item["local_png"] = str(dst)

    (stage_in / "batch_meta.json").write_text(json.dumps(candidates, indent=2) + "\n")
    if args.skip_spark:
        print(f"Staged {len(candidates)} PNGs. Run without --skip-spark to execute on vincent_spark.")
        return

    remote_base = f"~/.local/share/spark-multimodal/{args.job_dir}"
    subprocess.run(["ssh", "-o", "ConnectTimeout=20", "vincent_spark", f"mkdir -p {remote_base}/in {remote_base}/out"], check=True)
    subprocess.run(["scp", "-o", "ConnectTimeout=20", str(PIPELINE_DIR / "spark_trellis_batch.py"), f"vincent_spark:{remote_base}/"], check=True)
    subprocess.run(["scp", "-o", "ConnectTimeout=20"] + [item["local_png"] for item in candidates] + [f"vincent_spark:{remote_base}/in/"], check=True)

    print(f"Launching TRELLIS.2 batch on vincent_spark (~{len(candidates) * 52 // 60} min estimated)...")
    subprocess.run(
        ["ssh", "-o", "ConnectTimeout=20", "vincent_spark",
         f"python3 -u {remote_base}/spark_trellis_batch.py --job-dir {args.job_dir} --faces 65000 --tex 1024"],
        check=True,
    )
    subprocess.run(["scp", "-o", "ConnectTimeout=20", f"vincent_spark:{remote_base}/out/*.glb", str(stage_raw) + "/"], check=True)

    for item in candidates:
        raw_glb = stage_raw / f"{item['slug']}.glb"
        if not raw_glb.exists():
            continue
        subprocess.run(
            [BLENDER, "-b", "--factory-startup", "-P", str(PIPELINE_DIR / "postprocess_blade.py"), "--",
             "--raw-glb", str(raw_glb), "--ref-png", item["local_png"],
             "--slug", item["slug"], "--series", item["series"],
             "--out-dir", str(stage_prod), "--clean-dir", str(stage_clean),
             "--qa-png", str(stage_qa / f"qa_{item['slug']}.png")],
            check=True,
        )
    print(f"Batch complete! Inspect QA sheets in {stage_qa}, then run build_publish_plan.py + batch_publish_firebase.mjs.")


if __name__ == "__main__":
    main()

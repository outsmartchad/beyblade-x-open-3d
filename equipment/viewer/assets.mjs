/**
 * Pack display copies only. Full-resolution downloads use the catalog originals.
 * Usage: node assets.mjs OUTPUT_DIR BLENDER_POSTER_DIR
 */
import {
  mkdirSync,
  readFileSync,
  copyFileSync,
  mkdtempSync,
  rmSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import assert from "node:assert/strict";

const here = fileURLToPath(new URL(".", import.meta.url));
const root = resolve(here, "../..");
const [output, input] = process.argv.slice(2);
if (!output || !input)
  throw Error("Supply the viewer output and poster directories.");
const out = resolve(output);
const posters = resolve(input);
const { assets } = JSON.parse(readFileSync(resolve(here, "../manifest.json")));
for (const d of ["models", "tops", "images", "courts"])
  mkdirSync(join(out, d), { recursive: true });
function pack(inPath, outPath, opts = []) {
  execFileSync(process.execPath, [
    join(here, "node_modules/gltfpack/cli.js"),
    "-i",
    inPath,
    "-o",
    outPath,
    "-cc",
    "-ce",
    "ext",
    "-vp",
    "16",
    "-vn",
    "10",
    "-km",
    "-kn",
    "-ke",
    ...opts,
  ]);
}
function check(file) {
  const path = resolve(root, file.path);
  const bytes = readFileSync(path);
  assert.equal(createHash("sha256").update(bytes).digest("hex"), file.sha256);
  return path;
}
const courts = new Set();
for (const { slug, files, layout } of assets) {
  pack(check(files.glb), join(out, "models", slug + ".glb"));
  execFileSync("cwebp", [
    "-quiet",
    "-m",
    "5",
    "-q",
    "90",
    join(posters, slug + ".png"),
    "-o",
    join(out, "images", slug + ".webp"),
  ]);
  if (layout && !courts.has(layout)) {
    copyFileSync(check(files.court), join(out, "courts", layout + ".json"));
    courts.add(layout);
  }
}
const temp = mkdtempSync(join(tmpdir(), "lab-tops-"));
try {
  execFileSync(process.execPath, [resolve(here, "../scripts/tops.mjs"), temp]);
  const tops = JSON.parse(readFileSync(join(temp, "tops.json")));
  for (const { id } of tops)
    pack(join(temp, id + ".glb"), join(out, "tops", id + ".glb"), [
      "-si",
      "0.38",
      "-se",
      "0.0004",
    ]);
  copyFileSync(join(temp, "tops.json"), join(out, "tops/index.json"));
  console.log(
    assets.length,
    "equipment models and posters,",
    courts.size,
    "courts,",
    tops.length,
    "example combos.",
  );
} finally {
  rmSync(temp, { recursive: true, force: true });
}

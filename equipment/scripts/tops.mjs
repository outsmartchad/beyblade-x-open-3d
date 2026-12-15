/** Build a few example GLBs directly from the public part library. Node 23.6+. */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";
import { assemble, starters } from "../../studio/assembly.ts";
import { packGLB } from "../../studio/glb.ts";
import { shapeFromAssembly } from "../physics/assembly.mjs";

const root = fileURLToPath(new URL("../../", import.meta.url));
const json = (file) =>
  JSON.parse(fs.readFileSync(path.join(root, file), "utf8"));
const all = json("manifest.json").assets;
const assets = new Map(all.map((row) => [row.slug, row]));
export const fits = json("studio/parts.json");
export const choices = {
  rod: starters.classic,
  sword: {
    blade: "blade-bx-01-01-dransword-edb8d4-clean",
    ratchet: "ratchet-3-60",
    bit: "bit-f",
  },
  dragoon: {
    blade: "blade-bx-34-cobaltdragoon-8bd253-clean",
    ratchet: "ratchet-2-60",
    bit: "bit-c",
  },
  brave: starters.cx,
  blitz: starters.expand,
  valkyrie: { blade: "blade-bxg-63-gloryvalkyrie-571db2-clean", bit: "bit-lf" },
};
export function build(selection) {
  const parts = {};
  for (const [category, slug] of Object.entries(selection)) {
    const row = assets.get(slug);
    if (!row || category !== row.category.replace("blade-clean", "blade"))
      throw Error("Invalid component " + slug);
    parts[category] = { ...row, category, fit: fits[slug] };
  }
  const combo = assemble(parts);
  return { combo, shape: shapeFromAssembly(combo, fits) };
}

if (
  process.argv[1] &&
  fs.existsSync(process.argv[1]) &&
  fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)
) {
  const out = process.argv[2] || "out/tops";
  fs.mkdirSync(out, { recursive: true });
  const records = [];
  for (const [id, picks] of Object.entries(choices)) {
    const { combo, shape } = build(picks);
    const glbs = combo.layers.map((layer) => {
      const row = assets.get(layer.slug);
      const data = fs.readFileSync(path.join(root, row.glb));
      if (createHash("sha256").update(data).digest("hex") !== row.glb_sha256)
        throw Error("Asset integrity failure");
      return data;
    });
    const result = packGLB(combo, glbs);
    fs.writeFileSync(path.join(out, id + ".glb"), result);
    records.push({ id, label: combo.label, url: combo.preview, shape });
    console.log(
      id,
      combo.label,
      combo.weightG + " g",
      combo.heightMm + " mm",
      combo.spin,
    );
  }
  fs.writeFileSync(
    path.join(out, "tops.json"),
    JSON.stringify(records, null, 2) + "\n",
  );
}

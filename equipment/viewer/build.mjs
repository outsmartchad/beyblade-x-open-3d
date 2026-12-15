import { build } from "esbuild";
import { copyFileSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
import { revisions, credit } from "../../mcp/catalog.mjs";
const here = fileURLToPath(new URL(".", import.meta.url));
const out = resolve(process.argv[2] || join(here, "../../out/lab"));
process.chdir(here);
mkdirSync(out, { recursive: true });
const read = (f) => readFileSync(f, "utf8");
const { assets, counts } = JSON.parse(read("../manifest.json"));
writeFileSync(
  join(out, "gear.json"),
  JSON.stringify({ assets, counts, credit, revisions }),
);
writeFileSync(
  join(out, "licenses.txt"),
  [
    "../../LICENSE",
    "../../LICENSE-ASSETS",
    "node_modules/three/LICENSE",
    "node_modules/gltfpack/LICENSE.md",
  ]
    .map(read)
    .join("\n\n"),
);
copyFileSync("index.html", join(out, "index.html"));
await build({
  entryPoints: ["app.ts", "scene.ts", "lab.css", "nav.css"],
  outdir: out,
  bundle: true,
  external: ["./scene.js", "/3d/vendor/*"],
  format: "esm",
  minify: true,
  target: "es2022",
  legalComments: "eof",
  logLevel: "info",
});

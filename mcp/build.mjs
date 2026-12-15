import { build } from "esbuild";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

process.chdir(dirname(fileURLToPath(import.meta.url)));
const bytes = file => readFileSync(file);
const output = "dist/321goshoot.mjs";
const bundle = "dist/321goshoot.mcpb";
const release = JSON.parse(bytes("manifest.json"));
const packageInfo = JSON.parse(bytes("package.json"));
if (release.version !== packageInfo.version) throw new Error("Check the package and bundle versions.");

const result = await build({
  entryPoints: ["server.mjs"],
  bundle: true,
  platform: "node",
  format: "esm",
  target: "node20.11",
  minify: true,
  legalComments: "eof",
  write: false,
  metafile: true,
  banner: { js: 'import { createRequire as __localRequire } from "node:module"; const require = __localRequire(import.meta.url);' },
});
const packages = new Set();
for (const [input, content] of Object.entries(Object.values(result.metafile.outputs)[0].inputs)) {
  const path = input.match(/^(.+\/)?node_modules\/(?:@[^/]+\/)?[^/]+/);
  if (path && content.bytesInOutput > 0) packages.add(path[0]);
}
let notice = bytes("../LICENSE").toString();
for (const dir of [...packages].sort()) {
  const meta = JSON.parse(bytes(join(dir, "package.json")));
  const license = readdirSync(dir).find(f => /^licen[cs]e(\.(md|txt))?$/i.test(f));
  if (!license) throw new Error("Check license for " + dir);
  notice += "\n" + meta.name + " " + meta.version + "\n" + bytes(join(dir, license)) + "\n";
}
mkdirSync("dist", { recursive: true });
writeFileSync(output, result.outputFiles[0].text + "\n/*\n" + notice.replaceAll("*/", "* /") + "*/\n");
const work = mkdtempSync("dist/package-");
try {
  copyFileSync(output, join(work, "321goshoot.mjs"));
  copyFileSync("manifest.json", join(work, "manifest.json"));
  copyFileSync("../LICENSE-ASSETS", join(work, "LICENSE-ASSETS"));
  const cli = "node_modules/@anthropic-ai/mcpb/dist/cli/cli.js";
  const run = (...args) => execFileSync(process.execPath, [cli, ...args], { stdio: "inherit" });
  run("validate", join(work, "manifest.json"));
  run("pack", work, bundle);
} finally {
  rmSync(work, { recursive: true, force: true });
}
const sums = [output, bundle].map(file => createHash("sha256").update(bytes(file)).digest("hex")
  + "  " + file.slice("dist/".length));
writeFileSync("dist/SHA256SUMS.txt", sums.join("\n") + "\n");
console.log(sums.join("\n"));

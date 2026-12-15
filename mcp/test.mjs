import test from "node:test";
import assert from "node:assert/strict";
import { mkdtemp, readFile, readdir, rm, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { search, details, download } from "./catalog.mjs";

const glb = "ratchet-1-60";
const folder = async t => {
  const dir = await mkdtemp(join(tmpdir(), "goshoot-test-"));
  const before = process.env.GOSHOOT_DOWNLOADS;
  process.env.GOSHOOT_DOWNLOADS = dir;
  t.after(async () => {
    if (before === undefined) delete process.env.GOSHOOT_DOWNLOADS;
    else process.env.GOSHOOT_DOWNLOADS = before;
    await rm(dir, { recursive: true, force: true });
  });
  return dir;
};

test("search is offline, paginated and preserves distinct editions", () => {
  assert.equal(search({}).total, 414);
  for (const [category, number] of Object.entries({ blade: 320, ratchet: 38, bit: 56 })) {
    assert.equal(search({ category }).total, number);
  }
  const list = [];
  for (let offset = 0; offset !== null;) {
    const page = search({ offset, limit: 21 });
    list.push(...page.models);
    offset = page.nextOffset;
  }
  assert.equal(new Set(list.map(m => m.slug)).size, 414);
  assert.equal(list.flatMap(m => m.aliases ?? []).length, 29);
  for (const item of list) {
    for (const query of item.aliases ?? []) {
      assert.deepEqual(search({ query }).models.map(m => m.slug), [item.slug]);
    }
    const record = details(item.slug);
    assert.equal(record.credit.license, "CC BY 4.0");
    assert.equal(search({ query: item.slug }).models[0].slug, item.slug);
  }
  assert.equal(search({ query: "１‑６０" }).models[0].slug, glb);
  assert.equal(search({ query: "DB" }).total, 1);
  assert.equal(search({ query: "1-60" }).total, 1);
  assert.equal(search({ query: "Ratchet 1-60" }).models[0].slug, glb);
  assert.equal(search({ query: "BX-50" }).total, 9);
  assert.equal(search({ query: "ghostcircle" }).models[0].name, "Ghost Circle");
  assert.equal(search({ query: "BX-50-03" }).total, 2);
  assert.deepEqual(search({ query: "BX-50-03" }).models.map(m => m.variant), ["A", "B"]);
  assert.equal(search({ query: "UX-21-01" }).total, 0);
  assert.equal(search({ query: "Missing part xyz" }).total, 0);
  assert.throws(() => details("../x"));
});

test("check both sources, never save corrupt bytes or overwrite different content", async t => {
  const dir = await folder(t);
  const source = await readFile(new URL("../models/ratchets/ratchet-1-60.glb", import.meta.url));
  const wrong = new Uint8Array(source.length);
  const attempted = [];
  await assert.rejects(download(glb, "glb", undefined, async url => {
    attempted.push(url);
    return new Response(wrong);
  }), /Neither source/);
  assert.equal(attempted.length, 2);
  assert.deepEqual(await readdir(dir), []);
  const fallback = async url => new Response(url.includes("huggingface.co") ? wrong : source);
  const attempts = await Promise.all([download(glb, "glb", undefined, fallback), download(glb, "glb", undefined, fallback)]);
  assert.deepEqual(attempts.map(r => r.status).sort(), ["already_verified", "downloaded"]);
  const file = join(dir, glb + ".glb");
  assert.deepEqual(await readFile(file), source);
  await writeFile(file, "keep");
  await assert.rejects(download(glb, "glb", undefined, fallback), /left untouched/);
  assert.equal(await readFile(file, "utf8"), "keep");
  assert.deepEqual(await readdir(dir), [glb + ".glb"]);
  await assert.rejects(download(glb, "../../file"), /Choose glb/);
  await assert.rejects(download("unknown", "glb"), /Unknown model/);
});

test("bundled server handles a real MCP client and does not accept arbitrary paths", { timeout: 160000 }, async t => {
  const dir = await folder(t);
  const server = process.env.GOSHOOT_TEST_SERVER || fileURLToPath(new URL("./dist/321goshoot.mjs", import.meta.url));
  const transport = new StdioClientTransport({
    command: process.execPath, args: [server], cwd: dir, env: { GOSHOOT_DOWNLOADS: dir },
  });
  const client = new Client({ name: "catalog-client", version: "1.0.0" });
  await client.connect(transport);
  t.after(() => client.close());
  const call = (name, args) => client.callTool({ name, arguments: args }, undefined, { timeout: 130000 });
  const tools = await client.listTools();
  assert.deepEqual(tools.tools.map(tool => tool.name).sort(), ["download_model", "get_model", "search_models"]);
  const response = await call("search_models", { query: "1-60", category: "ratchet" });
  assert.equal(response.structuredContent.models[0].slug, glb);
  const part = (await call("get_model", { slug: glb })).structuredContent;
  assert.equal(part.files.glb.sha256, details(glb).files.glb.sha256);
  assert.equal((await call("download_model", { slug: "../../other", format: "glb" })).isError, true);
  assert.equal((await call("download_model", { slug: glb, format: "exe" })).isError, true);
  assert.equal((await call("get_model", { slug: "unlisted" })).isError, true);
  if (process.env.GOSHOOT_TEST_LIVE !== "1") return;
  for (const [slug, format] of [[glb, "glb"], ["ratchet-1-70", "usdz"], ["bit-db", "glb"],
    ["blade-cx-11-01-cx-11-01-emperormighth-metallic-c-ebf252-clean", "glb"]]) {
    const result = await call("download_model", { slug, format });
    assert(!result.isError, result.content[0].text);
    const output = result.structuredContent;
    assert.equal(output.status, "downloaded");
    assert.equal(output.path, join(dir, slug + "." + format));
    const digest = createHash("sha256").update(await readFile(output.path)).digest("hex");
    assert.equal(digest, details(slug).files[format].sha256);
    const again = await call("download_model", { slug, format });
    assert.equal(again.structuredContent.status, "already_verified");
  }
});

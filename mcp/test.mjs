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
const folder = async (t) => {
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
  for (const [category, number] of Object.entries({
    blade: 320,
    ratchet: 38,
    bit: 56,
  })) {
    assert.equal(search({ category }).total, number);
  }
  const list = [];
  for (let offset = 0; offset !== null;) {
    const page = search({ offset, limit: 21 });
    list.push(...page.models);
    offset = page.nextOffset;
  }
  assert.equal(new Set(list.map((m) => m.slug)).size, 414);
  assert.equal(list.flatMap((m) => m.aliases ?? []).length, 29);
  for (const item of list) {
    for (const query of item.aliases ?? []) {
      assert.deepEqual(
        search({ query }).models.map((m) => m.slug),
        [item.slug],
      );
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
  assert.deepEqual(
    search({ query: "BX-50-03" }).models.map((m) => m.variant),
    ["A", "B"],
  );
  assert.equal(search({ query: "UX-21-01" }).total, 0);
  assert.equal(search({ query: "Missing part xyz" }).total, 0);
  assert.throws(() => details("../x"));
});

test("check both sources, never save corrupt bytes or overwrite different content", async (t) => {
  const dir = await folder(t);
  const source = await readFile(
    new URL("../models/ratchets/ratchet-1-60.glb", import.meta.url),
  );
  const wrong = new Uint8Array(source.length);
  const attempted = [];
  await assert.rejects(
    download(glb, "glb", undefined, async (url) => {
      attempted.push(url);
      return new Response(wrong);
    }),
    /Neither source/,
  );
  assert.equal(attempted.length, 2);
  assert.deepEqual(await readdir(dir), []);
  const fallback = async (url) =>
    new Response(url.includes("huggingface.co") ? wrong : source);
  const attempts = await Promise.all([
    download(glb, "glb", undefined, fallback),
    download(glb, "glb", undefined, fallback),
  ]);
  assert.deepEqual(attempts.map((r) => r.status).sort(), [
    "already_verified",
    "downloaded",
  ]);
  const file = join(dir, glb + ".glb");
  assert.deepEqual(await readFile(file), source);
  await writeFile(file, "keep");
  await assert.rejects(
    download(glb, "glb", undefined, fallback),
    /left untouched/,
  );
  assert.equal(await readFile(file, "utf8"), "keep");
  assert.deepEqual(await readdir(dir), [glb + ".glb"]);
  await assert.rejects(download(glb, "../../file"), /Choose glb/);
  await assert.rejects(download("unknown", "glb"), /Unknown model/);
});

test(
  "bundled server handles a real MCP client and does not accept arbitrary paths",
  { timeout: 160000 },
  async (t) => {
    const dir = await folder(t);
    const server =
      process.env.GOSHOOT_TEST_SERVER ||
      fileURLToPath(new URL("./dist/321goshoot.mjs", import.meta.url));
    const transport = new StdioClientTransport({
      command: process.execPath,
      args: [server],
      cwd: dir,
      env: { GOSHOOT_DOWNLOADS: dir },
    });
    const client = new Client({ name: "catalog-client", version: "1.0.0" });
    await client.connect(transport);
    t.after(() => client.close());
    const call = (name, args) =>
      client.callTool({ name, arguments: args }, undefined, {
        timeout: 130000,
      });
    const tools = await client.listTools();
    assert.deepEqual(tools.tools.map((tool) => tool.name).sort(), [
      "build_combo",
      "download_combo",
      "download_model",
      "get_model",
      "search_models",
    ]);
    const response = await call("search_models", {
      query: "1-60",
      category: "ratchet",
    });
    assert.equal(response.structuredContent.models[0].slug, glb);
    const part = (await call("get_model", { slug: glb })).structuredContent;
    assert.equal(part.files.glb.sha256, details(glb).files.glb.sha256);
    assert.equal(
      (await call("download_model", { slug: "../../other", format: "glb" }))
        .isError,
      true,
    );
    assert.equal(
      (await call("download_model", { slug: glb, format: "exe" })).isError,
      true,
    );
    assert.equal((await call("get_model", { slug: "unlisted" })).isError, true);
    const wizard = { blade: "Wizard Rod", ratchet: "9-60", bit: "Ball" };
    const preview = (await call("build_combo", wizard)).structuredContent;
    assert.deepEqual(
      preview.layers.map((l) => l.code),
      ["BX-35-04", "9-60", "B"],
    );
    assert.equal(preview.spin, "right");
    assert(preview.preview.startsWith("https://321goshoot.app/3d/studio/?"));
    assert(
      preview.heightMm > preview.centerAboveTipMm &&
        preview.centerAboveTipMm > 0,
    );
    assert.deepEqual(await readdir(dir), []);
    const measured = (
      await call("build_combo", {
        ...wizard,
        grams: { blade: 36, ratchet: 6, bit: 2 },
      })
    ).structuredContent;
    assert.equal(measured.weightG, 44);
    assert(measured.preview.includes("bladeG=36"));
    assert.equal(
      (await call("build_combo", { blade: "CX-11-01R", bit: "OP" }))
        .structuredContent.layers.length,
      2,
    );
    assert.equal(
      (await call("build_combo", { blade: "UX-22", bit: "B" }))
        .structuredContent.integrated,
      "blade",
    );
    for (const args of [
      { ...wizard, blade: "BX-50-03" },
      { ...wizard, blade: "../x" },
      { ...wizard, blade: "UX-17" },
      { ...wizard, bit: "OP" },
      { blade: "UX-22", bit: "TR" },
      { blade: "Wizard Rod", bit: "Ball" },
      { ...wizard, bit: "9-60" },
      { ...wizard, grams: { blade: -3 } },
      { ...wizard, grams: { blade: 999 } },
    ])
      assert.equal(
        (await call("build_combo", args)).isError,
        true,
        JSON.stringify(args),
      );
    if (process.env.GOSHOOT_TEST_LIVE !== "1") return;
    const saved = await call("download_combo", wizard);
    assert(!saved.isError, saved.content[0].text);
    const assembled = saved.structuredContent;
    const bytes = await readFile(assembled.path);
    assert.equal(
      createHash("sha256").update(bytes).digest("hex"),
      assembled.sha256,
    );
    assert.equal(bytes.readUInt32LE(8), bytes.length);
    const scene = JSON.parse(
      bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString(),
    );
    assert.deepEqual(
      scene.scenes[0].nodes.map((i) => scene.nodes[i].extras.category),
      ["blade", "ratchet", "bit"],
    );
    assert.deepEqual(scene.asset.extras.combo.layers, preview.layers);
    assert.equal(scene.images, undefined);
    assert.equal(
      (await call("download_combo", wizard)).structuredContent.status,
      "already_verified",
    );
    await writeFile(assembled.path, "keep");
    assert.equal((await call("download_combo", wizard)).isError, true);
    assert.equal(await readFile(assembled.path, "utf8"), "keep");
    for (const [slug, format] of [
      [glb, "glb"],
      ["ratchet-1-70", "usdz"],
      ["bit-db", "glb"],
      ["blade-cx-11-01-cx-11-01-emperormighth-metallic-c-ebf252-clean", "glb"],
    ]) {
      const result = await call("download_model", { slug, format });
      assert(!result.isError, result.content[0].text);
      const output = result.structuredContent;
      assert.equal(output.status, "downloaded");
      assert.equal(output.path, join(dir, slug + "." + format));
      const digest = createHash("sha256")
        .update(await readFile(output.path))
        .digest("hex");
      assert.equal(digest, details(slug).files[format].sha256);
      const again = await call("download_model", { slug, format });
      assert.equal(again.structuredContent.status, "already_verified");
    }
  },
);

test("local assets assemble into two or three independent layers and reject damaged inputs", async (t) => {
  const { build } = await import("esbuild");
  const dir = await folder(t);
  const bundled = join(dir, "test-combo.mjs");
  await build({
    entryPoints: [fileURLToPath(new URL("combo.mjs", import.meta.url))],
    bundle: true,
    write: true,
    outfile: bundled,
    format: "esm",
    platform: "node",
    target: "node20.11",
  });
  const { pathToFileURL } = await import("node:url");
  const { downloadCombo, buildCombo } = await import(
    pathToFileURL(bundled).href
  );
  const local = async (url) => {
    const file = new URL(url).pathname.match(
      /\/(models\/[a-z-]+\/[a-z0-9-]+\.glb)$/,
    )?.[1];
    assert(file);
    return new Response(await readFile(new URL("../" + file, import.meta.url)));
  };
  const wizard = { blade: "Wizard Rod", ratchet: "9-60", bit: "Ball" };
  const offline = (input) => downloadCombo(input, undefined, local);
  for (const [input, category] of [
    [wizard, null],
    [{ blade: "CX-11-01R", bit: "TR" }, "bit"],
    [{ blade: "UX-22", bit: "B" }, "blade"],
  ]) {
    const out = await offline(input);
    const value = await readFile(out.path);
    const json = JSON.parse(
      value.subarray(20, 20 + value.readUInt32LE(12)).toString(),
    );
    assert.equal(out.combo.integrated, category);
    assert.equal(json.scenes[0].nodes.length, category ? 2 : 3);
    assert.deepEqual(json.asset.extras.combo.layers, buildCombo(input).layers);
    assert.equal(json.asset.extras.license, out.credit.url);
    assert.equal(json.images, undefined);
    assert.equal(json.buffers.length, 1);
    assert.equal(json.buffers[0].uri, undefined);
    assert.equal(value.length, value.readUInt32LE(8));
    assert.equal(createHash("sha256").update(value).digest("hex"), out.sha256);
    assert.equal((await offline(input)).status, "already_verified");
  }
  const other = await offline({ ...wizard, grams: { blade: 35.6 } });
  assert.equal(other.status, "downloaded");
  assert.equal(other.combo.layers[0].source, "user");
  assert.notEqual(other.path, (await offline(wizard)).path);
  assert.throws(
    () => buildCombo({ blade: "CX-11-01R", bit: "OP", grams: { ratchet: 6 } }),
    /No separate/,
  );
  const before = await readdir(dir);
  await assert.rejects(
    downloadCombo(wizard, undefined, async (url) =>
      url.includes("bit-b.glb") ? new Response("damaged") : local(url),
    ),
    /Neither source/,
  );
  await assert.rejects(downloadCombo(wizard, AbortSignal.abort(), local), {
    name: "AbortError",
  });
  assert.deepEqual(await readdir(dir), before);
});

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
const brave = {
  lockChip: "CX-01",
  mainBlade: "CX-01",
  assistBlade: "CX-01",
  ratchet: "6-60",
  bit: "V",
};
const blitz = {
  lockChip: "CX-13",
  overBlade: "CX-13",
  metalBlade: "CX-13",
  assistBlade: "CX-13",
  ratchet: "1-50",
  bit: "I",
};
const hurricane = {
  lockChip: "G2750",
  overBlade: "G2750",
  metalBlade: "G2750",
  assistBlade: "G2750",
  ratchet: "7-55",
  bit: "T",
};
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
  assert.equal(search({}).total, 783);
  for (const [category, number] of Object.entries({
    blade: 374,
    lockChip: 90,
    mainBlade: 86,
    assistBlade: 90,
    overBlade: 25,
    metalBlade: 24,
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
  assert.equal(new Set(list.map((m) => m.slug)).size, 783);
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
  assert.equal(search({ query: "BX-50", category: "blade" }).total, 9);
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
    for (const [stock, layers] of [
      ["CX-01", brave],
      ["CX-13", blitz],
      ["G2750", hurricane],
    ]) {
      const { structuredContent: kit } = await call("build_combo", { stock });
      assert.deepEqual(
        kit.layers,
        (await call("build_combo", layers)).structuredContent.layers,
      );
      assert.equal(search({ query: stock }).stock.code, stock);
    }
    const found = await call("search_models", {
      query: "CX-13",
      category: "metalBlade",
    });
    assert.equal(found.structuredContent.models[0].slug, "metal-cx-13-blitz");
    assert.deepEqual(details("main-cx-13-b-blitz").fit.split, [
      "over-cx-13-b",
      "metal-cx-13-blitz",
    ]);
    for (const [args, expected] of [
      [brave, ["lockChip", "mainBlade", "assistBlade", "ratchet", "bit"]],
      [
        blitz,
        [
          "lockChip",
          "overBlade",
          "metalBlade",
          "assistBlade",
          "ratchet",
          "bit",
        ],
      ],
      [
        hurricane,
        [
          "lockChip",
          "overBlade",
          "metalBlade",
          "assistBlade",
          "ratchet",
          "bit",
        ],
      ],
      [{ blade: "G1940-01", bit: "LF" }, ["blade", "bit"]],
      [
        { ...brave, ratchet: undefined, bit: "TR" },
        ["lockChip", "mainBlade", "assistBlade", "bit"],
      ],
      [
        { ...blitz, ratchet: undefined, bit: "OP" },
        ["lockChip", "overBlade", "metalBlade", "assistBlade", "bit"],
      ],
    ]) {
      const out = await call("build_combo", args);
      assert(!out.isError, out.content[0].text);
      const combo = out.structuredContent;
      assert.deepEqual(
        combo.layers.map((l) => l.category),
        expected,
      );
      assert(
        combo.heightMm > combo.centerAboveTipMm && combo.centerAboveTipMm > 0,
      );
      assert.equal(combo.layers.at(-1).category, "bit");
      for (const layer of combo.layers)
        assert.equal(
          new URL(combo.preview).searchParams.get(layer.category),
          layer.slug,
        );
    }
    const custom = (
      await call("build_combo", {
        ...blitz,
        grams: { lockChip: 1.77, metalBlade: 29.6 },
      })
    ).structuredContent;
    assert.equal(custom.layers[0].grams, 1.77);
    assert.equal(custom.layers[2].source, "user");
    assert(custom.preview.includes("metalBladeG=29.6"));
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
      { ...wizard, lockChip: "CX-01" },
      { stock: "CX-13", blade: "Wizard Rod" },
      { stock: "F9324" },
      { stock: "Missing" },
      {
        lockChip: "CX-01",
        mainBlade: "CX-01",
        assistBlade: "CX-01",
        ratchet: "6-60",
      },
      { ...brave, mainBlade: undefined },
      { ...brave, lockChip: undefined },
      { ...brave, assistBlade: undefined },
      { ...brave, grams: { overBlade: 4 } },
      { ...blitz, mainBlade: "CX-01" },
      { ...blitz, metalBlade: undefined },
      { ...blitz, overBlade: undefined },
      { ...blitz, metalBlade: "bit-b" },
      { ...blitz, bit: "TR" },
      { blade: "G4570", ratchet: "9-60", bit: "HN" },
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

test("local assets assemble into two to six independent layers and reject damaged inputs", async (t) => {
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
  for (const [input, category, count] of [
    [wizard, null, 3],
    [brave, null, 5],
    [blitz, null, 6],
    [hurricane, null, 6],
    [{ ...brave, ratchet: undefined, bit: "TR" }, "bit", 4],
    [{ blade: "G4570", bit: "HN" }, "blade", 2],
    [{ blade: "CX-11-01R", bit: "TR" }, "bit"],
    [{ blade: "UX-22", bit: "B" }, "blade"],
  ]) {
    const out = await offline(input);
    const value = await readFile(out.path);
    const json = JSON.parse(
      value.subarray(20, 20 + value.readUInt32LE(12)).toString(),
    );
    assert.equal(out.combo.integrated, category);
    assert.equal(json.scenes[0].nodes.length, count ?? 2);
    assert.deepEqual(json.asset.extras.combo.layers, buildCombo(input).layers);
    for (const [i, id] of json.scenes[0].nodes.entries()) {
      const { x = 0, y, z = 0 } = out.combo.layers[i];
      assert.deepEqual(json.nodes[id].translation, [
        x / 1000,
        y / 1000,
        z / 1000,
      ]);
    }
    if (input === wizard)
      assert.equal(
        out.sha256,
        "fd12af8497760d2406045c9e119044fe77178274f7cd0b9f977b8023abf94f58",
      );
    assert.equal(json.asset.extras.license, out.credit.url);
    assert.equal(json.images, undefined);
    assert.equal(json.buffers.length, 1);
    assert.equal(json.buffers[0].uri, undefined);
    assert.equal(value.length, value.readUInt32LE(8));
    assert.equal(createHash("sha256").update(value).digest("hex"), out.sha256);
    assert.equal((await offline(input)).status, "already_verified");
  }
  const release = await offline({ stock: "CX-13" });
  assert.equal(release.sha256, (await offline(blitz)).sha256);
  const other = await offline({ ...wizard, grams: { blade: 35.6 } });
  assert.equal(other.status, "downloaded");
  assert.equal(other.combo.layers[0].source, "user");
  assert.notEqual(other.path, (await offline(wizard)).path);
  assert.throws(
    () => buildCombo({ blade: "CX-11-01R", bit: "OP", grams: { ratchet: 6 } }),
    /No separate/,
  );
  const paired = buildCombo({
    lockChip: "CX-13",
    mainBlade: "CX-13",
    assistBlade: "CX-13",
    ratchet: "1-50",
    bit: "I",
  });
  assert.equal(paired.weightG, buildCombo(blitz).weightG);
  assert.equal(paired.heightMm, buildCombo(blitz).heightMm);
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

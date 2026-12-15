import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import { World, Court, STEP, energy, tip, rpm, pose } from "./spin.mjs";
import { build, choices, fits } from "../scripts/tops.mjs";

const folder =
  process.env.EQUIPMENT_PATH || fileURLToPath(new URL("../", import.meta.url));
const read = (file) => JSON.parse(fs.readFileSync(file, "utf8"));
const courts = Object.fromEntries(
  fs
    .readdirSync(folder + "/courts")
    .filter((s) => s.endsWith(".json"))
    .map((name) => {
      const data = read(folder + "/courts/" + name);
      return [data.layout, new Court(data)];
    }),
);
const centered = { x: 0, z: 0, vx: 0, vz: 0, tilt: 0 };
const approx = (a, b, e) =>
  assert.ok(Math.abs(a - b) <= e, "Expected " + a + " near " + b + " ± " + e);

test("Published gate counts and directions", () => {
  for (const [layout, kinds] of Object.entries({
    standard: [1, 2],
    wide: [2, 1],
    infinity: [2, 4],
    bucket: [0, 0],
  })) {
    const line = courts[layout].data.gates;
    const starts = line.filter((v, i) => line.at(i - 1) !== v);
    assert.deepEqual(
      ["xtreme", "over"].map((k) => starts.filter((s) => s === k).length),
      kinds,
    );
  }
  assert.equal(courts.standard.boundary(0, 172).gate, "xtreme");
  assert.equal(courts.wide.boundary(0, 172).gate, "over");
  assert.equal(courts.infinity.boundary(0, -172).gate, "xtreme");
  assert.equal(courts.standard.boundary(0, -160).gate, "wall");
});

test("Each face of the exported contact mesh interpolates on its own collision plane", () => {
  const catalog = read(folder + "/catalog/products.json");
  const seen = new Set();
  for (const { slug, layout } of catalog.filter(
    (r) => r.category === "stadium",
  )) {
    const court = courts[layout];
    const buf = fs.readFileSync(folder + "/models/" + slug + ".glb");
    const len = buf.readUInt32LE(12),
      doc = JSON.parse(buf.toString("utf8", 20, 20 + len));
    const mesh = doc.meshes.find((m) => m.name.startsWith("ContactBowl__"));
    const p = mesh.primitives[0];
    function accessor(id) {
      const a = doc.accessors[id],
        v = doc.bufferViews[a.bufferView];
      const start = 28 + len + (v.byteOffset || 0) + (a.byteOffset || 0);
      assert(!v.byteStride);
      if (a.componentType === 5126)
        return new Float32Array(
          buf.buffer,
          buf.byteOffset + start,
          a.count * 3,
        );
      assert.equal(a.componentType, 5123);
      return new Uint16Array(buf.buffer, buf.byteOffset + start, a.count);
    }
    const xyz = accessor(p.attributes.POSITION),
      idx = accessor(p.indices);
    assert.equal(
      idx.length / 3,
      court.track.length * (2 * court.data.profile.length - 1),
    );
    for (let i = 0; i < idx.length; i += 3) {
      const mid = (k) =>
        (1000 *
          (xyz[idx[i] * 3 + k] +
            xyz[idx[i + 1] * 3 + k] +
            xyz[idx[i + 2] * 3 + k])) /
        3;
      const x = mid(0),
        h = mid(1),
        z = mid(2);
      const f = court.sample(x, z);
      approx(f.height, h, 0.0001);
      assert(f.normal[1] > 0);
      const ax = xyz[idx[i] * 3],
        az = xyz[idx[i] * 3 + 2];
      assert(
        (xyz[idx[i + 1] * 3 + 2] - az) * (xyz[idx[i + 2] * 3] - ax) -
          (xyz[idx[i + 1] * 3] - ax) * (xyz[idx[i + 2] * 3 + 2] - az) >
          0,
        "Reversed bowl winding " + slug,
      );
    }
    seen.add(layout);
  }
  assert.deepEqual(seen, new Set(Object.keys(courts)));
});

test("Free flight follows gravity and conserves angular momentum without losses", () => {
  const w = new World(courts.standard, { drag: 0, wobble: 0, resistance: 0 });
  const b = w.launch({}, { ...centered, drop: 40, rpm: 3600 });
  w.step(48);
  approx(tip(b)[1], 40 - (9810 * 0.05 * (0.05 + STEP)) / 2, 1e-9);
  approx(b.velocity[1], -9810 * 0.05, 1e-8);
  approx(b.turns, -3, 1e-9);
  approx(rpm(b), -3600, 1e-9);
  assert.equal(b.events.landings, 0);
});

test("All stock builds land and spin on the BX-10, including integrated ratchets", () => {
  const stock = read(new URL("../../studio/stock.json", import.meta.url));
  assert(Object.keys(stock).length >= 244);
  for (const { parts } of Object.values(stock)) {
    const { shape } = build(parts);
    const w = new World(courts.standard);
    const b = w.launch(shape, { ...centered, drop: 12, rpm: 3900 });
    w.step(960);
    assert.equal(b.state, "spinning");
    assert(Math.abs(rpm(b)) > 3500 && Math.abs(rpm(b)) < 3900);
    assert(b.events.landings >= 1 && b.contact);
    assert(tip(b)[1] < 0.1);
  }
  for (const code of [50, 60, 70, 80]) {
    const datum = fits["ratchet-1-" + code].datum;
    approx(datum[0], -0.07799, 0.001);
    approx(datum[2], 2.97224, 0.001);
  }
});

test("Every court supports all sample tops with opposite spin and stable orientation", () => {
  for (const c of Object.values(courts))
    for (const picks of Object.values(choices)) {
      const { shape } = build(picks);
      const w = new World(c);
      const b = w.launch(shape, { ...centered, drop: 8 });
      const before = energy(b);
      w.step(5 / STEP);
      const rot = pose(b);
      assert.equal(b.state, "spinning");
      assert(Math.abs(rpm(b)) > 3500 && Math.abs(rpm(b)) < 4800);
      assert.equal(b.turns > 0, shape.spin === "left");
      assert(energy(b) < before);
      assert(b.events.landings && b.contact);
      approx(tip(b)[1], 0, 0.1);
      for (const v of [rot.x, rot.y, rot.z]) approx(Math.hypot(...v), 1, 1e-10);
      approx(
        rot.x.reduce((s, n, i) => s + n * rot.y[i], 0),
        0,
        1e-10,
      );
    }
});

test("Opposing tops exchange momentum and can follow different paths", () => {
  const w = new World(courts.standard, {
    gravity: 0,
    drag: 0,
    resistance: 0,
    wobble: 0,
  });
  const a = w.launch({}, { ...centered, x: -38, vx: 600, drop: 10 });
  const b = w.launch(
    { spin: "left" },
    { ...centered, x: 38, vx: -600, drop: 10 },
  );
  const e = energy(a, 0) + energy(b, 0);
  w.step(40);
  assert.equal(a.events.hits, 1);
  assert.equal(b.events.hits, 1);
  assert(a.velocity[0] < 0 && b.velocity[0] > 0);
  approx(a.velocity[0] + b.velocity[0], 0, 1e-7);
  assert(energy(a, 0) + energy(b, 0) < e);
});

test("Rail exchanges spin and translation, active cover prevents ordinary wall escapes", () => {
  const results = [];
  for (const spin of ["left", "right"]) {
    const w = new World(courts.standard);
    const b = w.launch({ spin }, { ...centered, x: 134, vx: 1050, drop: 0 });
    const e = energy(b);
    while (!b.events.rails && b.time < 0.3) w.step();
    assert(b.events.rails > 0);
    assert(energy(b) < e);
    assert(Math.abs(rpm(b)) < 4750);
    results.push(b.velocity[2]);
  }
  assert(results[0] * results[1] < 0);
  const w = new World(courts.standard);
  const b = w.launch({}, { ...centered, x: 136, drop: 44 });
  b.velocity[1] = 470;
  w.step(96);
  assert(b.events.lid > 0 && b.velocity[1] < 0);
});

test("Deterministic results, controlled spin-down and invalid input rejection", () => {
  const w = new World(courts.standard),
    v = new World(courts.standard);
  const opts = { ...centered, rpm: 110 };
  const a = w.launch({}, opts),
    b = v.launch({}, opts);
  w.step(4800);
  for (let i = 0; i < 300; i++) v.step(16);
  assert.deepEqual(a, b);
  assert.equal(a.state, "stopped");
  assert.throws(() => w.launch({}, { x: 210, z: 40 }));
  assert.throws(() => w.launch({ mass: NaN }));
  assert.throws(() => w.step(-1));
  assert.throws(() => new World(courts.standard, { hitBounce: 1.5 }));
});

test("Viewer and MCP launch presets run on all nine layouts and exits remain possible", async () => {
  const { defaultAim, launchOptions } = await import("./launch.mjs");
  const rod = build(choices.rod).shape,
    sword = build(choices.sword).shape;
  for (const [layout, court] of Object.entries(courts)) {
    const solo = new World(court);
    const first = solo.launch(
      rod,
      launchOptions(4800, 3, false, defaultAim(layout)),
    );
    solo.step(4 / STEP);
    assert.equal(first.state, "spinning", layout);
    assert(first.events.landings > 0 && Math.abs(rpm(first)) > 100);
    if (layout === "standard") assert(first.events.rails > 0);
    for (const aim of ["inside", "bank", "drop"]) {
      const pair = new World(court);
      const one = pair.launch(rod, launchOptions(4800, 3, false, aim));
      const two = pair.launch(sword, launchOptions(4800, 3, true, aim));
      const initial = energy(one) + energy(two);
      for (let i = 0; i < 2 / STEP; i++) {
        pair.step();
        assert(energy(one) + energy(two) <= initial * 1.01);
      }
      assert.equal(one.events.hits, two.events.hits);
      if (aim === "bank" && layout === "standard") assert(one.events.hits > 0);
      if (aim === "bank" && layout === "double")
        assert.equal(one.state, "over");
    }
  }
  assert.throws(() => launchOptions(5000, 3, false, "unknown"), /Choose/);
});

import manifest from "../equipment/manifest.json" with { type: "json" };
import { categories, findEquipment } from "../equipment/catalog/search.mjs";
import { credit, saveVerified, sourceLinks, receiveFile } from "./catalog.mjs";
import { buildCombo } from "./combo.mjs";
import { World, STEP, rpm, tip } from "../equipment/physics/spin.mjs";
import { launchOptions, defaultAim } from "../equipment/physics/launch.mjs";
import { shapeFromAssembly } from "../equipment/physics/assembly.mjs";
import fits from "../studio/parts.json" with { type: "json" };
import standard from "../equipment/courts/standard.json" with { type: "json" };
import wide from "../equipment/courts/wide.json" with { type: "json" };
import infinity from "../equipment/courts/infinity.json" with { type: "json" };
import double from "../equipment/courts/double.json" with { type: "json" };
import bucket from "../equipment/courts/bucket.json" with { type: "json" };
import compact from "../equipment/courts/compact.json" with { type: "json" };
import drop from "../equipment/courts/drop.json" with { type: "json" };
import folding from "../equipment/courts/folding.json" with { type: "json" };
import sneak from "../equipment/courts/sneak.json" with { type: "json" };

const profiles = {
  standard,
  wide,
  infinity,
  double,
  bucket,
  compact,
  drop,
  folding,
  sneak,
};
const index = new Map();
const slugPattern = /^[a-z0-9][a-z0-9-]*$/;
const { assets, counts } = manifest;
if (
  manifest.license.assets !== "CC-BY-4.0" ||
  manifest.measured !== false ||
  Object.keys(profiles).length !== counts.layouts ||
  assets.length !== counts.total
)
  throw Error("Bad equipment manifest.");
for (const item of assets) {
  const { slug, category, layout, files } = item;
  const arena = category === "stadium";
  if (
    !slugPattern.test(slug) ||
    index.has(slug) ||
    !categories.includes(category) ||
    !!files.court !== arena ||
    (arena &&
      (!Object.hasOwn(profiles, layout) || profiles[layout].layout !== layout))
  )
    throw Error("Invalid equipment record.");
  const links = {};
  for (const kind of arena ? ["glb", "usdz", "court"] : ["glb", "usdz"]) {
    const { path, bytes, sha256 } = files[kind];
    const expected =
      kind === "court"
        ? "equipment/courts/" + layout + ".json"
        : "equipment/models/" + slug + "." + kind;
    if (
      path !== expected ||
      !Number.isSafeInteger(bytes) ||
      bytes < 20 ||
      bytes > 25 * 1024 * 1024 ||
      !/^[0-9a-f]{64}$/.test(sha256)
    )
      throw Error("Invalid equipment file.");
    links[kind] = { bytes, sha256, ...sourceLinks(path) };
  }
  const { code, name, aliases, family, spin, status } = item;
  const summary = {
    slug,
    code,
    name,
    category,
    aliases,
    family,
    layout,
    spin,
    status,
    preview: "https://321goshoot.app/3d/equipment/?model=" + slug,
  };
  index.set(slug, { summary, links, item });
}

function entry(slug) {
  const item = index.get(slug);
  if (!item) throw Error("Use an exact equipment slug from search_equipment.");
  return item;
}

export function searchEquipment({
  query = "",
  category,
  limit = 12,
  offset = 0,
} = {}) {
  const result = findEquipment(assets, query, category);
  const total = result.length;
  return {
    total,
    offset,
    nextOffset: offset + limit < total ? offset + limit : null,
    equipment: result
      .slice(offset, offset + limit)
      .map((r) => entry(r.slug).summary),
  };
}

export function getEquipment(slug) {
  const { summary, links, item } = entry(slug);
  const { sizeMm, colors, triangles, zones, treatment, references } = item;
  return {
    ...summary,
    sizeMm,
    colors,
    triangles,
    zones,
    treatment,
    references,
    files: links,
    credit,
    notes:
      "Independent, approximate geometry without printed artwork. Dimensions are estimated." +
      (item.layout
        ? " The JSON profile uses millimeters, +Y up and +Z toward the front. Double is static. Drop and Sneak omit upper-deck and tunnel collisions."
        : ""),
  };
}

export async function downloadEquipment(
  slug,
  format,
  signal,
  fetchFile = fetch,
) {
  const { links } = entry(slug);
  if (!Object.hasOwn(links, format))
    throw Error("Choose glb, usdz, or court for a stadium profile.");
  const file = links[format];
  const court = format === "court";
  const saved = await saveVerified(
    court ? slug + "-court" : slug,
    court ? "json" : format,
    file,
    () => receiveFile(file, signal, fetchFile),
    signal,
  );
  return { ...saved, slug, format };
}

const round = (v) => Math.round(v * 1000) / 1000;
export function simulateSpin({
  stadium = "bx-10-xtreme",
  combo = { blade: "Wizard Rod", ratchet: "9-60", bit: "Ball" },
  second,
  seconds = 4,
  aim,
  launchRpm = 4800,
  tilt = 3,
} = {}) {
  const { summary } = entry(stadium);
  if (!summary.layout)
    throw Error("Choose a stadium slug from search_equipment.");
  if (!Number.isInteger(seconds) || seconds < 1 || seconds > 15)
    throw Error("Choose 1 to 15 whole seconds.");
  aim ??= defaultAim(summary.layout);
  const world = new World(profiles[summary.layout]);
  function create(input, opposite) {
    const build = buildCombo(input);
    const launch = launchOptions(launchRpm, tilt, opposite, aim);
    const body = world.launch(shapeFromAssembly(build, fits), launch);
    return { build, body, launch, samples: [] };
  }
  const tracks = [create(combo, false)];
  if (second) tracks.push(create(second, true));
  const sample = (b) => ({
    seconds: round(b.time),
    rpm: round(Math.abs(rpm(b))),
    tipMm: tip(b).map(round),
    state: b.state,
  });
  for (const t of tracks) t.samples.push(sample(t.body));
  const hz = Math.round(1 / STEP);
  for (let i = 0; i < seconds; i++) {
    const active = tracks.filter((t) => t.body.state === "spinning");
    if (!active.length) break;
    world.step(hz);
    for (const t of active) t.samples.push(sample(t.body));
  }
  const snapshot = ({ build, body, launch, samples }) => ({
    combo: build.label,
    studio: build.preview,
    spin: build.spin,
    massG: build.weightG,
    launch,
    samples,
    events: body.events,
    state: body.state,
  });
  const [first, other] = tracks.map(snapshot);
  return {
    stadium,
    layout: summary.layout,
    preview: summary.preview,
    ...first,
    aim,
    ...(other ? { second: other } : {}),
    stepHz: hz,
    notes: [
      ...new Set(tracks.flatMap((t) => t.build.notes)),
      "Uncalibrated contact simulation. Launch coordinates use mm, velocities mm/s and tilt degrees. RPM is a magnitude. Double is fixed. Drop and Sneak omit upper-deck and tunnel contacts.",
    ],
    credit,
  };
}

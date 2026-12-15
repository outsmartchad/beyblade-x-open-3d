import { createHash } from "node:crypto";
import { assemble, defaults, allLayers } from "../studio/assembly.ts";
import { packGLB } from "../studio/glb.ts";
import {
  details,
  stockBuild,
  search,
  saveVerified,
  receiveVerified,
  credit,
} from "./catalog.mjs";

const fold = (v) =>
  v
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
function pick(category, query, notes) {
  const term = fold(query);
  if (!term) throw Error("Specify a valid part code, name or slug.");
  const candidates = search({ query, category, limit: 50 }).models;
  const exact = candidates.filter((m) =>
    [m.slug, m.code, m.name, ...(m.aliases ?? [])].some(
      (v) => fold(v) === term,
    ),
  );
  if (exact.length === 1) return details(exact[0].slug);
  if (
    category === "blade" &&
    term === "wizardrod" &&
    exact.some((m) => m.slug === defaults.blade)
  ) {
    notes.push(
      "Wizard Rod has multiple releases. Selected BX-35-04 by default. Pass a different exact slug to change it.",
    );
    return details(defaults.blade);
  }
  if (exact.length > 1)
    throw Error(
      "Choose an exact " +
        category +
        " slug from " +
        exact
          .slice(0, 6)
          .map((m) => m.slug)
          .join(", ") +
        ".",
    );
  throw Error(
    "Unknown " +
      category +
      ". Use search_models and provide a matching slug, code or full name.",
  );
}

export function buildCombo(args) {
  const notes = [];
  const parts = {};
  if (args.stock != null) {
    if (allLayers.some((layer) => args[layer] != null))
      throw Error("Use one stock code or select the layers individually.");
    const release = stockBuild(args.stock);
    if (!release)
      throw Error(
        "Unknown or preview-only stock code. Use search_models for a downloadable edition.",
      );
    for (const [layer, slug] of Object.entries(release.parts))
      parts[layer] = details(slug);
    notes.push(release.code + " · " + release.name);
  }
  for (const layer of allLayers) {
    if (args[layer] != null) parts[layer] = pick(layer, args[layer], notes);
  }
  const combo = assemble(parts, args.grams);
  notes.push(
    "Estimated for display. Height is derived from the aligned meshes. Center of mass uses surface centroids weighted by reference or supplied masses. Median values fill gaps. No performance or legal play prediction.",
  );
  return { ...combo, notes, credit };
}
export async function downloadCombo(args, signal, fetchFile = fetch) {
  const combo = buildCombo(args);
  const inputs = await Promise.all(
    combo.layers.map((layer) =>
      receiveVerified(layer.slug, "glb", signal, fetchFile),
    ),
  );
  signal?.throwIfAborted();
  const { notes, credit: attribution, ...assembly } = combo;
  const bytes = packGLB(assembly, inputs);
  const sha256 = createHash("sha256").update(bytes).digest("hex");
  const stem = combo.file + "-" + sha256.slice(0, 12);
  const saved = await saveVerified(
    stem,
    "glb",
    { sha256, bytes: bytes.length },
    () => bytes,
    signal,
  );
  return {
    ...saved,
    combo,
    changes:
      "Combined and positioned neutral component meshes. Include the CC BY 4.0 credit when sharing.",
  };
}

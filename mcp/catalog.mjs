import { createHash, randomUUID } from "node:crypto";
import {
  link,
  lstat,
  mkdir,
  readFile,
  unlink,
  writeFile,
} from "node:fs/promises";
import { homedir } from "node:os";
import { isAbsolute, join } from "node:path";
import manifest from "../manifest.json" with { type: "json" };
import mounting from "../studio/parts.json" with { type: "json" };
import releases from "../studio/stock.json" with { type: "json" };

export const revisions = {
  huggingFace: "99a72e40e11b63a0ed9664aec0c5d23fa239605b",
  github: "a663c282e154d5014b3c145cbcabcc6270a3cea8",
};
export const credit = {
  author: "outsmartchad/beyblade-x-open-3d (321GoShoot Open 3D Initiative)",
  license: "CC BY 4.0",
  url: "https://creativecommons.org/licenses/by/4.0/",
  source:
    "https://github.com/outsmartchad/beyblade-x-open-3d/tree/" +
    revisions.github,
  terms:
    "Credit the author, include the license link and indicate any changes.",
};

const roots = [
  "https://huggingface.co/datasets/Vincentso/beyblade-x-open-3d/resolve/" +
    revisions.huggingFace +
    "/",
  "https://raw.githubusercontent.com/outsmartchad/beyblade-x-open-3d/" +
    revisions.github +
    "/",
];
export function sourceLinks(path) {
  return { url: roots[0] + path + "?download=true", mirror: roots[1] + path };
}
const folders = {
  "blade-clean": "blades-clean",
  ratchet: "ratchets",
  bit: "bits",
  lockChip: "lock-chips",
  mainBlade: "main-blades",
  overBlade: "over-blades",
  metalBlade: "metal-blades",
  assistBlade: "assist-blades",
};
const models = new Map();
const digest = (bytes) => createHash("sha256").update(bytes).digest("hex");
const fold = (text) =>
  text
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
const key = (part) => part.category + " " + part.code + " " + part.name;
const counts = new Map();
for (const part of manifest.assets)
  counts.set(key(part), (counts.get(key(part)) || 0) + 1);
const seen = new Map();

if (!manifest.cleanRoom || manifest.license.assets !== "CC-BY-4.0")
  throw new Error("Unexpected catalog");
for (const part of manifest.assets) {
  const { slug, code, name, category, triangles } = part;
  if (
    !/^[a-z0-9][a-z0-9-]*$/.test(slug) ||
    models.has(slug) ||
    !Object.hasOwn(folders, category) ||
    part.images !== 0
  ) {
    throw new Error("Unexpected catalog entry");
  }
  const files = {};
  for (const fmt of ["glb", "usdz"]) {
    const path = "models/" + folders[category] + "/" + slug + "." + fmt;
    const sha256 = part[fmt + "_sha256"];
    const bytes = part[fmt + "_bytes"];
    if (
      path !== part[fmt] ||
      !/^[0-9a-f]{64}$/.test(sha256) ||
      !Number.isSafeInteger(bytes) ||
      bytes < 20 ||
      bytes > 25 * 1024 * 1024
    ) {
      throw new Error("Invalid model file metadata");
    }
    files[fmt] = {
      bytes,
      sha256,
      ...sourceLinks(path),
    };
  }
  const summary = {
    slug,
    code,
    name: { "bit-tr": "Trans", "bit-op": "Operate" }[slug] ?? name,
    category: category.replace("-clean", ""),
    triangles,
  };
  if (!Object.hasOwn(mounting, slug))
    throw new Error("Missing part dimensions.");
  if (mounting[slug].integrated) summary.integratedRatchet = true;
  if (mounting[slug].split) summary.split = mounting[slug].split;
  if (part.aliases?.length) summary.aliases = part.aliases;
  if (counts.get(key(part)) > 1) {
    const position = seen.get(key(part)) || 0;
    summary.variant = String.fromCharCode(65 + position);
    seen.set(key(part), position + 1);
  }
  summary.preview = "https://321goshoot.app/3d/?model=" + slug;
  models.set(slug, { summary, files });
}
if (models.size !== manifest.counts.total)
  throw new Error("Incomplete catalog");

const sets = new Map();
for (const [code, release] of Object.entries(releases)) {
  if (
    sets.has(fold(code)) ||
    !release.parts.bit ||
    Object.entries(release.parts).some(
      ([category, slug]) => models.get(slug)?.summary.category !== category,
    )
  )
    throw Error("Invalid stock combo.");
  sets.set(fold(code), { code, ...release });
}
export function stockBuild(code) {
  return sets.get(fold(code));
}

export function search({ query = "", category, offset = 0, limit = 12 }) {
  const term = fold(query);
  const exact = (p) =>
    fold(p.code) === term || p.aliases?.some((alias) => fold(alias) === term);
  const exactCode =
    term &&
    [...models.values()].some(
      ({ summary }) =>
        (!category || category === summary.category) && exact(summary),
    );
  const matches = [];
  for (const { summary: part } of models.values()) {
    if (category && part.category !== category) continue;
    const code = fold(part.code),
      name = fold(part.name);
    const slug = fold(part.slug);
    if (query.trim() && !term) continue;
    if (exactCode && !exact(part)) continue;
    const rank =
      !term || exact(part) || term === slug
        ? 0
        : term === name
          ? 1
          : code.startsWith(term) || name.startsWith(term)
            ? 2
            : (code + name).includes(term) ||
                (fold(part.category) + code).includes(term) ||
                (name + code).includes(term) ||
                (fold(part.category) + name).includes(term)
              ? 3
              : -1;
    if (rank >= 0) matches.push({ rank, part });
  }
  matches.sort((a, b) => a.rank - b.rank);
  const stock = stockBuild(query);
  if (!matches.length && stock) {
    for (const slug of Object.values(stock.parts)) {
      const part = models.get(slug).summary;
      if (!category || part.category === category)
        matches.push({ rank: 0, part });
    }
  }
  const total = matches.length;
  return {
    total,
    ...(stock ? { stock } : {}),
    offset,
    nextOffset: offset + limit < total ? offset + limit : null,
    models: matches.slice(offset, offset + limit).map((match) => match.part),
  };
}

export function details(slug) {
  const match = models.get(slug);
  if (!match)
    throw new Error(
      "Unknown model. Use search_models and choose its exact slug.",
    );
  return { ...match.summary, files: match.files, fit: mounting[slug], credit };
}

async function existing(path, file) {
  let stat;
  try {
    stat = await lstat(path);
  } catch (error) {
    if (error.code === "ENOENT") return false;
    throw error;
  }
  if (
    !stat.isFile() ||
    stat.size !== file.bytes ||
    digest(await readFile(path)) !== file.sha256
  ) {
    throw new Error(
      "A different file or link exists at the destination. It was left untouched.",
    );
  }
  return true;
}

async function receive(url, file, signal, fetchFile) {
  const timeout = AbortSignal.timeout(60000);
  const response = await fetchFile(url, {
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  });
  if (!response.ok || !response.body) throw new Error("Source unavailable");
  const chunks = [];
  let size = 0;
  for await (const chunk of response.body) {
    size += chunk.length;
    if (size > file.bytes) throw new Error("Unexpected file length");
    chunks.push(chunk);
  }
  const bytes = Buffer.concat(chunks);
  if (size !== file.bytes || digest(bytes) !== file.sha256)
    throw new Error("Checksum mismatch");
  return bytes;
}

async function directory() {
  // Only the local client configuration can choose the destination directory.
  const dir =
    process.env.GOSHOOT_DOWNLOADS || join(homedir(), "Downloads", "321GoShoot");
  if (!isAbsolute(dir))
    throw new Error("GOSHOOT_DOWNLOADS must be an absolute directory.");
  await mkdir(dir, { recursive: true, mode: 0o700 });
  if (!(await lstat(dir)).isDirectory())
    throw new Error("Choose a real download directory.");
  return dir;
}

export async function receiveVerified(slug, format, signal, fetchFile = fetch) {
  if (!["glb", "usdz"].includes(format)) throw new Error("Choose glb or usdz.");
  return receiveFile(details(slug).files[format], signal, fetchFile);
}

export async function receiveFile(file, signal, fetchFile = fetch) {
  if (!file.url.startsWith(roots[0]) || !file.mirror.startsWith(roots[1]))
    throw new Error("Unrecognized catalog source.");
  for (const url of [file.url, file.mirror]) {
    signal?.throwIfAborted();
    try {
      return await receive(url, file, signal, fetchFile);
    } catch {
      signal?.throwIfAborted();
    }
  }
  throw new Error(
    "Neither source returned a verified model. Nothing was saved.",
  );
}

export async function saveVerified(slug, format, file, load, signal) {
  if (
    !/^[a-z0-9_-]{1,234}$/.test(slug) ||
    !["glb", "usdz", "json"].includes(format)
  )
    throw new Error("Invalid model filename.");
  const dir = await directory();
  const path = join(dir, slug + "." + format);
  const info = {
    slug,
    format,
    path,
    bytes: file.bytes,
    sha256: file.sha256,
    credit,
  };
  if (await existing(path, file))
    return { ...info, status: "already_verified" };
  const bytes = await load();
  if (bytes.length !== file.bytes || digest(bytes) !== file.sha256)
    throw new Error("Checksum mismatch");
  signal?.throwIfAborted();
  const staging = join(dir, ".321goshoot-" + randomUUID() + ".part");
  await writeFile(staging, bytes, { flag: "wx", mode: 0o600 });
  try {
    signal?.throwIfAborted();
    // Hard-link publication is atomic and never replaces a user's existing file.
    await link(staging, path);
  } catch (error) {
    if (error.code === "EEXIST" && (await existing(path, file))) {
      return { ...info, status: "already_verified" };
    }
    throw error;
  } finally {
    await unlink(staging);
  }
  return { ...info, status: "downloaded" };
}

export async function download(slug, format, signal, fetchFile = fetch) {
  if (!["glb", "usdz"].includes(format)) throw new Error("Choose glb or usdz.");
  const file = details(slug).files[format];
  return saveVerified(
    slug,
    format,
    file,
    () => receiveVerified(slug, format, signal, fetchFile),
    signal,
  );
}

import type { Assembly, Placement } from "./assembly.ts";

/** Pack the verified, self-contained open parts without quantizing or re-meshing. */
type View = { buffer: number; byteOffset?: number; byteLength: number };
type Accessor = { bufferView: number; count: number; sparse?: unknown };
type Primitive = {
  attributes: Record<string, number>;
  indices: number;
  material: number;
};
type Mesh = { primitives: Primitive[] };
type Node = {
  name: string;
  mesh?: number;
  children?: number[];
  translation?: number[];
  extras?: Placement;
};
type Doc = {
  asset: {
    version: string;
    generator?: string;
    copyright?: string;
    extras?: unknown;
  };
  scene: number;
  scenes: { name: string; nodes: number[] }[];
  nodes: Node[];
  materials: unknown[];
  meshes: Mesh[];
  accessors: Accessor[];
  bufferViews: View[];
  buffers: { byteLength: number; uri?: string }[];
  extensionsUsed?: string[];
};
const JSON_TAG = 0x4e4f534a,
  BIN_TAG = 0x004e4942,
  GLTF = 0x46546c67;
const align = (n: number): number => (n + 3) & ~3;
const valid = (ok: boolean): void => {
  if (!ok) throw Error("Malformed or unsupported catalog GLB.");
};
const allowed = new Set([
  "asset",
  "scene",
  "scenes",
  "nodes",
  "materials",
  "meshes",
  "accessors",
  "bufferViews",
  "buffers",
  "extensionsUsed",
]);
function parse(bytes: Uint8Array): { d: Doc; data: Uint8Array } {
  valid(bytes.byteLength >= 32 && bytes.byteLength <= 25 * 1024 * 1024);
  const head = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const word = (i: number): number => head.getUint32(i, true);
  valid(
    word(0) === GLTF &&
      word(4) === 2 &&
      word(8) === bytes.length &&
      word(16) === JSON_TAG,
  );
  const end = 20 + word(12);
  valid(
    end + 8 <= bytes.length &&
      word(end + 4) === BIN_TAG &&
      end + 8 + word(end) === bytes.length,
  );
  const d = JSON.parse(
    new TextDecoder().decode(bytes.subarray(20, end)),
  ) as Doc;
  valid(
    Object.keys(d).every((k) => allowed.has(k)) &&
      d.asset.version === "2.0" &&
      d.buffers.length === 1 &&
      !d.buffers[0].uri,
  );
  valid(
    d.nodes.every((n) => n.mesh != null && !n.children) &&
      d.scenes.length === 1 &&
      d.scenes[0].nodes.length === d.nodes.length,
  );
  valid(
    align(d.buffers[0].byteLength) === word(end) &&
      !JSON.stringify(d.materials).includes("Texture"),
  );
  return { d, data: bytes.subarray(end + 8) };
}

function append(doc: Doc, layer: Placement, bytes: Uint8Array): Uint8Array {
  const { d, data } = parse(bytes);
  const addV = doc.bufferViews.length,
    addA = doc.accessors.length,
    addM = doc.meshes.length,
    addP = doc.materials.length,
    addN = doc.nodes.length + 1;
  const offset = doc.buffers[0].byteLength;
  for (const view of d.bufferViews) {
    valid(
      view.buffer === 0 &&
        (view.byteOffset ?? 0) + view.byteLength <= data.length,
    );
    doc.bufferViews.push({
      ...view,
      byteOffset: (view.byteOffset ?? 0) + offset,
    });
  }
  for (const a of d.accessors) {
    valid(
      Number.isInteger(a.bufferView) &&
        !a.sparse &&
        !!d.bufferViews[a.bufferView],
    );
    doc.accessors.push({ ...a, bufferView: a.bufferView + addV });
  }
  let indices = 0;
  for (const mesh of d.meshes) {
    for (const pr of mesh.primitives) {
      indices += d.accessors[pr.indices].count;
      pr.indices += addA;
      pr.material += addP;
      for (const k of Object.keys(pr.attributes)) pr.attributes[k] += addA;
    }
    doc.meshes.push(mesh);
  }
  valid(indices === 3 * layer.triangles);
  doc.materials.push(...d.materials);
  doc.extensionsUsed = [
    ...new Set([...(doc.extensionsUsed ?? []), ...(d.extensionsUsed ?? [])]),
  ];
  doc.scenes[0].nodes.push(doc.nodes.length);
  doc.nodes.push({
    name: layer.category + " | " + layer.code,
    translation: [(layer.x ?? 0) / 1000, layer.y / 1000, (layer.z ?? 0) / 1000],
    children: d.scenes[0].nodes.map((n) => n + addN),
    extras: layer,
  });
  for (const n of d.nodes) doc.nodes.push({ ...n, mesh: n.mesh! + addM });
  doc.buffers[0].byteLength += data.length;
  return data;
}

export function packGLB(combo: Assembly, assets: Uint8Array[]): Uint8Array {
  valid(
    assets.length === combo.layers.length &&
      assets.length >= 2 &&
      assets.length <= 6 &&
      new Set(combo.layers.map((l) => l.category)).size === assets.length,
  );
  const doc: Doc = {
    asset: {
      version: "2.0",
      generator: "321GoShoot Combo Studio",
      copyright: "321GoShoot Open 3D Initiative / outsmartchad · CC BY 4.0",
      extras: {
        license: "https://creativecommons.org/licenses/by/4.0/",
        source: "https://github.com/outsmartchad/beyblade-x-open-3d",
        changes:
          "Selected and aligned component meshes. Approximate display dimensions and mass estimates.",
        combo,
      },
    },
    scene: 0,
    scenes: [{ name: combo.label, nodes: [] }],
    nodes: [],
    materials: [],
    meshes: [],
    accessors: [],
    bufferViews: [],
    buffers: [{ byteLength: 0 }],
  };
  const bins = combo.layers.map((layer, i) => append(doc, layer, assets[i]));
  const json = new TextEncoder().encode(JSON.stringify(doc)),
    padded = align(json.length);
  const len = doc.buffers[0].byteLength;
  const out = new Uint8Array(28 + padded + len),
    view = new DataView(out.buffer);
  [GLTF, 2, out.length, padded, JSON_TAG].forEach((n, i) =>
    view.setUint32(4 * i, n, true),
  );
  out.set(json, 20);
  out.fill(32, 20 + json.length, 20 + padded);
  view.setUint32(20 + padded, len, true);
  view.setUint32(24 + padded, BIN_TAG, true);
  let cursor = 28 + padded;
  for (const data of bins) {
    out.set(data, cursor);
    cursor += data.length;
  }
  return out;
}

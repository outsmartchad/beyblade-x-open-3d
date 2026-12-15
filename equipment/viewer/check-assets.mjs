import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { Box3, Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { Court } from "../physics/court.mjs";
import assert from "node:assert/strict";
const base = resolve(process.argv[2] || "../../out/lab");
const load = (f) => readFileSync(join(base, f));
const json = (f) => JSON.parse(load(f));
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const { assets } = json("gear.json");
const tops = json("tops/index.json");
let delta = 0,
  checked = 0;
for (const i of [...assets, ...tops]) {
  const data = load(
    i.id ? "tops/" + i.id + ".glb" : "models/" + i.slug + ".glb",
  );
  const { scene } = await loader.parseAsync(
    data.buffer.slice(data.byteOffset, data.byteOffset + data.length),
    "",
  );
  scene.updateMatrixWorld(true);
  const box = new Box3().setFromObject(scene, true);
  const size = box.getSize(new Vector3()).multiplyScalar(1000).toArray();
  assert(!box.isEmpty() && size.every((n) => Number.isFinite(n) && n > 0));
  if (i.id) assert(Math.abs(box.min.y * 1000) < 0.2);
  else {
    assert.equal(
      load("images/" + i.slug + ".webp")
        .subarray(8, 12)
        .toString(),
      "WEBP",
    );
    if (i.layout) {
      const court = new Court(json("courts/" + i.layout + ".json"));
      const floor = scene.children.find((n) =>
        n.name.startsWith("ContactBowl__"),
      );
      assert(floor, i.slug);
      let count = 0;
      floor.traverse((m) => {
        if (!m.isMesh) return;
        const p = m.geometry.attributes.position;
        const v = new Vector3();
        for (let k = 0; k < p.count; k++) {
          v.fromBufferAttribute(p, k)
            .applyMatrix4(m.matrixWorld)
            .multiplyScalar(1000);
          delta = Math.max(
            delta,
            Math.abs(court.sample(v.x, v.z).height - v.y),
          );
          count++;
        }
      });
      assert(count > 5000, i.slug);
      checked += count;
    }
  }
}
console.log({
  models: assets.length,
  combos: tops.length,
  checked,
  maxFloorErrorMm: delta,
});
assert(delta < 0.06);

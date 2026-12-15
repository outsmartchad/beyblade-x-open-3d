/** Repeatable contact stress test, including the two spin directions.
 * Usage: node equipment/scripts/sweep.mjs > out/launches.json
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import { World, Court, tip, energy, STEP } from "../physics/spin.mjs";
import { build, choices } from "./tops.mjs";

const tops = Object.values(choices).map((p) => build(p).shape);
const dir = new URL("../courts/", import.meta.url);
const summary = { launches: 0, samples: 0, courts: {} };
for (const n of fs
  .readdirSync(dir)
  .filter((f) => f.endsWith(".json"))
  .sort()) {
  const court = new Court(JSON.parse(fs.readFileSync(new URL(n, dir), "utf8")));
  const totals = {
    runs: 0,
    finished: {},
    railRuns: 0,
    contactTicks: 0,
    maxPenetrationMm: 0,
    maxEnergyRatio: 0,
  };
  for (const shape of tops)
    for (let i = 0; i < 35; i++) {
      const a = (i * Math.PI * 2) / 35,
        radius = Math.sin(i * 5) * 68,
        v = 180 + ((i * 97) % 2200);
      const opts =
        i === 0
          ? {}
          : {
              x: Math.cos(a) * radius,
              z: Math.sin(a) * radius,
              tilt: Math.sin(a) * 7,
              vx: Math.cos(a * 3 + 0.1) * v,
              vz: Math.sin(a * 3 + 0.1) * v,
              drop: i % 25,
              rpm: 3000 + i * 130,
            };
      const world = new World(court);
      const b = world.launch(shape, opts),
        initial = energy(b);
      for (let k = 0; k < 5 / STEP && b.state === "spinning"; k++) {
        world.step();
        summary.samples++;
        const [x, y, z] = tip(b);
        assert(
          [x, y, z, ...b.velocity, ...b.angular, ...b.axis, ...b.mark].every(
            Number.isFinite,
          ),
        );
        const penetration = court.sample(x, z).height - y;
        const ratio = energy(b) / initial;
        assert(ratio <= 1.01, "Unexpected energy gain on " + n);
        assert(penetration < 0.6, "Excessive floor penetration on " + n);
        totals.maxPenetrationMm = Math.max(
          totals.maxPenetrationMm,
          penetration,
        );
        totals.maxEnergyRatio = Math.max(totals.maxEnergyRatio, ratio);
        totals.contactTicks += Number(b.contact);
      }
      if (b.events.rails) totals.railRuns++;
      totals.finished[b.state] = (totals.finished[b.state] || 0) + 1;
      totals.runs++;
      summary.launches++;
    }
  if (["standard", "wide", "infinity"].includes(court.data.layout)) {
    assert(!totals.finished.outside);
    assert(
      totals.finished.over > 0 &&
        totals.finished.xtreme > 0 &&
        totals.railRuns > 0,
    );
  }
  summary.courts[court.data.layout] = totals;
}
console.log(JSON.stringify(summary, null, 2));

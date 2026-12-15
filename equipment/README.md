# Equipment and stadium physics

[Open the equipment library](https://321goshoot.app/3d/equipment/) · [Edition index](manifest.json) · [Model sources](catalog/products.json) · [Simulation](physics/spin.mjs)

The 113 equipment editions are separate from the 783 interchangeable parts. Use a product code to discover a set, then pick a component by its exact slug. BX-46 has two winders and an Infinity stadium. A shared finish may have more than one code. An edition is a model and finish, so these counts include colorways.

| Category | Editions | Details |
| --- | ---: | --- |
| Stadium | 17 | Nine shapes with a shared contact mesh and profile for each layout |
| Launcher | 77 | Entry, standard, long and dragon winders, string, hold and clip styles |
| Grip | 9 | Rigid, custom and rubber grips |
| Case | 5 | Deck cases, storage sleeve and gear cases |
| Pass | 1 | BX-09 exterior with a clear window and clip |
| Sticker | 4 | Blank layout studies only, without prints or licensed symbols |

This snapshot covers the 92 equipment listings in the app catalogue and the equipment found on 86 [Japanese lineup](https://beyblade.takaratomy.co.jp/beyblade-x/lineup/) pages. Eleven other sets in the review contained parts only. The index includes announced products where marked. Regional releases and color variants can be missing. Please [contribute measurements or flag an omission](../CONTRIBUTING.md).

The [Spin Lab source and rebuild guide](viewer/) include the browser controls, six assembled examples, launch conditions and asset checks.

## A court you can launch into

[BX-10](models/bx-10-xtreme.glb) is the initial example. It is documented at a [Hong Kong venue](https://www.littlestepsasia.com/hong-kong/play/indoor-activities/bbxhk-hong-kong/), in a [Taiwan tournament listing](https://luma.com/rhsrwb4c?locale=zh) and at the [GP Final](https://beyblade.takaratomy.co.jp/gpfinal/en/). These are examples of local use. The library makes no claim about market share or event approval.

| Family | Profile | Exit arrangement |
| --- | --- | --- |
| BX-10 and standard colorways | [Standard](courts/standard.json) | Front Xtreme, left and right Over pockets |
| BX-32 | [Wide](courts/wide.json) | Front Over, rear pair of Xtreme openings |
| BX-46 | [Infinity](courts/infinity.json) | Front and back Xtreme, four Over pockets, opposed rail cams |
| BX-37 | [Double](courts/double.json) | Secondary ring fixed in a raised pose |
| F9588 | [Compact](courts/compact.json) | Narrow oval |
| F9578 | [Bucket](courts/bucket.json) | Enclosed floor without a gear rack |
| G0841 | [Folding](courts/folding.json) | Open carry walls |
| G0842 | [Drop](courts/drop.json) | Raised bank and visual upper deck |
| G1940 | [Sneak](courts/sneak.json) | Recessed lane and visual side tunnels |

Standard, Wide and Infinity exit positions follow the top views on page 1 of [the March 2026 rulebook](https://beyblade.takaratomy.co.jp/beyblade-x/_image/regulation_en.pdf). The other layouts are approximate experiments. [Double](https://beyblade.takaratomy.co.jp/beyblade-x/lineup/bx37.html) uses a powered lift in the physical product. This version holds it still. Drop and Sneak use simplified floor and boundary contacts. The upper deck and tunnels have no independent collision response.

Run this in Node from the repository root with `node --input-type=module`. The solver has no third-party dependencies.

```js
import {readFileSync} from "node:fs";
import {World, STEP, rpm, pose} from "./equipment/physics/spin.mjs";
const data = JSON.parse(readFileSync("equipment/courts/standard.json", "utf8"));
const world = new World(data);
const top = world.launch({spin:"right"}, {rpm:4800, x:-48, z:0, vx:100, vz:720});
world.step(Math.round(2 / STEP));
console.log(top.state, rpm(top), pose(top), top.events);
```

An assembly exported with [Combo Studio](../studio) has its tip at the origin. Convert it to a collision envelope with `shapeFromAssembly(combo, fits)` from [assembly.mjs](physics/assembly.mjs), using [the fit data](../studio/parts.json). Use the resulting object as the first argument of `world.launch`. Launch up to three tops before stepping. Render the returned pose as a right-handed orthonormal basis with the origin at `position / 1000` for a scene in meters.

- **Coordinates.** The GLB uses meters. Physics uses grams, millimeters and seconds. Y points up and +Z faces the front exits. Positions are relative to the lowest point on the dish. Positive signed RPM means left spin. Launch RPM is an unsigned magnitude.
- **Contact surface.** The Blender generator and JSON share 240 angular samples, 24 rings and 11,280 triangles per dish. The `ContactBowl` mesh is the triangulated surface. Each point on ring `[q,h]` uses `[q*x, h*(1+bias[i]*(1-q*q)^2), q*z]` from `track[i] = [x,z]`. The diagonal runs from inner sample i to outer sample i+1. `gates[i]` and `guard[i]` describe the segment starting at i.
- **Stepping.** The deterministic CPU solver advances at 960 Hz. Gravity acts on the mass center. The symmetry axis and a radial marker rotate with angular momentum. Normal impulses, friction, drag and approximate gear engagement affect motion. Tangential impulses at the rail exchange rotation and translation. No trajectory is prescribed.
- **Limits.** The collision envelope uses a spherical tip and disks for the gear and blade. Rail teeth are represented by a continuous frictional edge, with an approximate cover stop. The solver stops recording a top when its tip crosses a scoring opening, leaves the arena or remains too slow or tilted. It omits the fall into a pocket, individual tooth contacts, burst separation, elastic blade flex and internal mechanisms. Results depend on estimated dimensions, mass distribution and friction. No physical calibration or match prediction is claimed.

## Rebuild and test

Use Blender 5.2, Python 3.11+ and Node 23.6+ for the TypeScript Studio imports. From the repository root, choose an empty output folder for experiments. Omit `--out out/equipment` only when intentionally replacing the published pairs. Blender revisions can change binary serialization.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P equipment/generators/build.py -- --out out/equipment bx-10-xtreme
python3 equipment/scripts/catalog.py
python3 equipment/scripts/align.py
node --test equipment/physics/spin.test.mjs
node equipment/scripts/sweep.mjs
node equipment/scripts/tops.mjs out/tops
```

Omit the final slug to generate all editions. Add `--arkit` to the catalogue check where `usdchecker` is installed. Use `--write` after intentionally changing the published geometry. The tests compare every exported bowl triangle centroid with the simulator, check the winding and gate directions, launch 244 stock builds and exercise free flight under gravity, collisions, energy loss and spin-down. The sweep covers 1,890 deterministic trials, six builds and nine layouts. It includes left spin, integrated parts and six-layer CX Expand.

To improve accuracy, include the product code, measurement origin, dimensions and a repeatable launch observation. Keep reference photographs and printed artwork out of the asset files.

## License

Original sources and simulation code are available under [MIT](../LICENSE). Equipment geometry and court data are under [CC BY 4.0](../LICENSE-ASSETS). Credit the 321GoShoot Open 3D Initiative, link the license and describe changes. These are independent visualization models without manufacturer artwork. Product names identify the objects studied. No affiliation or endorsement is implied.

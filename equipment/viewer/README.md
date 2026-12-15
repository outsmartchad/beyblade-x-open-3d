# Spin Lab

[Open the viewer](https://321goshoot.app/3d/equipment/) · [Launch two tops on BX-10](https://321goshoot.app/3d/equipment/?model=bx-10-xtreme&second=sword) · [Open the BX-09 pass](https://321goshoot.app/3d/equipment/?model=bx-09-battle-pass)

Explore 113 equipment editions. Pick a stadium and up to two sample combos. Set the initial RPM, tilt and aim. Slowing playback changes how simulation time passes. The solver always uses the same 960 Hz steps. Share the setup with the link button or copy a matching MCP prompt. The cover switch changes visibility only.

## Launch inputs

The [browser](scene.ts) and [MCP](../../mcp) call the same [initial-condition function](../physics/launch.mjs). The top starts 14 mm above the floor at X = −48 mm, Z = 0 mm. The second release mirrors the first. RPM is an unsigned magnitude. Each combination supplies its spin direction and estimated mass.

| Aim | X velocity (mm/s) | Z velocity (mm/s) |
| --- | ---: | ---: |
| Bank | −440 | −810 |
| Inside | 150 | 220 |
| Drop | 0 | 0 |

Double and Folding default to Inside because a bank shot can reach a pocket almost immediately on these courts. All three inputs are available on every layout. Model limits and the scoring openings are documented in the [equipment notes](../README.md).

## Rebuild

Use Blender 5.2, Node 23.6 or newer, npm and the WebP command line encoder `cwebp`. From `equipment/viewer` run

```sh
npm ci --ignore-scripts
npm run check
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P ../generators/render.py -- --out ../../out/posters --size 484 --samples 8 ../models/*.glb
npm run assets -- ../../out/lab ../../out/posters
npm run build -- ../../out/lab
node check-assets.mjs ../../out/lab
```

Publish the contents of `out/lab` as static files under `/3d/equipment/`. The site supplies the optional fonts and icon, the sibling archive and Studio, plus the [MCP downloads](../../mcp). Images, models, JavaScript and court profiles use relative URLs. The display files use Meshopt compression. The six demo tops also use reduced triangle counts. Downloads retrieve the full-resolution originals from pinned, checksum-verified sources.

The asset check decodes every browser mesh, locates the tip origin for each combo and samples the displayed dish vertices against the simulation. That verifies digital alignment. Physical testing and calibration are still needed.

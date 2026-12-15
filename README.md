# Beyblade X Open 3D

**783 parts and 113 equipment editions, each in GLB and USDZ.** Find a model by code, compare its shape in the viewer or bring its mesh into a project. The 321GoShoot Open 3D Initiative maintains the collection.

[Equipment and Spin Lab](https://321goshoot.app/3d/equipment/) · [Combo Studio](https://321goshoot.app/3d/studio/) · [3D archive](https://321goshoot.app/3d/) · [MCP for agents](mcp) · [Hugging Face dataset](https://huggingface.co/datasets/Vincentso/beyblade-x-open-3d) · [Machine-readable manifest](manifest.json) · [Asset license](LICENSE-ASSETS) · [Contribute](CONTRIBUTING.md)

| Folder | Models | Contents |
| --- | ---: | --- |
| [Blades](models/blades-clean) | 374 | Layered chassis, machined faces, raised inserts and neutral centers |
| [Ratchets](models/ratchets) | 38 | Molded shoulders, fasteners and four single-lobe profiles with planar cheeks |
| [Bits](models/bits) | 56 | Shafts, pinions, flanges and contact profiles |
| [Lock Chips](models/lock-chips) | 90 | Neutral faces and indexed lock features |
| [Main Blades](models/main-blades) | 86 | Includes 23 joined Over and Metal pairs |
| [Over Blades](models/over-blades) | 25 | Outer profiles for CX Expand |
| [Metal Blades](models/metal-blades) | 24 | Inner carriers for CX Expand |
| [Assist Blades](models/assist-blades) | 90 | Lower rings with distinct contact surfaces |
| [Equipment](equipment) | 113 | Stadiums, launchers, grips, cases, Battle Pass and blank sticker sheets |

All 1,792 model files are self-contained. Geometry is in meters with Y up. Dimensions and finishes are approximate reconstructions for visualization. The collection excludes catalog photographs, printed artwork and separately reconstructed photo editions.

## Start with a stadium

Open [BX-10](https://321goshoot.app/3d/equipment/?model=bx-10-xtreme), rotate the court and launch a top. The [equipment manifest](equipment/manifest.json) includes checksum-pinned model pairs and nine [court profiles](equipment/courts). The [fixed-step solver](equipment/physics/spin.mjs) and [Blender generators](equipment/generators) share the same floor samples. Geometry and motion are estimates. Read the [physics assumptions and tests](equipment) before using them in a simulator.

## Assemble a combo

[Open Wizard Rod · 9-60 · Ball](https://321goshoot.app/3d/studio/?blade=blade-bx-35-04-wizardrod-d4eee0-clean&ratchet=ratchet-9-60&bit=bit-b). Swap parts, separate the layers, spin the assembly or copy a link that preserves your choices. Export the assembled neutral meshes as one GLB with individually selectable parts. No sign-in is required.

Start with [Dran Brave S](https://321goshoot.app/3d/studio/?stock=CX-01) to swap a Lock Chip, Main Blade or Assist Blade. [Bahamut Blitz BK](https://321goshoot.app/3d/studio/?stock=CX-13) and [Hurricane Enlil IS](https://321goshoot.app/3d/studio/?stock=G2750) let you inspect the Over and Metal Blades separately. The [stock index](studio/stock.json) lists 244 exportable builds by release code, including 180 Hasbro combinations. The site can also preview nine combinations that use a photo edition.

The [assembly engine](studio) is shared by the browser and MCP. It estimates dimensions from the meshes. You can enter measured masses to refine the weight and vertical balance estimate. The preview does not establish physical fit, tournament legality or performance.

The [archive](https://321goshoot.app/3d/) also shows 11 photo-based editions reserved for preview. Some editions share the same mold or use a representative finish. The model count tracks catalog editions. [Suggest a missing part](CONTRIBUTING.md).

## Download a pair

Find the part in [manifest.json](manifest.json) using its unique `slug`. Legacy product identifiers remain searchable through the optional `aliases` field. Some product codes refer to multiple releases or variants. Each record includes a display name, category, triangle count, relative paths, sizes and SHA-256 checksums.

For example, [1-60 GLB](models/ratchets/ratchet-1-60.glb) and [1-60 USDZ](models/ratchets/ratchet-1-60.usdz) share the same geometry. GLB works with web viewers and Blender. USDZ supports Apple Quick Look.

## Ask an agent

Install the [321GoShoot MCP server](mcp) and give your agent this request.

> Build me a Wizard Rod 9-60 Ball, show me the 3D assembly and download it as GLB.

The server returns a Studio link, verifies each input against a pinned catalog and saves the assembled file locally. Use `search_models` to choose a specific edition. [Share your build or tell us what you made](CONTRIBUTING.md).

## Browse and validate a checkout

From the repository root, serve the viewer locally and open [the part list](http://localhost:8080/viewer/).

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

Run the checks with Python 3.10 or newer. The validator compares every pair with the manifest, rejects unlisted models and embedded images, checks mesh budgets, tests ZIP integrity and runs `usdchecker --arkit` when available.

```sh
python3 scripts/validate.py
```

When contributing a model, add its label to [the catalog index](scripts/catalog-index.json), run `python3 scripts/build_manifest.py` and validate the result. Existing slugs are stable identifiers.

## Rebuild the ratchets and bits

The [detailed generator](generators/detail/generate.py) uses Blender's embedded Python and the shared CAD primitives. Tested with Blender 5.2. Choose a new output directory. Omit both `--code` arguments to generate all 94 parts.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P generators/detail/generate.py -- --out ./out/parts --code 1-60 --code DB
```

The [single-lobe profile](generators/detail/single.py) defines the short tip flat and the two planar faces for 1-50, 1-60, 1-70 and 1-80. The original [parametric generator](generators/tier1_parametric.py) remains available for lighter meshes.

## Rebuild a Lock Chip

The [Lock Chip generator](generators/detail/chips.py) reads [edition parameters](generators/detail/chips.json). Omit the code to build all 90 releases. Each chip has a neutral face. Choose a new output folder for each build.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P generators/detail/chips.py -- --out ./out/chips --code CX-01
```

## Make a neutral blade

The [vector CAD generator](generators/tier2_vector_cad_blade.py) creates a starting mesh from a top view you have permission to use. Its image preprocessing needs NumPy, Pillow and SciPy. The finished catalog includes additional hand-tuned profiles and surface details.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P generators/tier2_vector_cad_blade.py -- \
  --ref-png ./my-blade-top.png --slug my-blade --series BX \
  --out-dir ./out/display --clean-dir ./out/clean --qa-png ./out/qa.png
```

The [neutral exporter](generators/neutral_export.py) removes artwork, UV layers and vertex colors from compatible display meshes before export. Review each output for any remaining recognizable marks before sharing. The [experimental reconstruction pipeline](pipeline) is optional.

## License and credit

- [MIT](LICENSE) covers the code, generators and viewer.
- [CC BY 4.0](LICENSE-ASSETS) covers the geometry. Credit **outsmartchad/beyblade-x-open-3d (321GoShoot Open 3D Initiative)**, link to [the license](https://creativecommons.org/licenses/by/4.0/) and describe your changes.

Beyblade and Beyblade X are trademarks of TAKARA TOMY / Hasbro. This independent community project has no affiliation with either company.

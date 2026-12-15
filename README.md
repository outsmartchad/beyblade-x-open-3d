# Beyblade X Open 3D

**412 freely downloadable parts, each in GLB and USDZ.** Find a model by code, compare its shape in the viewer or bring its mesh into a project. The 321GoShoot Open 3D Initiative maintains the collection.

[3D archive](https://321goshoot.app/3d/) · [MCP for agents](mcp) · [Hugging Face dataset](https://huggingface.co/datasets/Vincentso/beyblade-x-open-3d) · [Machine-readable manifest](manifest.json) · [Asset license](LICENSE-ASSETS)

| Folder | Models | Contents |
| --- | ---: | --- |
| [Blades](models/blades-clean) | 318 | Layered chassis, machined faces, raised inserts and neutral centers |
| [Ratchets](models/ratchets) | 38 | Molded shoulders, fasteners and four single-lobe profiles with planar cheeks |
| [Bits](models/bits) | 56 | Shafts, pinions, flanges and contact profiles |

All 824 files are self-contained. Geometry is in meters with Y up. Dimensions and finishes are approximate reconstructions for visualization. The collection excludes catalog photographs, printed artwork and separately reconstructed photo editions.

## Download a pair

Find the part in [manifest.json](manifest.json) using its unique `slug`. Some product codes refer to multiple releases or variants. Each record includes a display name, category, triangle count, relative paths, sizes and SHA-256 checksums.

For example, [1-60 GLB](models/ratchets/ratchet-1-60.glb) and [1-60 USDZ](models/ratchets/ratchet-1-60.usdz) share the same geometry. GLB works with web viewers and Blender. USDZ supports Apple Quick Look.

## Ask an agent

Install the [321GoShoot MCP server](mcp) and ask your agent to find the 1-60 ratchet, download the GLB and return the credit line. The local server verifies each file before saving it.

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

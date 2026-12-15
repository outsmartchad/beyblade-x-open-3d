# 321GoShoot 3D for MCP

Find 783 part editions and 113 equipment editions in one local Model Context Protocol server. Assemble a GLB or test a release on a stadium. Search, assembly calculations and spin simulations work offline. Downloads use a pinned [Hugging Face snapshot](https://huggingface.co/datasets/Vincentso/beyblade-x-open-3d/tree/99a72e40e11b63a0ed9664aec0c5d23fa239605b) with a [GitHub mirror](https://github.com/outsmartchad/beyblade-x-open-3d/tree/a663c282e154d5014b3c145cbcabcc6270a3cea8). No API key or account is needed.

## Install

1. In a desktop client that supports MCP bundles, open [321goshoot.mcpb](https://321goshoot.app/3d/agent/321goshoot.mcpb) and review the install dialog. The bundle is unsigned.
2. For a client that launches stdio servers, save [321goshoot.mjs](https://321goshoot.app/3d/agent/321goshoot.mjs), verify it against [SHA256SUMS.txt](https://321goshoot.app/3d/agent/SHA256SUMS.txt) and configure Node.js 20.11 or newer. Replace the example path with the absolute path to the saved file.

```json
{
  "mcpServers": {
    "321goshoot": {
      "command": "node",
      "args": ["/absolute/path/to/321goshoot.mjs"]
    }
  }
}
```

## Build with an agent

> Build me a Wizard Rod 9-60 Ball, show me the 3D assembly and download it as GLB.

Use `build_combo` for a link and estimates. Call `download_combo` with the same arguments when the user wants the file. Both accept the following input.

```json
{ "blade": "Wizard Rod", "ratchet": "9-60", "bit": "Ball" }
```

[Open this combo](https://321goshoot.app/3d/studio/?blade=blade-bx-35-04-wizardrod-d4eee0-clean&ratchet=ratchet-9-60&bit=bit-b). Wizard Rod defaults to BX-35-04. For other ambiguous names or codes, use an exact slug from the search result. You can also copy a part prompt from the [3D archive](https://321goshoot.app/3d/) or a build prompt from [Combo Studio](https://321goshoot.app/3d/studio/).

Use a single stock code such as `{"stock":"CX-13"}` or `{"stock":"G2750"}` to assemble a release. The [stock index](../studio/stock.json) contains 244 combinations. For a custom build, supply individual layers. This example splits [Bahamut Blitz BK](https://321goshoot.app/3d/studio/?stock=CX-13) into six parts.

```json
{
  "lockChip": "lock-cx-13-bahamut",
  "overBlade": "over-cx-13-b",
  "metalBlade": "metal-cx-13-blitz",
  "assistBlade": "assist-cx-13-k",
  "ratchet": "ratchet-1-50",
  "bit": "bit-i"
}
```

For five layers, replace the Over and Metal fields with `"mainBlade":"main-cx-13-b-blitz"`. For a Classic build, replace the entire CX top with a single `blade`. Never combine stock codes with explicit part selections.

Omit `ratchet` for an integrated part, such as `{"blade":"CX-11-01R","bit":"OP"}`. The optional `grams` object accepts any selected layer from 0.1 to 150 grams, for instance `"grams":{"blade":35.2}`. Supplied masses are included in the share URL. [How the estimates work](../studio).

## Explore equipment

> Find the BX-46 stadium, save its GLB and court JSON, then simulate a stock CX-13 for four seconds at 4,800 RPM.

Search with `{"query":"BX-46","category":"stadium"}`. Call `download_equipment` once per requested format. Use the returned slug when calling `simulate_spin`.

```json
{"stadium":"bx-46-infinity","combo":{"stock":"CX-13"},"seconds":4,"launchRpm":4800,"tilt":3}
```

Pass a second `build_combo` object as `second` for a mirrored two-top launch. The two bodies share a contact count, so count the first result’s `events.hits` only once.

Read the [contact model and limitations](../equipment). The [Spin Lab](https://321goshoot.app/3d/equipment/) and agent share a fixed-step solver. Positions and contact counts are approximate. The model has no physical calibration.

| Tool | Inputs | Result |
| --- | --- | --- |
| `search_equipment` | Optional `query`, `category` (stadium, launcher, pass, grip, case, sticker), `offset`, `limit` | Equipment including all matching set components |
| `get_equipment` | `slug` | GLB and USDZ links, checksums, references and available court data |
| `download_equipment` | `slug`, `format` (glb, usdz or court) | Verified model or stadium profile JSON |
| `simulate_spin` | Optional `stadium`, `combo`, `second` (another build), `aim` (bank, inside or drop), `seconds` (1–15), `launchRpm` (100–18,000), `tilt` (−30 to 30 degrees) | One sample per second and at exit or stop, plus total contact counts |

### Part and combo tools

| Tool | Inputs | Result |
| --- | --- | --- |
| `search_models` | Optional `query`, `category` (one of the [eight layer keys](../studio#choose-the-layers)), `offset`, `limit` (1–50) | Matching slugs, names, codes, preview URLs and a pagination offset |
| `get_model` | `slug` | File URLs, byte counts, SHA-256 digests and license credit |
| `download_model` | `slug`, `format` (glb or usdz) | Verified local path, checksum and attribution |
| `build_combo` | `stock` or individual layers, optional `grams` | Studio URL, layers, estimates, sources, credit and notes |
| `download_combo` | Same as `build_combo` | Assembled GLB path, SHA-256, build details, credit and changes |

## File and network access

The server reads its index from the bundle. It only requests catalog files from the two pinned sources and follows their download redirects. It accepts no caller-supplied URL, shell command or output path. Downloads go to `~/Downloads/321GoShoot`. Set the client's `GOSHOOT_DOWNLOADS` environment variable to an absolute directory to change this. Use a filesystem that supports hard links.

File size and SHA-256 must match the bundled metadata before a file is saved. Repeating a download verifies and reuses the file. Conflicting files are left in place. The downloadable models exclude printed artwork and the photo-based preview editions.

## Build and test

From this directory, using a checkout with the root manifest and models present, run

```sh
npm ci --ignore-scripts
npm run build
npm test
GOSHOOT_TEST_LIVE=1 npm test
```

The build emits the self-contained server, desktop bundle and checksums in `dist/`. The final test contacts the public mirrors and uses an isolated temporary directory. The other tests use a real stdio client, local fixtures and simulated network failures. Bundling embeds the current manifest. Pin both snapshot revisions in `catalog.mjs` when updating that manifest.

[Contribute a tool or report a problem](../CONTRIBUTING.md). The server code uses the [MIT license](../LICENSE). Geometry uses [CC BY 4.0](../LICENSE-ASSETS).

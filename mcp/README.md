# 321GoShoot 3D for MCP

A local Model Context Protocol server for finding 414 open 3D parts and assembling them into a single GLB. Search and combo calculations work offline. Downloads use a pinned [Hugging Face snapshot](https://huggingface.co/datasets/Vincentso/beyblade-x-open-3d/tree/3b307f0e1506045af668a9c1ae05abfeaf17cebe) with a [GitHub mirror](https://github.com/outsmartchad/beyblade-x-open-3d/tree/4d89a443f0f6b43e587a8341f4a82ef434ef4a10). No API key or account is needed.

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

Omit `ratchet` for an integrated part, such as `{"blade":"CX-11-01R","bit":"OP"}`. The optional `grams` object accepts any selected layer from 0.1 to 150 grams, for instance `"grams":{"blade":35.2}`. Supplied masses are included in the share URL. [How the estimates work](../studio).

| Tool | Inputs | Result |
| --- | --- | --- |
| `search_models` | Optional `query`, `category` (blade, ratchet, bit), `offset`, `limit` (1–50) | Matching slugs, names, codes, preview URLs and a pagination offset |
| `get_model` | `slug` | File URLs, byte counts, SHA-256 digests and license credit |
| `download_model` | `slug`, `format` (glb or usdz) | Verified local path, checksum and attribution |
| `build_combo` | `blade`, `bit`, `ratchet` where needed, optional `grams` | Studio URL, layers, estimates, sources, credit and notes |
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

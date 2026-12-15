# Combo Studio engine

[Open the builder](https://321goshoot.app/3d/studio/) · [Download the data](https://huggingface.co/datasets/Vincentso/beyblade-x-open-3d) · [Ask an agent](../mcp) · [Suggest a correction](../CONTRIBUTING.md)

[The manifest](../manifest.json) lists the public meshes. Join each record to [parts.json](parts.json) by slug. The dataset calls this index `assembly.json`. Keep the two files from the same release. The browser and local MCP server use the same [placement](assembly.ts) and [GLB packing](glb.ts) functions.

## Assemble in TypeScript

The following example runs in a TypeScript project with JSON imports enabled. Supply the files from this folder and the repository manifest.

```ts
import { assemble, defaults, type Part } from "./assembly.ts"
import { packGLB } from "./glb.ts"
import manifest from "../manifest.json" with { type: "json" }
import fit from "./parts.json" with { type: "json" }

function part(slug: string): Part {
  const row = manifest.assets.find(item => item.slug === slug)
  if (!row || !Object.hasOwn(fit, slug)) throw Error("Unknown part")
  return {
    ...row,
    category: row.category === "blade-clean" ? "blade" : row.category as Part["category"],
    fit: fit[slug as keyof typeof fit] as Part["fit"],
  }
}

const combo = assemble({
  blade: part(defaults.blade),
  ratchet: part(defaults.ratchet),
  bit: part(defaults.bit),
})
console.log(combo.preview, combo.layers, combo.heightMm, combo.weightG)

function exportCombo(verifiedFiles: Map<string, Uint8Array>) {
  return packGLB(combo, combo.layers.map(layer => {
    const bytes = verifiedFiles.get(layer.slug)
    if (!bytes) throw Error("Missing GLB")
    return bytes
  }))
}
```

Before packing, check each GLB against its manifest size and SHA-256. See [the downloader](../mcp/catalog.mjs). The packer accepts this collection's static, self-contained GLBs. It preserves the component mesh data and materials, updates the buffer and index references, and adds a root node per layer. GLB positions use meters. The assembly and attribution are recorded in `asset.extras`.

## Interpret a preview

- The bit tip sits at zero. The bit shoulder sets the mount. The engine aligns the remaining layers along Y with small overlaps at the seats. The assembled height, width and balance point are in millimeters. Offset and spin are visual approximations.
- An integrated blade or bit replaces the separate ratchet. Omit that layer and its mass. The engine rejects two integrated parts in the same build. See the manufacturer's [integrated blade guide](https://beyblade.takaratomy.co.jp/beyblade-x/help/noratchet/) and [Trans product page](https://beyblade.takaratomy.co.jp/beyblade-x/lineup/cx07.html).
- A layer's `source` identifies a linked part reference (`part`), a related blade family (`family`), a category fallback (`median`) or your own measurement (`user`). An integrated part using the fallback includes the ratchet median. Pass a second argument such as `{ blade: 35.2, bit: 2.1 }` to `assemble` to override selected masses in grams.
- Vertical balance uses the mass-weighted mean of the aligned surface centroids. Real density, internal structure, clearances and manufacturing tolerances vary. Treat these figures as display estimates. No collision, performance or tournament checks are performed.
- A share link records the selected slugs and any custom masses. It opens the current Studio catalog. Keep the actual GLB and its SHA-256 when you need an exact record of a build.

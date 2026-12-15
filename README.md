# Beyblade X Open 3D

Clean-room parametric CAD and zero-photo-shoot multi-layer Vector-CAD 3D geometry for **Beyblade X** parts — exporting paired **glTF 2.0 (`.glb`)** and **Apple ARKit-validated `.usdz`** models in real physical millimeter scale (`Y-up`, meters).

Built to power the 3D encyclopedia in **[321GoShoot](https://321goshoot.app/)** (35,000+ players across iOS & Android) and open-sourced for hardware hackers, stadium physicists, mobile devs, and Beyblade X community tools.

---

## What's Inside (100 Clean-Room 3D Parts = 200 `.glb` + `.usdz` Files)

| Layer | Coverage | Method | License |
|---|---|---|---|
| **`models/ratchets/`** | **38 Ratchets** (`0-60` through `M-85`) | Parametric Blender CAD (`generators/tier1_parametric.py`) | CC-BY-4.0 |
| **`models/bits/`** | **56 Bits** (`A` through `Z`, incl. `DB`, `E`, `H`, `MN`, `Q`, `GU`, `GR`, `OP`, `TR`) | Parametric Blender CAD (`generators/tier1_parametric.py`) | CC-BY-4.0 |
| **`models/blades-clean/`** | **6 Flagship Blade Chassis** (`BX-01`, `BX-02`, `BX-03`, `UX-01`, `UX-02`, `CX-01`) | Multi-Layer Vector-CAD (`generators/tier2_vector_cad_blade.py`, neutral-emblem clean-room) | CC-BY-4.0 |
| **`generators/`** | Parametric CAD Ratchet/Bit builder + Automated Multi-Layer Vector-CAD Blade builder | Python + Blender `bmesh` + SciPy | MIT |
| **`pipeline/`** | Optional NVIDIA DGX Spark (GB10) TRELLIS.2 INT8 + Blender hybrid CAD scripts | Python + ComfyUI + Docker | MIT |
| **`viewer/`** | Standalone interactive 3D part browser + iOS AR Quick Look | `<model-viewer>` + `manifest.json` | MIT |
| **`scripts/validate.py`** | glTF 2.0 + Apple ARKit `usdchecker` + clean-room (`0` images) hygiene validator | Python 3 (stdlib only) | MIT |

> **Clean-Room IP Policy**
> All 100 models (200 `.glb` + `.usdz` files) in `models/` are strictly clean-room geometry: procedural CAD Ratchets/Bits and untextured neutral-emblem Blade chassis (`0` embedded images, verified automatically by `scripts/validate.py`). Zero third-party artwork, Gear Chip illustrations, trademarks, or catalog photos are distributed here.

---

## Architecture: Zero-Photo-Shoot Precision CAD Pipeline

Single-view voxel AI generators (e.g., 32³ latent diffusion) tend to turn precision die-cast metal tops into lumpy, organic blobs. Instead, this repo uses **hard-surface multi-part CAD** throughout:

```text
  Tier 1 — Parametric CAD Ratchets & Bits (3.2s total for all 94 models)
  ┌─────────────────────────────────────────────────────────────────────┐
  │  • 38 Ratchets: 0..9 beveled lobes, 50..85 height, POM collar,      │
  │    recessed stainless steel fasteners (3,872 tris · 109 KB GLB)     │
  │  • 56 Bits: 10/12/16-tooth involute Xtreme Dash pinion gear +       │
  │    24 distinct tip profiles (1,704–3,944 tris · 54–103 KB GLB)      │
  │  • 94/94 Apple `usdchecker --arkit` PASS                            │
  └─────────────────────────────────────────────────────────────────────┘

  Tier 2 — Automated Multi-Layer Vector-CAD Blades (~5s per blade)
  ┌─────────────────────────────────────────────────────────────────────┐
  │  Single top-down PNG -> 4x Lanczos supersample ->                   │
  │    • Automatic rotational symmetry detection (2/3/4/5/6-fold vs 1)  │
  │    • Ramer-Douglas-Peucker machined facet contour simplification    │
  │    • Blade-specific inward cast-metal bridges (down to 11.2 mm)     │
  │    • Connected-component translucent resin armor panel tracing      │
  │    • Engineered underside: bayonet lock walls + 3 real Y-drive      │
  │      tri-wing stainless steel screws (+ CX Assist Blade ring)       │
  │    • ~57k–61k tris · ~1.7 MB GLB · 100% ARKit `usdchecker` PASS     │
  └─────────────────────────────────────────────────────────────────────┘
```

The repository also retains our NVIDIA DGX Spark (GB10, 128 GB unified memory) TRELLIS.2 INT8 batch runner under `pipeline/spark_trellis_batch.py` and hybrid CAD post-processor under `pipeline/postprocess_blade.py` for experimental multi-view neural reconstruction workflows.

---

## Quick Start

### 1. Browse All 100 Clean-Room 3D Parts Locally

```bash
python3 -m http.server 8080
# Open http://localhost:8080/viewer/
```

### 2. Validate All 100 GLB + USDZ Pairs (glTF 2.0 + Clean-Room + ARKit)

```bash
python3 scripts/validate.py
# Validated 100 GLB+USDZ pairs (634,494 total tris) | usdchecker=ON | failures=0
```

### 3. Regenerate All 94 Parametric Ratchets & Bits from Scratch

Requires Blender 4.2+ / 5.x:

```bash
blender -b --factory-startup -P generators/tier1_parametric.py -- \
  --out ./out_tier1 --mode all
```

### 4. Generate a Clean-Room Vector-CAD Blade from Any Top-Down PNG

Requires Blender 4.2+ / 5.x and Python `numpy`, `Pillow`, `scipy`:

```bash
blender -b --factory-startup --python-exit-code 1 \
  -P generators/tier2_vector_cad_blade.py -- \
  --ref-png ./my-blade-top.png \
  --slug my-blade --series BX \
  --out-dir ./out_prod --clean-dir ./out_clean --qa-png ./qa.png
```

---

## Related Open-Source Beyblade X Projects

- **[321GoShoot](https://321goshoot.app/)** — Beyblade X companion app (35,000+ players, iOS & Android)
- **[beyblade-x-open-dataset](https://github.com/outsmartchad/beyblade-x-open-dataset)** — Structured open Beyblade X parts dataset (`BX / UX / CX`)
- **[beypass-ble-sdk](https://github.com/outsmartchad/beypass-ble-sdk)** — Swift & Kotlin SDK for Beybattle Pass BLE launcher telemetry
- **[open-beybattle-pass](https://github.com/outsmartchad/open-beybattle-pass)** — Rust reverse-engineering toolkit for the Beybattle Pass BLE protocol

---

## License

- **Code, CAD generators, pipeline scripts, and viewer**: [MIT License](./LICENSE)
- **Clean-room 3D geometry under `models/`**: [CC-BY-4.0](./LICENSE-ASSETS)

*Beyblade and Beyblade X are trademarks of TAKARA TOMY / Hasbro. Independent open-source engineering project.*

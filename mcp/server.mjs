import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { details, download, search } from "./catalog.mjs";
import { buildCombo, downloadCombo } from "./combo.mjs";
import { allLayers } from "../studio/assembly.ts";
import { categories } from "../equipment/catalog/search.mjs";
import {
  getEquipment,
  searchEquipment,
  downloadEquipment,
  simulateSpin,
} from "./equipment.mjs";

const server = new McpServer(
  { name: "321goshoot-3d", version: "1.3.0" },
  {
    instructions:
      "Use search_models for parts and search_equipment for stadiums, launchers and accessories. simulate_spin runs an offline, uncalibrated contact model. Multiple variants may share a product code. Use an exact slug when inspecting or downloading. Download only when requested. Include CC BY 4.0 credit when sharing.",
  },
);

const readOnly = {
  readOnlyHint: true,
  destructiveHint: false,
  idempotentHint: true,
  openWorldHint: false,
};
const slug = z
  .string()
  .min(1)
  .max(160)
  .regex(/^[a-z0-9][a-z0-9-]*$/)
  .describe("Exact slug returned by search_models");
const result = (value) => ({
  content: [{ type: "text", text: JSON.stringify(value) }],
  structuredContent: value,
});

server.registerTool(
  "search_models",
  {
    title: "Search 321GoShoot models",
    description:
      "Search the local index of free downloadable models by name, code or slug. Try 1-60, BX-50, G1754 or CX-13. Filter by layer for CX and CX Expand. Matching release codes also return their stock parts. Returns all matching variants with pagination. Omit the query to browse.",
    inputSchema: {
      query: z.string().max(160).optional(),
      category: z.enum(allLayers).optional(),
      limit: z.number().int().min(1).max(50).optional(),
      offset: z.number().int().min(0).max(100000).optional(),
    },
    annotations: readOnly,
  },
  (args) => result(search(args)),
);

server.registerTool(
  "get_model",
  {
    title: "Get model links and attribution",
    description:
      "Return a model's preview, GLB and USDZ download links, SHA-256 digests, sizes and credit without downloading anything.",
    inputSchema: { slug },
    annotations: readOnly,
  },
  ({ slug }) => result(details(slug)),
);

server.registerTool(
  "download_model",
  {
    title: "Download a verified 3D model",
    description:
      "Save one verified, texture-free GLB or USDZ to the local 321GoShoot downloads folder. An existing different file will never be replaced. Returns the path, checksum and attribution.",
    inputSchema: { slug, format: z.enum(["glb", "usdz"]) },
    annotations: {
      readOnlyHint: false,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: true,
    },
  },
  async ({ slug, format }, { signal }) =>
    result(await download(slug, format, signal)),
);

const part = z
  .string()
  .trim()
  .min(1)
  .max(160)
  .regex(/^[\p{L}\p{N}\p{Pd} ·.()&+_\/]+$/u);
const mass = z.number().min(0.1).max(150).optional();
const comboInputs = {
  stock: part
    .optional()
    .describe(
      "Load a complete catalog combination by code, e.g. CX-13 or G2750. Use alone or with grams. Omit individual layers.",
    ),
  blade: part
    .optional()
    .describe(
      "Complete blade, e.g. Wizard Rod (defaults to BX-35-04). Omit when assembling CX modules.",
    ),
  lockChip: part
    .optional()
    .describe(
      "CX lock chip, e.g. lock-cx-01-dran. Required for modular builds.",
    ),
  mainBlade: part
    .optional()
    .describe(
      "CX main blade, e.g. main-cx-01-brave. Do not add overBlade or metalBlade.",
    ),
  overBlade: part
    .optional()
    .describe(
      "CX Expand over blade, e.g. over-cx-13-b. Requires metalBlade instead of mainBlade.",
    ),
  metalBlade: part
    .optional()
    .describe(
      "CX Expand metal blade, e.g. metal-cx-13-blitz. Requires overBlade.",
    ),
  assistBlade: part
    .optional()
    .describe(
      "CX assist blade, e.g. assist-cx-01-s. Required for modular builds.",
    ),
  ratchet: part
    .optional()
    .describe(
      "A ratchet slug or code like 9-60. Omit for integrated blades and bits.",
    ),
  bit: part
    .optional()
    .describe(
      "Required unless using stock. Bit slug, name or code like Ball or B.",
    ),
  grams: z
    .strictObject(Object.fromEntries(allLayers.map((key) => [key, mass])))
    .optional()
    .describe("Optional measured masses in grams. Omit unknown values."),
};
server.registerTool(
  "build_combo",
  {
    title: "Preview a 321GoShoot combo",
    description:
      "Build a shareable Combo Studio link offline and return aligned layers, approximate dimensions, mass sources and estimated center of mass. No file is saved. Use exact slugs to choose variants. Use blade or lockChip + (mainBlade or overBlade + metalBlade) + assistBlade. Add a ratchet unless integrated, and one bit.",
    inputSchema: comboInputs,
    annotations: readOnly,
  },
  (args) => result(buildCombo(args)),
);
server.registerTool(
  "download_combo",
  {
    title: "Download a complete combo GLB",
    description:
      "When explicitly requested, fetch verified neutral parts, assemble one GLB with separate named groups and return its saved path, preview URL, digest and credit. No existing file is overwritten.",
    inputSchema: comboInputs,
    annotations: {
      readOnlyHint: false,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: true,
    },
  },
  async (args, { signal }) => result(await downloadCombo(args, signal)),
);

const gearSlug = slug.describe("Exact slug from search_equipment");
server.registerTool(
  "search_equipment",
  {
    title: "Find equipment and stadiums",
    description:
      "Search free equipment by product code, slug, name, color or keyword. Try BX-10, BX-46, G2951, 戰鬥盤 or Bey Battle Pass. A set can include several items.",
    inputSchema: {
      query: z.string().max(160).optional(),
      category: z.enum(categories).optional(),
      limit: z.number().int().min(1).max(50).optional(),
      offset: z.number().int().min(0).max(100000).optional(),
    },
    annotations: readOnly,
  },
  (args) => result(searchEquipment(args)),
);
server.registerTool(
  "get_equipment",
  {
    title: "Inspect equipment and court files",
    description:
      "Show approximate size, references, GLB, USDZ, and stadium court JSON links with checksums and reuse credit. No download.",
    inputSchema: { slug: gearSlug },
    annotations: readOnly,
  },
  ({ slug }) => result(getEquipment(slug)),
);
server.registerTool(
  "download_equipment",
  {
    title: "Save a verified equipment model or court",
    description:
      "When requested, save a GLB, USDZ or stadium contact profile (format court for JSON). Verifies the digest and never replaces a different file.",
    inputSchema: { slug: gearSlug, format: z.enum(["glb", "usdz", "court"]) },
    annotations: {
      readOnlyHint: false,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: true,
    },
  },
  async ({ slug, format }, { signal }) =>
    result(await downloadEquipment(slug, format, signal)),
);
server.registerTool(
  "simulate_spin",
  {
    title: "Run a local stadium contact simulation",
    description:
      "Try a combo on a stadium at 960 Hz offline. Returns tip positions, spin rates and contact counts. Defaults to Wizard Rod 9-60 Ball on BX-10. Uncalibrated estimates for development only.",
    inputSchema: {
      stadium: gearSlug
        .optional()
        .describe("A stadium slug such as bx-32-wide"),
      combo: z
        .strictObject(comboInputs)
        .optional()
        .describe("One build_combo input, such as a stock CX-13."),
      second: z
        .strictObject(comboInputs)
        .optional()
        .describe(
          "Optional second build for top-to-top contacts. It launches from the opposite side.",
        ),
      aim: z
        .enum(["bank", "inside", "drop"])
        .optional()
        .describe(
          "Release towards the outer bank, towards the centre, or with zero sideways velocity. Defaults to inside for Double and folding, bank elsewhere.",
        ),
      seconds: z.number().int().min(1).max(15).optional(),
      launchRpm: z.number().min(100).max(18000).optional(),
      tilt: z
        .number()
        .min(-30)
        .max(30)
        .optional()
        .describe("Initial tilt in degrees"),
    },
    annotations: readOnly,
  },
  (args) => result(simulateSpin(args)),
);

await server.connect(new StdioServerTransport());

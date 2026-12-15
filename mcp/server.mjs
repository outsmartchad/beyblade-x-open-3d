import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { details, download, search } from "./catalog.mjs";

const server = new McpServer({ name: "321goshoot-3d", version: "1.0.0" }, {
  instructions: "Find open 321GoShoot geometry with search_models. Multiple variants may share a product code. Use an exact slug when inspecting or downloading. Download only when requested. Include CC BY 4.0 credit when sharing.",
});

const readOnly = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };
const slug = z.string().min(1).max(160).regex(/^[a-z0-9][a-z0-9-]*$/).describe("Exact slug returned by search_models");
const result = value => ({
  content: [{ type: "text", text: JSON.stringify(value) }],
  structuredContent: value,
});

server.registerTool("search_models", {
  title: "Search 321GoShoot models",
  description: "Search the local index of free downloadable models by name, code or slug. Try 1-60, BX-50 or Ghost Circle. Returns all matching variants with pagination. Omit the query to browse.",
  inputSchema: {
    query: z.string().max(160).optional(),
    category: z.enum(["blade", "ratchet", "bit"]).optional(),
    limit: z.number().int().min(1).max(50).optional(),
    offset: z.number().int().min(0).max(100000).optional(),
  },
  annotations: readOnly,
}, args => result(search(args)));

server.registerTool("get_model", {
  title: "Get model links and attribution",
  description: "Return a model's preview, GLB and USDZ download links, SHA-256 digests, sizes and credit without downloading anything.",
  inputSchema: { slug },
  annotations: readOnly,
}, ({ slug }) => result(details(slug)));

server.registerTool("download_model", {
  title: "Download a verified 3D model",
  description: "Save one verified, texture-free GLB or USDZ to the local 321GoShoot downloads folder. An existing different file will never be replaced. Returns the path, checksum and attribution.",
  inputSchema: { slug, format: z.enum(["glb", "usdz"]) },
  annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: true },
}, async ({ slug, format }, { signal }) => result(await download(slug, format, signal)));

await server.connect(new StdioServerTransport());

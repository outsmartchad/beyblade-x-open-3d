/** 321GoShoot • all dimensions in millimeters, masses in grams. Positive Y points up. */
export const moduleLayers = [
  "lockChip",
  "mainBlade",
  "overBlade",
  "metalBlade",
  "assistBlade",
] as const;
export const allLayers = ["blade", ...moduleLayers, "ratchet", "bit"] as const;
export type Layer = (typeof allLayers)[number];
export type Mode = "classic" | "cx" | "expand";
export const layouts: Record<Mode, readonly Layer[]> = {
  classic: ["blade", "ratchet", "bit"],
  cx: ["lockChip", "mainBlade", "assistBlade", "ratchet", "bit"],
  expand: [
    "lockChip",
    "overBlade",
    "metalBlade",
    "assistBlade",
    "ratchet",
    "bit",
  ],
};
export type Fit = {
  minY: number;
  maxY: number;
  radius: number;
  surfaceY: number;
  grams: number;
  source: "part" | "family" | "median";
  left?: boolean;
  integrated?: boolean;
  seatY?: number;
  /** Translation from the exported bounding-box center to the common assembly frame, in mm. */
  datum?: [number, number, number];
  /** The two underlying parts for a preassembled CX Expand main blade. */
  split?: [string, string];
};
export type Part = {
  category: Layer;
  name: string;
  code: string;
  slug: string;
  fit: Fit;
  triangles: number;
  variant?: string;
  aliases?: string[];
};
export type Selection<P extends Part = Part> = { bit: P } & Partial<
  Record<Layer, P>
>;
export type Masses = Partial<Record<Layer, number>>;
export type Placement = {
  category: Layer;
  slug: string;
  code: string;
  name: string;
  y: number;
  x?: number;
  z?: number;
  grams: number;
  source: Fit["source"] | "user";
  triangles: number;
};
export type Assembly = {
  label: string;
  preview: string;
  file: string;
  layers: Placement[];
  integrated: Layer | null;
  spin: "left" | "right";
  triangles: number;
  heightMm: number;
  widthMm: number;
  weightG: number;
  centerAboveTipMm: number;
};

export const defaults = {
  blade: "blade-bx-35-04-wizardrod-d4eee0-clean",
  ratchet: "ratchet-9-60",
  bit: "bit-b",
};
export const starters = {
  classic: defaults,
  cx: {
    lockChip: "lock-cx-01-dran",
    mainBlade: "main-cx-01-brave",
    assistBlade: "assist-cx-01-s",
    ratchet: "ratchet-6-60",
    bit: "bit-v",
  },
  expand: {
    lockChip: "lock-cx-13-bahamut",
    overBlade: "over-cx-13-b",
    metalBlade: "metal-cx-13-blitz",
    assistBlade: "assist-cx-13-k",
    ratchet: "ratchet-1-50",
    bit: "bit-i",
  },
} satisfies Record<Mode, Partial<Record<Layer, string>>>;
export function modeOf(parts: Partial<Record<Layer, unknown>>): Mode {
  if (parts.overBlade || parts.metalBlade) return "expand";
  return parts.lockChip || parts.mainBlade || parts.assistBlade
    ? "cx"
    : "classic";
}

export const studioURL = "https://321goshoot.app/3d/studio/";
const round = (v: number): number => Math.round(v * 1000) / 1000 + 0;

function placement(p: Part, y: number, masses: Masses): Placement {
  const { category, code, name, slug, fit, triangles } = p;
  const grams = masses[category] ?? fit.grams;
  if (!Number.isFinite(grams) || grams < 0.1 || grams > 150)
    throw Error("Mass must be 0.1–150 grams.");
  if (
    !Number.isFinite(y) ||
    !Number.isFinite(fit.surfaceY) ||
    fit.maxY <= fit.minY
  )
    throw Error("Invalid part geometry.");
  return {
    category,
    code,
    name,
    slug,
    triangles,
    y: round(y),
    ...(fit.datum ? { x: round(fit.datum[0]), z: round(fit.datum[2]) } : {}),
    grams: round(grams),
    source: masses[category] != null ? "user" : fit.source,
  };
}

function validate(parts: Selection, masses: Masses): Mode {
  const mode = modeOf(parts);
  const layout = layouts[mode];
  for (const key of allLayers) {
    const p = parts[key];
    if (!p && key !== "ratchet" && layout.includes(key))
      throw Error("Missing " + key + " for this build.");
    if (!p) continue;
    if (p.category !== key || !layout.includes(key))
      throw Error(
        "Choose a blade, or a CX stack with either mainBlade or overBlade and metalBlade.",
      );
    if (!/^[a-z0-9][a-z0-9-]{0,159}$/.test(p.slug))
      throw Error("Unexpected part identifier.");
    const { minY, maxY, radius, surfaceY, datum } = p.fit;
    if (
      ![minY, maxY, radius, surfaceY].every(Number.isFinite) ||
      surfaceY < minY ||
      surfaceY > maxY ||
      radius <= 0 ||
      (moduleLayers.some((k) => k === key) && !datum) ||
      (datum && (datum.length !== 3 || !datum.every(Number.isFinite)))
    )
      throw Error("Invalid part geometry.");
  }
  const { blade, bit, ratchet } = parts;
  if (blade?.fit.integrated && bit.fit.integrated)
    throw Error("Two integrated ratchets cannot be combined.");
  if (blade?.fit.integrated || bit.fit.integrated) {
    if (ratchet)
      throw Error("Omit the separate ratchet for an integrated part.");
  } else if (!ratchet) throw Error("This combination needs a ratchet.");
  for (const key of Object.keys(masses) as Layer[]) {
    if (!allLayers.includes(key) || !parts[key])
      throw Error("No separate " + key + " to weigh.");
  }
  return mode;
}

export function assemble(parts: Selection, masses: Masses = {}): Assembly {
  const mode = validate(parts, masses);
  const { blade, ratchet, bit } = parts;
  const b = blade?.fit,
    t = bit.fit,
    r = ratchet?.fit;
  const tipY = -t.minY;
  const shoulder = tipY + Number(t.seatY);
  const ratchetY = r ? shoulder - r.minY - 0.55 : 0;
  const mount = r ? ratchetY + r.maxY : shoulder;
  const layers: Placement[] = [];
  if (blade && b) {
    // Only the central stem extends through the shoulder on a conventional blade.
    const bladeY = Math.max(
      mount - b.minY - 0.75,
      tipY + t.maxY - b.maxY + 0.8,
    );
    layers.push(placement(blade, bladeY, masses));
  } else {
    // Concentric nested joints use the original common shaft and the bottom
    // of the assist carrier. Bounding boxes alone would leave the chip floating.
    for (const key of layouts[mode]) {
      if (key === "ratchet" || key === "bit") continue;
      const p = parts[key]!;
      layers.push(placement(p, mount - 0.38 + p.fit.datum![1], masses));
    }
  }
  if (ratchet) layers.push(placement(ratchet, ratchetY, masses));
  layers.push(placement(bit, tipY, masses));
  const weight = layers.reduce((sum, t) => sum + t.grams, 0);
  const moment = layers.reduce(
    (sum, t) => sum + t.grams * (t.y + parts[t.category]!.fit.surfaceY),
    0,
  );
  const heightMm = round(
    Math.max(...layers.map((p) => p.y + parts[p.category]!.fit.maxY)),
  );
  const params = new URLSearchParams();
  for (const layer of layers) params.set(layer.category, layer.slug);
  for (const layer of layers)
    if (layer.source === "user")
      params.set(layer.category + "G", String(layer.grams));
  const file = layers.map((x) => x.slug).join("__");
  if (file.length > 215) throw Error("Unexpected part identifier.");
  function short(p?: Part): string {
    return p?.name.match(/\(([A-Z]+)\)$/)?.[1] ?? p?.name ?? "";
  }
  const top =
    blade?.name ??
    [
      parts.lockChip!.name,
      parts.mainBlade?.name ?? parts.metalBlade!.name,
      short(parts.overBlade) + short(parts.assistBlade),
    ].join(" ");
  const label = [top, ratchet?.code, bit.name === "Bit" ? bit.code : bit.name]
    .filter(Boolean)
    .join(" · ");
  return {
    label,
    preview: studioURL + "?" + params,
    file,
    layers,
    integrated: b?.integrated ? "blade" : t.integrated ? "bit" : null,
    spin: b?.left ? "left" : "right",
    triangles: layers.reduce((sum, t) => sum + t.triangles, 0),
    heightMm,
    widthMm: round(
      2 * Math.max(...layers.map((l) => parts[l.category]!.fit.radius)),
    ),
    weightG: round(weight),
    centerAboveTipMm: round(moment / weight),
  };
}

/** 321GoShoot • all dimensions in millimeters, masses in grams. Positive Y points up. */
export type Layer = "blade" | "ratchet" | "bit";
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
export type Selection = { blade: Part; ratchet?: Part; bit: Part };
export type Masses = Partial<Record<Layer, number>>;
export type Placement = {
  category: Layer;
  slug: string;
  code: string;
  name: string;
  y: number;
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
export const studioURL = "https://321goshoot.app/3d/studio/";
const round = (v: number): number => Math.round(v * 1000) / 1000;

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
    grams: round(grams),
    source: masses[category] != null ? "user" : fit.source,
  };
}

function validate({ blade, ratchet, bit }: Selection): void {
  if (
    blade?.category !== "blade" ||
    bit?.category !== "bit" ||
    (ratchet && ratchet.category !== "ratchet")
  )
    throw Error("Choose one part of each indicated category.");
  if (blade.fit.integrated && bit.fit.integrated)
    throw Error("Two integrated ratchets cannot be combined.");
  if ((blade.fit.integrated || bit.fit.integrated) && ratchet)
    throw Error("Omit the separate ratchet for an integrated part.");
  if (!blade.fit.integrated && !bit.fit.integrated && !ratchet)
    throw Error("This combination needs a ratchet.");
}

export function assemble(parts: Selection, masses: Masses = {}): Assembly {
  validate(parts);
  const { blade, ratchet, bit } = parts;
  if (!ratchet && masses.ratchet != null)
    throw Error("No separate ratchet to weigh.");
  const b = blade.fit,
    t = bit.fit,
    r = ratchet?.fit;
  // The origin is the tip. Only the central stem extends through the shoulder,
  // so mounting by the entire bit's bounding box would leave a large gap.
  const tipY = -t.minY;
  const shoulder = tipY + Number(t.seatY);
  const ratchetY = r ? shoulder - r.minY - 0.55 : 0;
  const mount = r ? ratchetY + r.maxY : shoulder;
  const bladeY = Math.max(mount - b.minY - 0.75, tipY + t.maxY - b.maxY + 0.8);
  const layers = [placement(blade, bladeY, masses)];
  if (ratchet) layers.push(placement(ratchet, ratchetY, masses));
  layers.push(placement(bit, tipY, masses));
  const weight = layers.reduce((sum, t) => sum + t.grams, 0);
  const moment = layers.reduce(
    (sum, t) => sum + t.grams * (t.y + parts[t.category]!.fit.surfaceY),
    0,
  );
  const heightMm = round(bladeY + b.maxY);
  const params = new URLSearchParams();
  for (const layer of layers) params.set(layer.category, layer.slug);
  for (const layer of layers)
    if (layer.source === "user")
      params.set(layer.category + "G", String(layer.grams));
  const file = layers.map((x) => x.slug).join("__");
  if (!/^[a-z0-9_-]{3,215}$/.test(file))
    throw Error("Unexpected part identifier.");
  const label = [
    blade.name,
    ratchet?.code,
    bit.name === "Bit" ? bit.code : bit.name,
  ]
    .filter(Boolean)
    .join(" · ");
  return {
    label,
    preview: studioURL + "?" + params,
    file,
    layers,
    integrated: b.integrated ? "blade" : t.integrated ? "bit" : null,
    spin: b.left ? "left" : "right",
    triangles: layers.reduce((sum, t) => sum + t.triangles, 0),
    heightMm,
    widthMm: round(2 * Math.max(b.radius, r?.radius ?? 0, t.radius)),
    weightG: round(weight),
    centerAboveTipMm: round(moment / weight),
  };
}

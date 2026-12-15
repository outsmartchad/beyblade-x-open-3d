/** Convert a verified Studio assembly to an approximate symmetric collision
 * envelope. Masses and center come from Studio. Gear and tip contact params
 * are editable starting points; the mesh itself stays in its tip frame.
 */
export function shapeFromAssembly(combo, fits) {
  const bit = combo.layers.find((l) => l.category === "bit");
  const part = fits[bit.slug];
  const layers = combo.layers.filter(
    (l) => l.category !== "ratchet" && l.category !== "bit",
  );
  const lo = Math.min(...layers.map((l) => l.y + fits[l.slug].minY));
  const hi = Math.max(...layers.map((l) => l.y + fits[l.slug].maxY));
  const shell = layers.reduce((a, b) =>
    fits[a.slug].radius >= fits[b.slug].radius ? a : b,
  );
  const radius = fits[shell.slug].radius;
  const height = combo.heightMm;
  const mass = combo.weightG;
  const center = combo.centerAboveTipMm;
  const code = bit.slug.slice(4);
  const tipType = /^(b|db|fb|gb|o|lo|orb|wb)$/.test(code)
    ? "round"
    : /^(n|hn|gn|un|mn|s|bs)$/.test(code)
      ? "point"
      : "flat";
  const [tip, friction] = {
    round: [1.85, 0.105],
    point: [0.72, 0.083],
    flat: [2.55, 0.215],
  }[tipType];
  return {
    mass,
    radius,
    height,
    center,
    bladeY: Math.max(lo, Math.min(hi, shell.y + fits[shell.slug].surfaceY)),
    bladeFloor: lo,
    gear: Math.min(8, part.radius),
    gearY: Math.min(7.5, height * 0.28),
    tip,
    friction,
    spin: combo.spin,
  };
}

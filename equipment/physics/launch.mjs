/** Reproducible initial conditions for the viewer and agent.
 * Linear velocity in mm/s. Mirror the opposing lane about the origin.
 * No further inputs are applied after the release. */
export function defaultAim(layout) {
  return layout === "double" || layout === "folding" ? "inside" : "bank";
}
export function launchOptions(
  rpm = 4800,
  tilt = 3,
  opposite = false,
  aim = "bank",
) {
  const side = opposite ? -1 : 1;
  const velocity = { bank: [-440, -810], inside: [150, 220], drop: [0, 0] };
  if (!Object.hasOwn(velocity, aim))
    throw Error("Choose bank, inside or drop.");
  const [vx, vz] = velocity[aim];
  return {
    x: -48 * side,
    z: 0,
    drop: 14,
    vx: vx * side,
    vz: vz * side,
    rpm,
    tilt: tilt * side,
  };
}

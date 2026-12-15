/**
 * Deterministic symmetric-top contact experiment. Units are grams, mm and
 * seconds. Inputs are approximate and intentionally replaceable. No recorded
 * path, animation clip, or scripted speed boost is used.
 */
import { Court } from "./court.mjs";
export { Court };
export const STEP = 1 / 960;
const TAU = 2 * Math.PI,
  UP = [0, 1, 0];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0],
];
const norm = (a) => Math.sqrt(dot(a, a));
const unit = (a) => mul(a, 1 / (norm(a) || 1));
const project = (a, n) => sub(a, mul(n, dot(a, n)));
const rotate = (v, n, t) =>
  add(
    add(mul(v, Math.cos(t)), mul(cross(n, v), Math.sin(t))),
    mul(n, dot(v, n) * (1 - Math.cos(t))),
  );
const rpmFactor = 60 / TAU;
const finite = (n, lo, hi) => Number.isFinite(n) && n >= lo && n <= hi;

export const DEFAULT_TOP = Object.freeze({
  mass: 42,
  radius: 25.5,
  height: 31,
  center: 22,
  bladeY: 26,
  bladeFloor: 21,
  gear: 7,
  gearY: 7.4,
  tip: 1.7,
  friction: 0.14,
  spin: "right",
});

/** Estimate the transverse and axial moments about the combination's mass
 * center. The top is held at the supplied bit coordinates only at t=0. */
export function launch(court, shape = {}, options = {}) {
  const spec = { ...DEFAULT_TOP, ...shape };
  const {
    mass,
    radius,
    height,
    center,
    gear,
    tip,
    spin,
    bladeY,
    bladeFloor,
    gearY,
    friction,
  } = spec;
  const {
    x = -65,
    z = 0,
    drop = 14,
    rpm = 4800,
    vx = 120,
    vz = 920,
    tilt = 3,
    heading = 0,
  } = options;
  if (
    !finite(mass, 1, 500) ||
    !finite(radius, 4, 50) ||
    !finite(center, 1, height) ||
    !finite(height, 5, 100) ||
    !finite(gear, 1, 20) ||
    !finite(tip, 0.05, 10) ||
    !finite(gearY, 0, height) ||
    !finite(bladeY, 0, height) ||
    !finite(bladeFloor, 0, bladeY) ||
    !finite(friction, 0, 1) ||
    !["left", "right"].includes(spin) ||
    !finite(rpm, 0, 18000) ||
    !finite(tilt, -45, 45) ||
    ![heading, x, z, vx, vz].every(Number.isFinite) ||
    !finite(drop, 0, 500) ||
    Math.hypot(vx, vz) > 6000 ||
    court.sample(x, z).q >= 1
  )
    throw Error("Invalid top or launch outside the dish.");
  const I = mass * radius * radius * 0.53;
  const J = I * 0.5 + mass * height * height * 0.043;
  const axis = rotate(
    UP,
    [Math.sin(heading), 0, -Math.cos(heading)],
    (tilt * TAU) / 360,
  );
  const mark = unit(project([1, 0, 0], axis));
  const pos = add([x, court.sample(x, z).height + drop, z], mul(axis, center));
  const angular = mul(
    axis,
    ((I * rpm) / rpmFactor) * (spin === "left" ? 1 : -1),
  );
  return {
    spec,
    I,
    J,
    pos,
    axis,
    mark,
    angular,
    velocity: [vx, 0, vz],
    time: 0,
    state: "spinning",
    turns: 0,
    contact: false,
    events: { landings: 0, rails: 0, walls: 0, hits: 0, lid: 0 },
    lastRail: -1,
    lastWall: -1,
    lastHit: -1,
    slow: 0,
  };
}

export function rpm(b) {
  return (dot(b.angular, b.axis) * rpmFactor) / b.I;
}
export function tip(b) {
  return sub(b.pos, mul(b.axis, b.spec.center));
}
export function pose(b) {
  return { x: b.mark, y: b.axis, z: cross(b.mark, b.axis), position: tip(b) };
}
export function energy(b, g = 9810) {
  return (
    b.spec.mass * (dot(b.velocity, b.velocity) * 0.5 + g * b.pos[1]) +
    dot(b.angular, omega(b, b.angular)) * 0.5
  );
}
function omega(b, L) {
  // Inverse tensor in world space, exploiting the symmetry about b.axis.
  return add(
    mul(L, 1 / b.J),
    mul(b.axis, dot(L, b.axis) * (1 / b.I - 1 / b.J)),
  );
}
function velocityAt(b, r) {
  return add(b.velocity, cross(omega(b, b.angular), r));
}
function invMass(b, r, n) {
  const k = cross(r, n);
  return 1 / b.spec.mass + dot(k, omega(b, k));
}
function impulse(b, r, j) {
  b.velocity = add(b.velocity, mul(j, 1 / b.spec.mass));
  b.angular = add(b.angular, cross(r, j));
}
function freeStep(b, dt, env) {
  const speed = dot(b.angular, b.axis) / b.I;
  const axial = mul(b.axis, b.I * speed);
  // Quadratic air drag and sliding resistance at the tip. The limit tends
  // to zero at rest, so contact will not reverse a stopped top.
  const loss =
    env.drag * speed * Math.abs(speed) +
    (b.contact ? env.resistance * Math.tanh(speed / 5) : 0);
  b.angular = add(
    mul(sub(b.angular, axial), Math.exp(-env.wobble * dt)),
    mul(
      b.axis,
      b.I *
        (speed -
          Math.sign(loss) * Math.min(Math.abs(loss) * dt, Math.abs(speed))),
    ),
  );
  b.velocity[1] -= env.gravity * dt;
  b.pos = add(b.pos, mul(b.velocity, dt));
  // Exact free symmetric-top rotation over a substep. Integrating Euler
  // angles directly can pump energy into a rapidly spinning top.
  const l = norm(b.angular);
  if (l > 1e-12) {
    const k = mul(b.angular, 1 / l),
      phi = (l / b.J) * dt;
    const psi = dot(b.angular, b.axis) * (1 / b.I - 1 / b.J) * dt;
    b.mark = rotate(rotate(b.mark, b.axis, psi), k, phi);
    b.axis = unit(rotate(b.axis, k, phi));
    b.mark = unit(project(b.mark, b.axis));
    b.turns += ((dot(b.angular, b.axis) / b.I) * dt) / TAU;
  }
  b.time += dt;
}
function fixedContact(
  b,
  r,
  n,
  penetration,
  restitution,
  friction,
  direction = null,
) {
  if (penetration < 0) return false;
  b.pos = add(b.pos, mul(n, penetration));
  const vn = dot(velocityAt(b, r), n);
  if (vn >= 0) return false;
  const j = (-(1 + (vn < -145 ? restitution : 0)) * vn) / invMass(b, r, n);
  impulse(b, r, mul(n, j));
  const v = velocityAt(b, r);
  const t = direction || unit(project(v, n));
  const jt = -dot(v, t) / invMass(b, r, t);
  // A rack can exchange spin for translation only through a contact impulse.
  impulse(b, r, mul(t, Math.max(-j * friction, Math.min(j * friction, jt))));
  return true;
}

function bowl(b, court, env) {
  const s = b.spec;
  const ball = mul(b.axis, s.tip - s.center),
    p = add(b.pos, ball);
  const floor = court.sample(p[0], p[2]),
    n = floor.normal;
  const gap = (p[1] - floor.height) * n[1] - s.tip;
  const was = b.contact;
  b.contact = gap <= 0.02;
  if (gap <= 0) {
    if (!was) b.events.landings++;
    fixedContact(
      b,
      sub(ball, mul(n, s.tip)),
      n,
      -gap,
      env.bounce,
      s.friction * env.grip,
    );
  }
  // The lower edge of a conical bit and the blade skirt can also scrape
  // when tilted into the bank. Use the uphill point on each support disk.
  if (b.axis[1] < 0.94 || floor.q > 0.64) {
    for (const [height, radius] of [
      [s.gearY - 1.8, s.gear],
      [s.bladeFloor, s.radius],
    ]) {
      const r = mul(b.axis, height - s.center);
      let u = project(n, b.axis);
      if (dot(u, u) < 1e-12) continue;
      let arm = sub(r, mul(unit(u), radius));
      let v = add(b.pos, arm),
        f = court.sample(v[0], v[2]);
      u = project(f.normal, b.axis);
      if (dot(u, u) > 1e-12) {
        arm = sub(r, mul(unit(u), radius));
        v = add(b.pos, arm);
        f = court.sample(v[0], v[2]);
      }
      if (f.height > v[1])
        fixedContact(
          b,
          arm,
          f.normal,
          (f.height - v[1]) * f.normal[1],
          0.11,
          0.16 * env.grip,
        );
    }
  }
}
function count(b, k, field) {
  if (b.time - b[field] > 0.025) b.events[k]++;
  b[field] = b.time;
}
function boundaries(b, court, env) {
  const s = b.spec,
    c = court.data;
  const h = court.height;
  const gearArm = mul(b.axis, s.gearY - s.center);
  const g = add(b.pos, gearArm),
    rho = Math.hypot(g[0], g[2]);
  const near = rho > court.minTrack - s.gear - 1;
  if (near || c.secondaryRadius) {
    const boundaries = [];
    if (near && c.toothHeight)
      boundaries.push([court.boundary(g[0], g[2]), h + c.toothHeight]);
    if (
      c.secondaryRadius &&
      Math.abs(court.sample(g[0], g[2]).q - c.secondaryRadius) < 0.1
    ) {
      const k = c.secondaryRadius;
      const wall = court.boundary(g[0] / k, g[2] / k);
      wall.distance *= k;
      if (wall.distance < 0) {
        wall.distance *= -1;
        wall.normal = mul(wall.normal, -1);
      }
      wall.gate = "wall";
      boundaries.push([
        wall,
        court.sample(g[0], g[2]).height + c.secondaryHeight,
      ]);
    }
    for (const [wall, lip] of boundaries) {
      if (wall.gate !== "wall" || wall.distance > s.gear || g[1] - 3.6 > lip)
        continue;
      const n = wall.normal;
      const arm = sub(gearArm, mul(n, s.gear));
      if (
        fixedContact(
          b,
          arm,
          n,
          s.gear - wall.distance,
          env.rackBounce,
          env.rackGrip,
          cross(UP, n),
        )
      )
        count(b, "rails", "lastRail");
    }
  }
  const lid = c.cover;
  if (lid) {
    const head = mul(b.axis, s.height - s.center);
    const rim = add(head, mul(unit(project(UP, b.axis)), s.radius));
    const point = add(b.pos, rim);
    const [rx, rz] = lid.opening;
    const covered =
      Math.hypot(b.pos[0] / rx, (b.pos[2] - lid.centerZ) / rz) +
        s.radius / Math.max(rx, rz) >=
      1;
    if (covered && point[1] > lid.underside && b.pos[1] < lid.underside) {
      if (
        fixedContact(
          b,
          rim,
          [0, -1, 0],
          point[1] - lid.underside,
          0.24,
          0.045 * env.grip,
        )
      )
        b.events.lid++;
    }
  }
  const bladeArm = mul(b.axis, s.bladeY - s.center),
    p = add(b.pos, bladeArm);
  if (
    Math.hypot(p[0], p[2]) > court.minGuard - s.radius - 2 &&
    p[1] < (lid?.underside ?? h + c.guardHeight)
  ) {
    const wall = court.boundary(p[0], p[2], true);
    if (wall.gate === "wall" && wall.distance < s.radius) {
      const arm = sub(bladeArm, mul(wall.normal, s.radius));
      if (
        fixedContact(
          b,
          arm,
          wall.normal,
          s.radius - wall.distance,
          env.wallBounce,
          0.065 * env.grip,
        )
      )
        count(b, "walls", "lastWall");
    }
  }
  // Crossing the lip is the end of an observation. The visual pockets and
  // exterior walls beyond this plane are outside the playable surface.
  const t = tip(b);
  if (Math.hypot(t[0], t[2]) > court.minTrack - 1) {
    const out = court.boundary(t[0], t[2]);
    if (out.distance < 0 && out.gate !== "wall") b.state = out.gate;
    else if (out.distance < -c.guardOffset) b.state = "outside";
  }
}

function pair(a, b, env) {
  const ra = mul(a.axis, a.spec.bladeY - a.spec.center),
    rb = mul(b.axis, b.spec.bladeY - b.spec.center);
  const d = sub(add(a.pos, ra), add(b.pos, rb));
  if (Math.abs(d[1]) > 9) return;
  d[1] = 0;
  const dist = norm(d),
    overlap = a.spec.radius + b.spec.radius - dist;
  if (overlap <= 0) return;
  const n = dist > 1e-7 ? mul(d, 1 / dist) : [1, 0, 0];
  const u = a.spec.mass / (a.spec.mass + b.spec.mass);
  a.pos = add(a.pos, mul(n, overlap * (1 - u)));
  b.pos = sub(b.pos, mul(n, overlap * u));
  const r = sub(ra, mul(n, a.spec.radius)),
    s = add(rb, mul(n, b.spec.radius));
  const speed = (axis) => dot(sub(velocityAt(a, r), velocityAt(b, s)), axis);
  const mass = (axis) => 1 / (invMass(a, r, axis) + invMass(b, s, axis));
  const apply = (j) => {
    impulse(a, r, j);
    impulse(b, s, mul(j, -1));
  };
  const vn = speed(n);
  if (vn >= 0) return;
  const j = -(1 + env.hitBounce) * vn * mass(n);
  apply(mul(n, j));
  const t = cross(UP, n),
    max = j * env.hitGrip;
  apply(mul(t, Math.min(max, Math.max(-max, -speed(t) * mass(t)))));
  count(a, "hits", "lastHit");
  count(b, "hits", "lastHit");
}

export const SETTINGS = Object.freeze({
  gravity: 9810,
  drag: 0.000049,
  resistance: 5.1,
  wobble: 0.85,
  bounce: 0.16,
  grip: 1,
  wallBounce: 0.46,
  rackBounce: 0.29,
  rackGrip: 1.25,
  hitBounce: 0.62,
  hitGrip: 0.18,
});
export class World {
  constructor(data, parameters = {}) {
    this.court = data instanceof Court ? data : new Court(data);
    this.settings = { ...SETTINGS, ...parameters };
    for (const [key, value] of Object.entries(this.settings)) {
      if (
        !(key in SETTINGS) ||
        !finite(
          value,
          0,
          key === "gravity"
            ? 50000
            : key.toLowerCase().includes("bounce")
              ? 1
              : 100,
        )
      )
        throw Error("Invalid world parameter " + key);
    }
    this.bodies = [];
    this.ticks = 0;
  }
  launch(spec, options) {
    if (this.bodies.length >= 3) throw Error("At most three tops.");
    const b = launch(this.court, spec, options);
    this.bodies.push(b);
    return b;
  }
  step(steps = 1) {
    if (!Number.isInteger(steps) || steps < 0 || steps > 1e6)
      throw Error("Invalid step count.");
    const { bodies: bs, settings: p, court: c } = this;
    for (let k = 0; k < steps; k++) {
      this.ticks++;
      for (const b of bs) if (b.state === "spinning") freeStep(b, STEP, p);
      for (let i = 0; i < bs.length; i++)
        for (let j = i + 1; j < bs.length; j++)
          if (bs[i].state === "spinning" && bs[j].state === "spinning")
            pair(bs[i], bs[j], p);
      for (const b of bs)
        if (b.state === "spinning") {
          bowl(b, c, p);
          boundaries(b, c, p);
          if (b.state !== "spinning") continue;
          b.slow = Math.abs(rpm(b)) < 75 || b.axis[1] < 0.6 ? b.slow + STEP : 0;
          if (b.slow > 0.15) b.state = "stopped";
        }
    }
    return this;
  }
}

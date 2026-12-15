/**
 * Read the generator's radial mesh. All positions are Y-up mm as in the
 * glTF (which is in metres) multiplied by 1000. No fitted bowl parabola.
 */
const tau = 2 * Math.PI;
const angle = (x, z) => (Math.atan2(-z, x) + tau) % tau;
const clamp01 = (x) => Math.min(1, Math.max(0, x));

function plane(a, b, c) {
  const u = b[0] - a[0],
    v = b[2] - a[2],
    p = c[0] - a[0],
    q = c[2] - a[2];
  const det = u * q - p * v;
  if (Math.abs(det) < 1e-7) throw Error("Degenerate court face.");
  const dx = ((b[1] - a[1]) * q - (c[1] - a[1]) * v) / det;
  const dz = ((c[1] - a[1]) * u - (b[1] - a[1]) * p) / det;
  const m = Math.hypot(1, dx, dz);
  return {
    dx,
    dz,
    base: a[1] - a[0] * dx - a[2] * dz,
    normal: [-dx / m, 1 / m, -dz / m],
  };
}

function segments(line, gates) {
  return line.map(([x, z], i) => {
    const [x1, z1] = line[(i + 1) % line.length];
    const dx = x1 - x,
      dz = z1 - z,
      inv = 1 / (dx * dx + dz * dz);
    return {
      x,
      z,
      dx,
      dz,
      inv,
      gate: gates[i],
      inward: [dz * Math.sqrt(inv), 0, -dx * Math.sqrt(inv)],
    };
  });
}

/** Find the closest feature on a closed track. The cam is concave. A
 * closest-segment query avoids spurious infinite wall planes there. */
function closest(segments, x, z, inside) {
  let best = Infinity,
    seg,
    px,
    pz,
    idx;
  for (let i = 0; i < segments.length; i++) {
    const s = segments[i],
      u = x - s.x,
      v = z - s.z;
    const k = clamp01((u * s.dx + v * s.dz) * s.inv);
    const rx = u - k * s.dx,
      rz = v - k * s.dz;
    const dist = rx * rx + rz * rz;
    if (dist < best) {
      seg = s;
      best = dist;
      px = rx;
      pz = rz;
      idx = i;
    }
  }
  const dist = (inside ? 1 : -1) * Math.sqrt(best);
  const normal = best < 1e-12 ? seg.inward : [px / dist, 0, pz / dist];
  return { distance: dist, normal, gate: seg.gate, index: idx };
}

export class Court {
  constructor(data) {
    if (
      data.schema !== "321goshoot.court/1" ||
      data.units !== "mm" ||
      data.measured !== false
    )
      throw Error("Unsupported court data.");
    const { track, guard, gates, bias, profile } = data;
    const n = track.length;
    if (
      n < 12 ||
      n > 2048 ||
      profile.length < 2 ||
      profile.length > 256 ||
      [gates, guard, bias].some((a) => a.length !== n) ||
      gates.some((g) => !["wall", "over", "xtreme"].includes(g)) ||
      ![
        ...track.flat(),
        ...guard.flat(),
        ...bias,
        ...profile.flat(),
        data.toothHeight,
        data.guardHeight,
      ].every(Number.isFinite)
    )
      throw Error("Invalid court boundary.");
    this.data = data;
    this.height = profile.at(-1)[1];
    this.track = segments(track, gates);
    this.guard = segments(guard, gates);
    this.angles = track.map(([x, z]) => angle(x, z));
    this.minTrack = Math.min(...track.map((p) => Math.hypot(...p)));
    this.minGuard = Math.min(...guard.map((p) => Math.hypot(...p)));
    this.grid = track.map(([x, z], i) => {
      const j = (i + 1) % n,
        [u, v] = track[j];
      if (i && this.angles[i] <= this.angles[i - 1])
        throw Error("Unordered court sectors.");
      const point = (k, q, h) => [
        track[k][0] * q,
        h * (1 + bias[k] * (1 - q * q) ** 2),
        track[k][1] * q,
      ];
      let a = [0, 0, 0],
        b = a,
        q0 = 0;
      const bands = profile.map(([q, h]) => {
        if (q <= q0) throw Error("Invalid ring order.");
        const c = point(i, q, h),
          d = point(j, q, h);
        const pair = {
          first: plane(a, c, d),
          second: q0 ? plane(a, d, b) : null,
          q0,
          q,
        };
        a = c;
        b = d;
        q0 = q;
        return pair;
      });
      return { x, z, u, v, inv: 1 / (x * v - u * z), bands };
    });
    if (this.angles[0] !== 0 || profile.at(-1)[0] !== 1)
      throw Error("Invalid court origin.");
  }
  sample(x, z) {
    const t = angle(x, z);
    let lo = 0,
      hi = this.grid.length;
    while (hi - lo > 1) {
      const mid = (hi + lo) >> 1;
      if (this.angles[mid] > t) hi = mid;
      else lo = mid;
    }
    const s = this.grid[lo];
    const u = (x * s.v - z * s.u) * s.inv,
      v = (z * s.x - x * s.z) * s.inv;
    const q = u + v;
    if (q > 1) return { height: this.height, normal: [0, 1, 0], q, index: lo };
    const a = s.bands;
    let l = 0,
      r = a.length - 1;
    while (r > l) {
      const m = (l + r) >> 1;
      if (a[m].q >= q) r = m;
      else l = m + 1;
    }
    const { first, second, q0, q: q1 } = a[l];
    const p = !second || v * (q1 - q0) <= q1 * (q - q0) ? first : second;
    return {
      height: p.base + p.dx * x + p.dz * z,
      normal: p.normal,
      q,
      index: lo,
    };
  }
  boundary(x, z, guard = false) {
    const { q, index } = this.sample(x, z);
    let inside = q <= 1;
    if (guard) {
      const s = this.guard[index];
      inside = (x - s.x) * s.inward[0] + (z - s.z) * s.inward[2] >= 0;
    }
    return closest(guard ? this.guard : this.track, x, z, inside);
  }
}

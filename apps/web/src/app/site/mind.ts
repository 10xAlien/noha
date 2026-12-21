// Seeded shapes for the website: the particle mind and its lattice for the WebGL field, the
// static poster, the hero's signal traces and the match prints. Every shape is drawn from seeds;
// none of it is a reading. The Open Graph script imports this file directly, so it has no imports.
export function random(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

// Two folded hemispheres with a fissure, a striped cerebellum and a short stem. The front is +z.
export function mindPoints(count: number, seed = 7) {
  const rand = random(seed);
  const out = new Float32Array(count * 3);
  const ridges = Array.from({ length: 5 }, () => {
    const u = rand() * 2 - 1;
    const a = rand() * Math.PI * 2;
    const r = Math.sqrt(1 - u * u);
    return [r * Math.cos(a), u, r * Math.sin(a), rand() * Math.PI * 2] as const;
  });
  const folds = (x: number, y: number, z: number) =>
    ridges.reduce(
      (sum, [dx, dy, dz, phase]) => sum + Math.sin(11 * (x * dx + y * dy + z * dz) + phase),
      0,
    ) / ridges.length;
  let i = 0;
  while (i < count) {
    const part = rand();
    const u = rand() * 2 - 1;
    const a = rand() * Math.PI * 2;
    const r = Math.sqrt(1 - u * u);
    let x: number;
    let y: number;
    let z: number;
    if (part < 0.04) {
      x = (rand() - 0.5) * 0.14;
      y = -0.42 - rand() * 0.45;
      z = -0.12 + (rand() - 0.5) * 0.14;
    } else if (part < 0.16) {
      if (Math.abs(Math.sin(u * 22)) < 0.35) continue;
      x = r * Math.cos(a) * 0.42;
      y = -0.36 + u * 0.18;
      z = -0.62 + r * Math.sin(a) * 0.26;
    } else {
      x = r * Math.cos(a) * 0.62 + (Math.cos(a) < 0 ? -0.05 : 0.05);
      y = u * 0.62;
      z = r * Math.sin(a) * 0.92;
      if (y < -0.2) y = -0.2 + (y + 0.2) * 0.65;
      const fold = folds(x, y, z);
      if (fold < -0.05 && rand() < 0.85) continue;
      x *= 1 + 0.05 * fold;
      y *= 1 + 0.05 * fold;
      z *= 1 + 0.05 * fold;
    }
    out.set([x, y, z], i * 3);
    i++;
  }
  return out;
}

// A cubic lattice: bright nodes joined by dotted edges.
export function latticePoints(count: number, seed = 5) {
  const rand = random(seed);
  const side = 5;
  const gap = 1.2 / (side - 1);
  const at = (n: number) => (n - (side - 1) / 2) * gap;
  const out = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    const p = [0, 1, 2].map(() => at(Math.floor(rand() * side)));
    if (rand() < 0.6) {
      const axis = Math.floor(rand() * 3);
      p[axis] = at(0) + (Math.floor(rand() * (side - 1)) + rand()) * gap;
    } else {
      for (let a = 0; a < 3; a++) p[a] = (p[a] ?? 0) + (rand() - 0.5) * 0.02;
    }
    out.set(p, i * 3);
  }
  return out;
}

export function seeds(count: number, seed = 11) {
  const rand = random(seed);
  return Float32Array.from({ length: count * 4 }, rand);
}

// The yaw and pitch the field starts at, so the poster and the first WebGL frame match.
export const START_YAW = 0.6;
export const START_PITCH = -0.12;

// The website's palette, for drawings that cannot read CSS: the poster and the Open Graph cards.
export const palette = { night: "#0b0a09", paper: "#f2ede4", volt: "#5b6eff" } as const;

const TAU = Math.PI * 2;
const smooth = (e0: number, e1: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
};
type Vec = [number, number, number];
const dot = (a: Vec, b: Vec) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = (v: Vec): Vec => {
  const length = Math.hypot(...v) || 1;
  return [v[0] / length, v[1] / length, v[2] / length];
};
// Pitch, then yaw: the same as yaw(a) * pitch(b) * v in the field's shader.
function turn([x, y, z]: Vec, yaw: number, pitch: number): Vec {
  const y1 = Math.cos(pitch) * y - Math.sin(pitch) * z;
  const z1 = Math.sin(pitch) * y + Math.cos(pitch) * z;
  return [Math.cos(yaw) * x + Math.sin(yaw) * z1, y1, -Math.sin(yaw) * x + Math.cos(yaw) * z1];
}

/**
 * A still of the re-lit mind at the field's first frame, in a -500…500 box where 1,000 units
 * are the field's height at scale 1. The body is a soft dark silhouette from the mind's own
 * points (not the stem), drawn under the particles like the field's occluder pass.
 */
export function posterArt(count = 2000, bodyCount = 900) {
  const mind = mindPoints(count);
  const seed = seeds(count);
  const key = unit([-0.55, 0.7, 0.55]);
  const rimLight = unit([0.9, 0.1, -0.45]);
  // Pixels per world unit at the focal plane, 5.2 units from a camera with a 35° field of view.
  const scale = 1000 / (2 * Math.tan((17.5 * Math.PI) / 180));
  const layers = new Map<string, string>();
  let body = "";
  for (let i = 0; i < count; i++) {
    const m: Vec = [mind[i * 3] ?? 0, mind[i * 3 + 1] ?? 0, mind[i * 3 + 2] ?? 0];
    const p = turn(m, START_YAW, START_PITCH);
    const k = scale / (5.2 - p[2]);
    const dotAt = `M${Math.round(p[0] * k)} ${Math.round(-p[1] * k)}h0`;
    if (i < bodyCount && m[1] > -0.66) body += dotAt;
    const n = unit(turn([m[0] / 0.67, m[1] / 0.62, m[2] / 0.92], START_YAW, START_PITCH));
    const lit = Math.max(dot(n, key), 0);
    const rim = (1 - Math.abs(n[2])) ** 2 * smooth(-0.15, 0.75, dot(n, rimLight));
    const tint = (seed[i * 4] ?? 0) > 0.93 ? 0.8 : 0;
    const shade = 0.34 + 0.52 * (seed[i * 4 + 1] ?? 0);
    const alpha = Math.min(1, shade * smooth(-2.4, 0.8, p[2]) * (0.55 + 0.75 * lit));
    const tone = Math.min(1, rim * 0.6 + tint) > 0.5 ? "a" : "i";
    const size = (seed[i * 4 + 3] ?? 0) > 0.55 ? "l" : "s";
    const name = `${tone}${Math.min(3, Math.floor(alpha * 4))}${size}`;
    layers.set(name, (layers.get(name) ?? "") + dotAt);
  }
  return {
    body,
    bodyWidth: Math.round((0.27 * scale) / 5.2),
    layers: [...layers.entries()]
      .sort(([a], [b]) => (a < b ? -1 : 1))
      .map(([name, d]) => ({
        d,
        accent: name[0] === "a",
        opacity: Math.round((0.18 + Number(name[1]) * 0.24) * 100) / 100,
        width: name[2] === "l" ? 3 : 1.9,
      })),
  };
}

// Illustrative EEG-like traces, periodic so they can scroll forever. The frontal channels carry
// blink-like bumps and the temporal ones short spikes; both are drawn in the accent.
export const channels = ["AF7", "AF8", "TP9", "TP10"] as const;
type Event = { at: number; width: number; height: number; blink: boolean };

function channelWave(channel: number) {
  const rand = random(301 + channel * 17);
  const parts = [
    [2 + (channel % 2), 0.2],
    [7 + channel, 0.15],
    [13 + 2 * channel, 0.1],
    [29 + 3 * channel, 0.06],
    [53 + 5 * channel, 0.035],
    [97 + 7 * channel, 0.022],
  ].map(([k = 0, a = 0]) => ({ k, a: a * (0.8 + 0.4 * rand()), phase: rand() * TAU }));
  const events: Event[] =
    channel < 2
      ? [
          { at: 0.21, width: 0.028, height: 0.95, blink: true },
          { at: 0.665, width: 0.024, height: 0.8, blink: true },
        ]
      : [
          { at: 0.12 + 0.37 * (channel - 2), width: 0.005, height: 0.85, blink: false },
          { at: 0.52 + 0.21 * (channel - 2), width: 0.004, height: 0.7, blink: false },
          { at: 0.83 - 0.09 * (channel - 2), width: 0.005, height: 0.6, blink: false },
        ];
  const wrap = (d: number) => ((((d + 0.5) % 1) + 1) % 1) - 0.5;
  const value = (u: number) => {
    let y = parts.reduce((sum, { k, a, phase }) => sum + a * Math.sin(TAU * k * u + phase), 0);
    for (const { at, width, height, blink } of events) {
      const d = wrap(u - at);
      const bell = Math.exp(-(d * d) / (2 * width * width));
      y += blink ? height * bell : height * (d / width) * Math.exp(0.5) * bell * -1.2;
    }
    return y;
  };
  return { value, events };
}

// A relative path in tenths of a unit, so rounding never drifts along the line.
type Wave = { height: number; period: number; step: number; amp: number; from: number; to: number };
function wavePath(value: (u: number) => number, { height, period, step, amp, from, to }: Wave) {
  const y = (x: number) =>
    Math.round(10 * (height / 2 - amp * value((((x % period) + period) % period) / period)));
  const lastX = Math.round(from);
  let lastY = y(lastX);
  let d = `M${lastX} ${lastY / 10}`;
  for (let x = lastX + step; x <= to + 1e-6; x += step) {
    const nextY = y(x);
    d += `l${step} ${(nextY - lastY) / 10}`;
    lastY = nextY;
  }
  return d;
}

/** Two 1,200 × 100 periods per channel: the page slides them by one period to loop. */
export function heroTraces() {
  const period = 1200;
  return channels.map((name, channel) => {
    const { value, events } = channelWave(channel);
    const shape = { height: 100, period, amp: channel < 2 ? 34 : 30 };
    return {
      name,
      line: wavePath(value, { ...shape, step: 4, from: 0, to: 2 * period }),
      events: [0, period]
        .flatMap((offset) =>
          events.map(({ at, width, blink }) => {
            const span = (blink ? 3.2 : 4.5) * width * period;
            const from = Math.round(offset + at * period - span);
            return wavePath(value, { ...shape, step: 2, from, to: from + 2 * span });
          }),
        )
        .join(""),
    };
  });
}

/** The enrollment card's small traces, 300 × 40. */
export function miniTraces() {
  return channels.map((name, channel) => ({
    name,
    d: wavePath(channelWave(channel).value, {
      height: 40,
      period: 300,
      step: 2,
      amp: 12,
      from: 0,
      to: 300,
    }),
  }));
}

// One closed print per channel: the enrolled signal and a later reading, in a -300…300 box.
const harmonics = [3, 4, 5, 6, 7, 9];
const radii = [112, 158, 204, 250];
type Print = { amplitude: number; phase: number }[];

function person(seed: number): Print[] {
  const rand = random(seed);
  return channels.map(() =>
    harmonics.map((k) => ({
      amplitude: (5 + rand() * 9) / Math.sqrt(k - 1.5),
      phase: rand() * TAU,
    })),
  );
}
function outline(print: Print, radius: number) {
  const steps = 120;
  let d = "";
  for (let j = 0; j < steps; j++) {
    const a = (j / steps) * TAU;
    const r = print.reduce(
      (sum, { amplitude, phase }, n) => sum + amplitude * Math.sin((harmonics[n] ?? 0) * a + phase),
      radius,
    );
    d += `${j ? "L" : "M"}${Math.round(Math.cos(a) * r)} ${Math.round(Math.sin(a) * r)}`;
  }
  return `${d}Z`;
}

/** The owner's enrolled rings, the owner a month later and someone else. */
export function prints() {
  const owner = person(23);
  const rand = random(41);
  const later = owner.map((print) =>
    print.map(({ amplitude, phase }) => ({
      amplitude: amplitude * (0.88 + rand() * 0.24),
      phase: phase + (rand() - 0.5) * 0.16,
    })),
  );
  const angle = (-38 * Math.PI) / 180;
  const ring = (set: Print[]) => set.map((print, i) => outline(print, radii[i] ?? 0));
  return {
    enrolled: ring(owner),
    owner: ring(later),
    other: ring(person(97)),
    labels: channels.map((name, i) => ({
      name,
      x: Math.round(Math.cos(angle) * ((radii[i] ?? 0) + 14)),
      y: Math.round(Math.sin(angle) * ((radii[i] ?? 0) + 14)),
    })),
  };
}

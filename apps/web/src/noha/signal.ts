/*
 * The living signal.
 *
 * One canvas and one set of about 2,330 points that never unloads. The same points are the brain on the
 * landing page, the four waves it scrolls into, the four-channel signature at sign-in, the heartbeat clock
 * in the wallet and the QR code in Receive. Every morph is a change of the numbers in `Pose`, never a swap
 * of one drawing for another.
 *
 *   const s = new NohaSignal(canvas)
 *   s.set({ cx, cy, r })                 jump to a pose
 *   s.to({ cx, cy, r }, 1500, 'pass')    move to a pose; an optional 4th argument delays the move
 *   s.aim({ cx, cy, r })                 send running moves to a new place, after a resize
 *   s.start() / s.stop() / s.still(t)    run, pause, or hold one frame
 *
 * A new move on a value replaces the move already running on that value, from wherever it is now, so
 * moves can be interrupted at any time without a jump.
 */
import { height, pulse } from "./lanes";

const TAU = Math.PI * 2;
const clamp = (v: number, a: number, b: number) => (v < a ? a : Math.min(v, b));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const smooth = (t: number) => {
  t = clamp(t, 0, 1);
  return t * t * (3 - 2 * t);
};
const wrap = (a: number) => {
  a = (a + Math.PI) % TAU;
  return a < 0 ? a + Math.PI : a - Math.PI;
};

export type EaseName = "linear" | "pass" | "out" | "in" | "click";

export const EASE: Record<EaseName, (t: number) => number> = {
  linear: (t) => t,
  // the house curve: leaves gently, arrives without a bounce
  pass: (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2),
  out: (t) => 1 - (1 - t) ** 4,
  in: (t) => t * t * t,
  // a tumbler falling into place: the only curve that overshoots
  click: (t) => {
    const c = 1.35;
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2;
  },
};

/** Everything that can move. Distances are CSS pixels unless a comment says otherwise. */
export interface Pose {
  /** centre and outer radius of the presence */
  cx: number;
  cy: number;
  r: number;
  /** opacity of the whole presence, and of its points alone */
  a: number;
  pts: number;
  /** each channel: 0 is brain, 1 is wound into its ring (AF7, AF8, TP9, TP10) */
  w0: number;
  w1: number;
  w2: number;
  w3: number;
  /** rings stacked in depth, tipped back (unused by the current screens) */
  depth: number;
  tilt: number;
  /** strength of the thin ring line, and how far loose points scatter */
  line: number;
  dust: number;
  /** the recording: how far it is drawn to the left and right, and its opacity */
  tl: number;
  tr: number;
  ta: number;
  /** where the recording starts and ends, 0 to 1 across the canvas, and the channel spacing in radii */
  tx0: number;
  tx1: number;
  gap: number;
  /** channel names beside the recording and on the rings */
  labels: number;
  ringLabels: number;
  /** 1 while a recording is being taken: the traces turn violet and run inward */
  read: number;
  /** the second reading at unlock: its opacity, how well each ring fits, and a shake when it does not */
  ga: number;
  k0: number;
  k1: number;
  k2: number;
  k3: number;
  shake: number;
  /** a flash on each ring as it clicks home */
  f0: number;
  f1: number;
  f2: number;
  f3: number;
  /** the heartbeat: share of the 90 seconds left, and how strongly it is lit. `beat` is set by the engine */
  lit: number;
  la: number;
  beat: number;
  /** the agent's share of the outer ring, and its opacity */
  arc: number;
  aa: number;
  /** a payment leaving (0 to 1), a deposit arriving (0 to 1), a ripple through the rings (0 to 1) */
  out: number;
  inn: number;
  wave: number;
  /** History: how much of the account line is drawn, and its height */
  led: number;
  ly: number;
  /** the QR code: progress, top-left corner and size */
  qr: number;
  qx: number;
  qy: number;
  qs: number;
  /** 1 cuts the recording into the headline it crosses, and dims that headline behind the brain */
  knock: number;
  /** the landing page's scroll: 0 is the brain, 1 is the four waves of the story below it */
  pour: number;
}

type Key = keyof Pose;
const W: Key[] = ["w0", "w1", "w2", "w3"];
const F: Key[] = ["f0", "f1", "f2", "f3"];
const K: Key[] = ["k0", "k1", "k2", "k3"];
const values = (o: Partial<Pose>) => Object.entries(o) as [Key, number][];

interface Tween {
  a: number;
  b: number;
  t: number;
  d: number;
  e: (t: number) => number;
  fresh: boolean;
}

/** One receipt on the History line. `x` runs 0 to 1 across the drawing area. */
export interface LedgerEvent {
  x: number;
  amount: number;
  text: string;
}

/**
 * How far a receipt's spike rises from the line in pixels, or falls when the money left. The list starts
 * 84 px below the line, so the way down is shorter.
 */
export function spike(amount: number) {
  if (!amount) return 13;
  const height = clamp(30 + Math.log(1 + Math.abs(amount)) * 17, 34, 86);
  return amount > 0 ? height : -34 - (height - 34) * 0.24;
}

function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const hash = (n: number) => {
  const x = Math.sin(n * 127.1) * 43758.5453;
  return x - Math.floor(x);
};
function noise1(x: number) {
  const i = Math.floor(x),
    f = x - i,
    u = f * f * (3 - 2 * f);
  return lerp(hash(i), hash(i + 1), u) * 2 - 1;
}
function noise3(x: number, y: number, z: number) {
  const xi = Math.floor(x),
    yi = Math.floor(y),
    zi = Math.floor(z);
  const f = (a: number) => {
    const t = a - Math.floor(a);
    return t * t * (3 - 2 * t);
  };
  const u = f(x),
    v = f(y),
    w = f(z);
  const h = (a: number, b: number, c: number) => hash(a * 1.31 + b * 57.7 + c * 113.3);
  return lerp(
    lerp(
      lerp(h(xi, yi, zi), h(xi + 1, yi, zi), u),
      lerp(h(xi, yi + 1, zi), h(xi + 1, yi + 1, zi), u),
      v,
    ),
    lerp(
      lerp(h(xi, yi, zi + 1), h(xi + 1, yi, zi + 1), u),
      lerp(h(xi, yi + 1, zi + 1), h(xi + 1, yi + 1, zi + 1), u),
      v,
    ),
    w,
  );
}

/* ---- the brain: three outlines, inflated, sampled by surface area --------------------------------- */

type Pt = [number, number];
const CEREBRUM = [
  50, 480, 55, 390, 85, 330, 120, 270, 170, 200, 210, 160, 260, 125, 330, 100, 390, 75, 460, 57,
  515, 45, 600, 42, 660, 50, 720, 45, 780, 52, 840, 70, 885, 95, 915, 125, 940, 155, 958, 205, 968,
  245, 1000, 285, 1030, 303, 1060, 340, 1082, 390, 1086, 440, 1075, 500, 1055, 535, 1020, 580, 985,
  620, 940, 660, 890, 690, 840, 715, 760, 738, 680, 748, 620, 755, 570, 762, 500, 767, 440, 772,
  400, 775, 340, 762, 280, 750, 235, 730, 190, 705, 140, 680, 95, 635, 70, 590, 58, 540,
];
const CEREBELLUM = [
  110, 700, 112, 740, 125, 770, 160, 797, 220, 817, 280, 829, 330, 829, 400, 822, 440, 800, 470,
  760, 480, 700, 460, 640, 430, 612, 360, 606, 290, 610, 240, 625, 180, 650, 130, 678,
];
const STEM = [
  455, 700, 460, 800, 466, 870, 486, 975, 480, 1032, 512, 1046, 548, 1040, 566, 985, 576, 915, 572,
  830, 582, 770, 592, 700,
];

const norm = (p: number[]): Pt[] => {
  const o: Pt[] = [];
  for (let i = 0; i < p.length; i += 2) o.push([(p[i] - 568) / 520, (p[i + 1] - 405) / 520]);
  return o;
};
/** signed distance to an outline, positive inside */
function edge(poly: Pt[], x: number, y: number) {
  let d = 1e9,
    inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [ax, ay] = poly[j],
      [bx, by] = poly[i],
      ex = bx - ax,
      ey = by - ay;
    const t = clamp(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1);
    const dx = x - ax - ex * t,
      dy = y - ay - ey * t;
    d = Math.min(d, dx * dx + dy * dy);
    if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) inside = !inside;
  }
  return inside ? Math.sqrt(d) : -Math.sqrt(d);
}

interface Seed {
  x: number;
  y: number;
  z: number;
  lit: number;
  rim: number;
  side: number;
}
let BRAIN: Seed[] | null = null;
function brain(): Seed[] {
  if (BRAIN) return BRAIN;
  const R = rng(20261225),
    out: Seed[] = [];
  const part = (
    pts: number[],
    n: number,
    depth: number,
    soft: number,
    fold: number,
    zoff: number,
  ) => {
    const poly = norm(pts),
      xs = poly.map((p) => p[0]),
      ys = poly.map((p) => p[1]);
    const x0 = Math.min(...xs),
      x1 = Math.max(...xs),
      y0 = Math.min(...ys),
      y1 = Math.max(...ys);
    const zAt = (x: number, y: number) => {
      const d = edge(poly, x, y);
      if (d <= 0) return 0;
      const k = 1 - Math.min(d / soft, 1);
      return depth * Math.sqrt(1 - k * k);
    };
    let made = 0,
      guard = 0;
    while (made < n && guard++ < n * 400) {
      const x = lerp(x0, x1, R()),
        y = lerp(y0, y1, R());
      if (edge(poly, x, y) <= 0.002) continue;
      const e = 0.006,
        z = zAt(x, y);
      const gx = (zAt(x + e, y) - zAt(x - e, y)) / (2 * e),
        gy = (zAt(x, y + e) - zAt(x, y - e)) / (2 * e);
      const area = Math.sqrt(1 + gx * gx + gy * gy);
      if (R() > Math.min(area, 7) / 7) continue;
      const side = R() < 0.56 ? 1 : -1;
      // folds: points gather along ridges, so the surface reads as gyri
      const f = 1 - Math.abs(noise3(x * 5.2 + 7, y * 5.2 + 3, side * z * 4 + 11) * 2 - 1);
      if (R() > lerp(1, f ** 2.2 * 1.25, fold)) continue;
      const l = Math.sqrt(1 + gx * gx + gy * gy);
      const nx = -gx / l,
        ny = -gy / l,
        nz = side / l;
      const lit = Math.max(0, nx * -0.6 + ny * -0.66 + nz * 0.3);
      out.push({ x, y, z: side * z + zoff, lit, rim: 1 - 1 / l, side });
      made++;
    }
  };
  part(CEREBRUM, 1840, 0.66, 0.6, 0.74, 0);
  part(CEREBELLUM, 340, 0.36, 0.22, 0.4, 0);
  part(STEM, 150, 0.12, 0.12, 0.1, 0);
  BRAIN = out;
  return out;
}

/* ---- a signature: four closed curves, one per channel ---------------------------------------------- */

export const CHANNELS = ["AF7", "AF8", "TP9", "TP10"] as const;
const BASE = [0.5, 0.665, 0.83, 1] as const;
const SIGNATURES: Record<string, Float32Array[]> = {};

/**
 * The shape of one person's rings: radius by degree, for each of the four channels. The same person keeps
 * the same shape; a different visit moves it slightly; a different person looks different at a glance.
 * It is drawn from the participant and visit numbers. To use real features instead, return four tables of
 * 361 radii around 0.5, 0.665, 0.83 and 1, and keep them closed (index 360 equals index 0).
 */
export function signature(person: number, visit: number): Float32Array[] {
  const key = `${person}/${visit}`;
  const known = SIGNATURES[key];
  if (known) return known;
  const P = rng(person * 7919 + 17),
    V = rng(person * 7919 + visit * 104729 + 5);
  const shared: [number, number][] = [],
    rings: [number, number, number][][] = [];
  for (let h = 2; h <= 7; h++) shared.push([P() * 2 - 1, P() * TAU]);
  for (let k = 0; k < 4; k++) {
    const amp = [0.15, 0.115, 0.09, 0.072][k],
      co: [number, number, number][] = [];
    for (let h = 2; h <= 7; h++) {
      const s = shared[h - 2],
        own = P() * 2 - 1,
        ph = P() * TAU,
        w = (h - 1) ** -0.55;
      const a = amp * w * (s[0] * 0.62 + own * 0.5) * (1 + (V() - 0.5) * 0.1);
      co.push([h, a, s[1] + (ph - Math.PI) * 0.34 + (V() - 0.5) * 0.08]);
    }
    rings.push(co);
  }
  const table = rings.map((co, k) => {
    const t = new Float32Array(361);
    for (let i = 0; i <= 360; i++) {
      let r = 1;
      const a = (i / 360) * TAU;
      for (const [h, m, p] of co) r += m * Math.cos(h * a + p);
      t[i] = r * BASE[k];
    }
    return t;
  });
  SIGNATURES[key] = table;
  return table;
}
const at = (table: Float32Array, a: number) => {
  a = ((a % TAU) + TAU) % TAU;
  const f = (a / TAU) * 360,
    i = f | 0;
  return lerp(table[i], table[i + 1], f - i);
};

/** One channel of a recording: slow waves on the forehead, sharper ones at the ears. */
function wave(k: number, x: number, t: number, person: number) {
  const s = person * 31.7 + k * 9.13;
  let y =
    noise1(x * 0.011 + s + t * 0.05) * 0.62 +
    noise1(x * 0.034 + s * 2 - t * 0.09) * 0.34 +
    noise1(x * 0.11 + s * 3 + t * 0.2) * 0.14;
  if (k < 2) y += Math.max(0, noise1(x * 0.0065 + s * 5)) ** 2 * 1.5;
  return y;
}

/* ---- the landing page's scroll, as shares of `pour` -------------------------------------------------- */

/** by here the brain has drawn its recording in, and by here nothing of its body is left */
const DRAWN = 0.3;
const SETTLED = 0.62;
/** how much later the last point leaves than the first, in lengths of one point's way */
const STAGGER = 1.3;

interface Point extends Seed {
  front: number;
  s: number;
  tone: number;
  hot: boolean;
  ph: number;
  sw: number;
  /** ring, angle on it, jitter off it, whether it floats, and drift speed */
  k: number;
  a: number;
  j: number;
  loose: boolean;
  v: number;
  /** the wave it pours into, its place on it from 0 to 1, and how late it leaves the brain */
  lane: number;
  u: number;
  late: number;
}

export class NohaSignal {
  readonly v: Pose = {
    cx: 0.5,
    cy: 0.5,
    r: 200,
    a: 1,
    pts: 1,
    w0: 0,
    w1: 0,
    w2: 0,
    w3: 0,
    depth: 0,
    tilt: 0,
    line: 0.42,
    dust: 0,
    tl: 0,
    tr: 0,
    ta: 0,
    tx0: 0,
    tx1: 1,
    gap: 0.23,
    labels: 0,
    ringLabels: 0,
    read: 0,
    ga: 0,
    k0: 0,
    k1: 0,
    k2: 0,
    k3: 0,
    shake: 0,
    f0: 0,
    f1: 0,
    f2: 0,
    f3: 0,
    lit: 0,
    la: 0,
    beat: 0,
    arc: 0,
    aa: 0,
    out: 0,
    inn: 0,
    wave: 0,
    led: 0,
    ly: 300,
    qr: 0,
    qx: 0,
    qy: 0,
    qs: 200,
    knock: 0,
    pour: 0,
  };

  /** seconds of life so far. Carry it between pages to continue the same brain */
  t = 0;
  running = false;
  /** drawing resolution is capped here: 2 is sharp enough and keeps the cost down */
  maxDpr = 2;
  /** pointer position, -1 to 1: the presence leans a little toward it */
  px = 0;
  py = 0;
  /** whose rings are drawn, and whose reading is being compared with them */
  person = 5;
  visit = 2;
  guest = 5;
  guestVisit = 4;
  /** replaces the channel names with these, in small circles on the rings */
  names: string[] | null = null;
  /** where the four waves lie: see lanes.ts */
  lanes = { x: 0, y: 0, k: 200 };
  /** receipts for the History line, newest first, and where that line starts */
  events: LedgerEvent[] = [];
  ledgerX = 0;
  /** dark modules of the QR code as [column, row], and modules per side */
  grid: [number, number][] | null = null;
  gridN = 29;
  /** called once per frame before drawing */
  tick: ((now: number) => void) | null = null;
  /** red,green,blue triplets for the canvas. Change them together with the tokens in noha.css; `pale` is a shade deeper here, for dots */
  colors = { field: "11,10,9", paper: "242,237,228", signal: "91,110,255", pale: "142,153,255" };
  /** font for the small labels. Pass the family your app actually loads */
  mono = '"Geist Mono", ui-monospace, monospace';

  private readonly c: HTMLCanvasElement;
  private readonly g: CanvasRenderingContext2D;
  private readonly density: number;
  private P: Point[] = [];
  private readonly tw = new Map<Key, Tween>();
  private w = 1;
  private h = 1;
  private d = 0;
  private flow = 0;
  private last = 0;
  private raf = 0;
  private sx = 0;
  private sy = 0;
  private yaw = 0;
  private pitch = 0;
  private breath = 1;
  private pulseAt = 0;
  private pulseA = 0;
  /** when the points started to drift along the waves */
  private poured = 0;
  /** result of project(): position, perspective */
  private ox = 0;
  private oy = 0;
  private of = 1;
  private readonly buckets: number[][] = Array.from({ length: 24 }, () => []);
  private readonly mix = new Float32Array(361);
  private readonly trace: number[] = [];

  /** `density` is the share of points to keep, for small views */
  constructor(canvas: HTMLCanvasElement, density = 1) {
    const g = canvas.getContext("2d");
    if (!g) throw new Error("NohaSignal needs a 2D canvas");
    this.c = canvas;
    this.g = g;
    this.density = density;
    this.build();
  }

  private build() {
    const R = rng(5),
      keep = this.density,
      src = brain().filter(() => keep >= 1 || R() < keep),
      n = src.length,
      P: Point[] = [];
    for (let i = 0; i < n; i++) {
      const b = src[i],
        front = b.x + (R() - 0.5) * 0.5;
      P.push({
        x: b.x,
        y: b.y,
        z: b.z,
        lit: b.lit,
        rim: b.rim,
        side: b.side,
        front,
        s: 0.55 + R() ** 1.7 * 1.15,
        tone: 0.55 + R() * 0.45,
        hot: R() < 0.085 + Math.max(0, b.x) * 0.1,
        ph: R() * TAU,
        sw: R() * 2 - 1,
        k: 0,
        a: 0,
        j: 0,
        loose: false,
        v: 0,
        lane: 0,
        u: 0,
        late: 0,
      });
    }
    // the forehead becomes the two inner rings, the ears the two outer ones
    const order = P.slice().sort((p, q) => q.front - p.front);
    const share = [0.15, 0.2, 0.28, 0.37];
    let from = 0;
    for (let k = 0; k < 4; k++) {
      const upto = k === 3 ? n : Math.round(from + n * share[k]);
      const ring = order
        .slice(from, upto)
        .sort((p, q) => Math.atan2(p.y, p.x) - Math.atan2(q.y, q.x));
      ring.forEach((p, i) => {
        p.k = k;
        p.a = -Math.PI + (i / ring.length) * TAU + (R() - 0.5) * 0.02;
        const far = R();
        const g = (R() + R() + R() - 1.5) / 1.5;
        p.j = far < 0.64 ? g * 0.02 : g * 0.105;
        p.loose = far >= 0.64;
        p.v = (0.006 + R() * 0.02) * (k % 2 ? -1 : 1);
      });
      from = upto;
    }
    // the brain settles into four layers, and each layer runs out along its own wave
    const layers = P.slice().sort((p, q) => p.y + p.sw * 0.12 - q.y - q.sw * 0.12);
    for (let k = 0; k < 4; k++) {
      const layer = layers.slice(Math.round((n * k) / 4), Math.round((n * (k + 1)) / 4));
      layer.sort((p, q) => p.x - q.x);
      layer.forEach((p, i) => {
        p.lane = k;
        p.u = (i + R()) / layer.length;
        // from the back of the head to the forehead, as the words are written
        p.late = lerp((p.x + 1) / 2, R(), 0.22);
      });
    }
    this.P = P;
  }

  /* ---- moving ------------------------------------------------------------------------------------ */

  /** Jump to these values now, and drop any move running on them. */
  set(o: Partial<Pose>): this {
    for (const [k, value] of values(o)) {
      this.v[k] = value;
      this.tw.delete(k);
    }
    return this;
  }

  /** Move to these values. When the loop is stopped (reduced motion, out of view) they land at once. */
  to(o: Partial<Pose>, ms: number, ease: EaseName = "pass", delay = 0): this {
    const t = performance.now() + delay;
    for (const [k, b] of values(o))
      this.tw.set(k, { a: this.v[k], b, t, d: Math.max(1, ms), e: EASE[ease], fresh: true });
    if (!this.running) this.finish();
    return this;
  }

  /** The layout changed: running moves keep their time and land on the new values, the rest is there at once. */
  aim(o: Partial<Pose>): this {
    for (const [k, value] of values(o)) {
      const move = this.tw.get(k);
      if (move) move.b = value;
      else this.v[k] = value;
    }
    return this;
  }

  /** True while the presence is changing place. */
  get moving() {
    return this.tw.has("cx") || this.tw.has("cy") || this.tw.has("r");
  }

  /** Land every running move. */
  finish() {
    for (const [k, move] of this.tw) this.v[k] = move.b;
    this.tw.clear();
    if (this.w > 1) this.draw();
  }

  private step(now: number) {
    for (const [k, m] of this.tw) {
      if (now < m.t) continue;
      if (m.fresh) {
        m.a = this.v[k];
        m.fresh = false;
      }
      const p = clamp((now - m.t) / m.d, 0, 1);
      this.v[k] = lerp(m.a, m.b, m.e(p));
      if (p >= 1) this.tw.delete(k);
    }
  }

  size(w: number, h: number) {
    const d = Math.min(
      this.maxDpr,
      (typeof devicePixelRatio === "number" && devicePixelRatio) || 1,
    );
    if (w === this.w && h === this.h && d === this.d) return;
    this.w = w;
    this.h = h;
    this.d = d;
    this.c.width = Math.round(w * d);
    this.c.height = Math.round(h * d);
    if (!this.running) this.draw();
  }

  start() {
    if (this.running) return;
    this.running = true;
    this.last = 0;
    const loop = (now: number) => {
      if (!this.running) return;
      const dt = this.last ? Math.min(50, now - this.last) : 16;
      this.last = now;
      this.t += dt / 1000;
      this.flow += (dt / 1000) * this.v.read;
      this.sx += (this.px - this.sx) * 0.05;
      this.sy += (this.py - this.sy) * 0.05;
      this.step(performance.now());
      this.tick?.(now);
      this.draw();
      this.raf = requestAnimationFrame(loop);
    };
    this.raf = requestAnimationFrame(loop);
  }

  stop() {
    this.running = false;
    cancelAnimationFrame(this.raf);
  }

  /** Hold one frame at second `t`. */
  still(t: number): this {
    this.t = t;
    this.finish();
    this.draw();
    return this;
  }

  /* ---- drawing ----------------------------------------------------------------------------------- */

  draw() {
    const g = this.g,
      v = this.v,
      d = this.d || 1;
    g.setTransform(d, 0, 0, d, 0, 0);
    g.clearRect(0, 0, this.w, this.h);
    g.lineJoin = g.lineCap = "round";
    const sway = Math.sin(this.t * 0.42);
    const wound = (v.w0 + v.w1 + v.w2 + v.w3) / 4;
    this.yaw = lerp(sway * 0.17, sway * 0.05, wound) + this.sx * 0.2;
    this.pitch = lerp(Math.sin(this.t * 0.31) * 0.05, 0.02, wound) + this.sy * 0.12 + v.tilt;
    this.breath = 1 + Math.sin(this.t * 1.12) * 0.011;
    // one beat every 1.5 s: a pulse runs along the lit part of the outer ring
    const ph = (this.t % 1.5) / 1.5;
    this.pulseAt = -Math.PI / 2 + v.lit * TAU * EASE.pass(ph);
    this.pulseA = Math.sin(ph * Math.PI);
    v.beat = v.la > 0.02 ? Math.max(0, 1 - ph * 2.6) ** 2 * v.la : 0;
    if (v.knock > 0.004 && v.pour < SETTLED) this.shade();
    if (v.ta > 0.004 && v.pour < DRAWN) this.recording();
    if (v.led > 0.002) this.account();
    if (v.out > 0 && v.out < 1) this.transfer(v.out, 1);
    if (v.inn > 0 && v.inn < 1) this.transfer(1 - v.inn, -1);
    if (v.a > 0.004) {
      this.points();
      this.rings();
    }
  }

  /** The headline dims where the brain is in front of it. */
  private shade() {
    const g = this.g,
      v = this.v,
      C = this.colors,
      al = 0.945 * smooth(v.knock * 4) * (1 - smooth(v.pour / SETTLED));
    const soft = g.createRadialGradient(0, 0, 0, 0, 0, 1);
    soft.addColorStop(0, `rgba(${C.field},${al})`);
    soft.addColorStop(0.84, `rgba(${C.field},${al})`);
    soft.addColorStop(1, `rgba(${C.field},0)`);
    g.save();
    g.translate(v.cx, v.cy);
    g.scale(v.r * 1.2, v.r * 0.93);
    g.fillStyle = soft;
    g.fillRect(-1, -1, 2, 2);
    g.restore();
  }

  /** History: the account as a recording, one spike per receipt. */
  private account() {
    const g = this.g,
      v = this.v,
      C = this.colors,
      L = this.ledgerX,
      W = this.w,
      y0 = v.ly,
      end = L + v.led * (W - L + 60);
    const ev = this.events.map((e) => ({ ...e, px: L + e.x * (W - L) }));
    const y = (x: number) => {
      let o = noise1(x * 0.02 + 3) * 3.4 + noise1(x * 0.07 + this.t * 0.35) * 1.8;
      for (const e of ev) {
        const q = (x - e.px) / 11;
        o -= Math.exp(-q * q * 0.5) * Math.cos(q * 1.25) * spike(e.amount);
      }
      return y0 + o;
    };
    const run = (a: number, b: number) => {
      g.beginPath();
      for (let x = a; x <= b; x += 2) x === a ? g.moveTo(x, y(x)) : g.lineTo(x, y(x));
    };
    run(L, Math.min(W, end));
    g.strokeStyle = `rgba(${C.paper},.36)`;
    g.lineWidth = 1.15;
    g.stroke();
    ev.forEach((e, i) => {
      const x = e.px;
      if (x + 40 > end) return;
      run(Math.max(0, x - 40), Math.min(W, x + 40));
      g.strokeStyle = i === 0 ? `rgba(${C.signal},1)` : `rgba(${C.paper},.9)`;
      g.lineWidth = 1.8;
      g.stroke();
    });
    if (end < W + 40) {
      const x = Math.min(W, end);
      g.fillStyle = `rgba(${C.pale},1)`;
      g.beginPath();
      g.arc(x, y(x), 3, 0, TAU);
      g.fill();
    }
  }

  /** A payment leaves the rings for the ledger (dir 1), or a deposit arrives from it (dir -1). */
  private transfer(f: number, dir: 1 | -1) {
    const g = this.g,
      v = this.v,
      C = this.colors,
      x0 = v.cx + v.r * 1.02,
      x1 = this.w + 60,
      len = x1 - x0,
      head = x0 + len * f;
    const p = dir > 0 ? f : 1 - f,
      al = Math.min(1, p * 8) * Math.min(1, (1 - p) * 7),
      amp = clamp(v.r * 0.13, 12, 30);
    const y = (x: number) => {
      const q = (x - head) / 15,
        e = Math.exp(-q * q * 0.55);
      return v.cy + noise1(x * 0.03 + this.t) * 2.2 - e * Math.sin(q * 1.55) * amp * dir;
    };
    const run = (a: number, b: number, style: string | CanvasGradient, w: number) => {
      g.beginPath();
      for (let x = a; x <= b; x += 2.5) x === a ? g.moveTo(x, y(x)) : g.lineTo(x, y(x));
      g.strokeStyle = style;
      g.lineWidth = w;
      g.stroke();
    };
    run(x0, this.w, `rgba(${C.paper},${0.2 * al})`, 1);
    const a = Math.max(x0, head - 170),
      b = Math.min(this.w, head + 170),
      fade = g.createLinearGradient(head - 170, 0, head + 170, 0);
    const c = (o: number) => `rgba(${C.signal},${o * al})`;
    fade.addColorStop(0, c(0));
    fade.addColorStop(dir > 0 ? 0.5 : 0.36, c(1));
    fade.addColorStop(dir > 0 ? 0.64 : 0.5, c(1));
    fade.addColorStop(1, c(0));
    if (b > a) {
      g.globalAlpha = 0.16;
      run(a, b, fade, 8);
      g.globalAlpha = 1;
      run(a, b, fade, 2.2);
    }
  }

  private project(x: number, y: number, z: number) {
    const cy = Math.cos(this.yaw),
      sy = Math.sin(this.yaw),
      cp = Math.cos(this.pitch),
      sp = Math.sin(this.pitch);
    const X = x * cy + z * sy,
      Z = z * cy - x * sy,
      Y = y * cp - Z * sp,
      D = Z * cp + y * sp;
    const f = 4.4 / (4.4 - D),
      r = this.v.r;
    this.ox = this.v.cx + X * f * r;
    this.oy = this.v.cy + Y * f * r;
    this.of = f;
  }

  /** Angle where a channel of the recording meets its ring, on the left. */
  private entry(k: number) {
    return Math.PI - Math.asin(clamp(((k - 1.5) * this.v.gap) / BASE[k], -0.95, 0.95));
  }

  private radius(k: number, a: number, table: Float32Array, hum: number) {
    const v = this.v;
    let spike = 0;
    if (k === 3 && v.la > 0.02) {
      const q = wrap(a - this.pulseAt) / 0.052;
      if (q > -3.4 && q < 3.4)
        spike = Math.exp(-q * q * 0.8) * Math.sin(q * 2.1) * 0.075 * v.la * this.pulseA;
    }
    const n =
      noise1(a * 11 + k * 40 + this.t * 0.55) * 0.6 + noise1(a * 27 + k * 9 - this.t * 0.9) * 0.4;
    const ripple =
      v.wave > 0 && v.wave < 1
        ? Math.sin(clamp((v.wave * 1.9 - BASE[k]) / 0.55, 0, 1) * Math.PI) * 0.035 * (1 - v.wave)
        : 0;
    return (
      at(table, a) *
      this.breath *
      (1 + n * hum + spike + ripple + v[F[k]] * 0.03 + v.beat * 0.012 * (1.4 - BASE[k]))
    );
  }

  private points() {
    const g = this.g,
      v = this.v,
      P = this.P,
      S = signature(this.person, this.visit),
      t = this.t;
    const wound = [v.w0, v.w1, v.w2, v.w3],
      E = [0, 1, 2, 3].map((k) => this.entry(k));
    const B = this.buckets;
    for (const b of B) b.length = 0;
    const scale = clamp(v.r / 260, 0.35, 1.25),
      beatPush = v.beat * 0.02,
      qr = v.qr,
      grid = this.grid,
      melt = clamp((v.pour - DRAWN * 0.7) / (1 - DRAWN * 0.7), 0, 1),
      gone = smooth((v.pour - 0.92) / 0.07), // by then the field draws the waves
      L = this.lanes;
    // On the waves the points drift along. While nobody sees that, each goes back to its own place.
    if (melt <= 0 || gone >= 1) this.poured = t;
    if (gone >= 1) return;
    for (let i = 0; i < P.length; i++) {
      const p = P[i],
        a = p.a + t * p.v,
        near = Math.abs(wrap(p.a - E[p.k])) / Math.PI;
      const e = smooth((wound[p.k] * 1.4 - near) / 0.4);
      let x = p.x,
        y = p.y,
        z = p.z,
        lum = 0.17 + 0.83 * p.lit ** 0.9 * p.tone,
        size = p.s;
      if (p.side < 0) lum *= 0.62;
      lum += 0.16 * p.rim;
      // thought: slow fronts of activity passing through the unread brain
      const fire = Math.sin(p.x * 5.1 + p.y * 3.2 - t * 1.05 + p.ph * 0.12);
      if (fire > 0.93) lum += (fire - 0.93) * 6;
      let hot = p.hot ? 1 : 0;
      if (e > 0) {
        const rr =
          this.radius(p.k, a, S[p.k], 0.008) +
          p.j * (1 + v.dust * 9) +
          beatPush * (p.loose ? 1.6 : 0.5);
        const drift = v.dust * (0.3 + 0.7 * Math.abs(p.sw));
        const rx = Math.cos(a) * rr + drift * p.sw * 0.5,
          ry = Math.sin(a) * rr + drift * Math.sin(p.ph) * 0.5;
        const rz = (p.k - 1.5) * -0.3 * v.depth + p.j * 1.5;
        const swirl = Math.sin(e * Math.PI) * 0.16 * p.sw;
        x = lerp(x, rx, e) + swirl * Math.sin(a);
        y = lerp(y, ry, e) - swirl * Math.cos(a);
        z = lerp(z, rz, e);
        const tw = 0.72 + 0.28 * Math.sin(t * 1.7 + p.ph * 3);
        lum = lerp(lum, (p.loose ? 0.42 : 1.02) * p.tone * tw * (1 - v.dust * 0.45), e);
        size = lerp(size, p.s * (p.loose ? 0.74 : 0.92), e);
        if (v.la > 0) {
          const cw = (a + Math.PI / 2 + TAU * 3) % TAU;
          if (cw < v.lit * TAU) {
            hot = Math.max(hot, v.la);
            lum += v.la * (0.12 + v.beat * 0.3);
          } else lum *= 1 - v.la * 0.35;
        }
        const f = v[F[p.k]];
        if (f > 0) {
          hot = Math.max(hot, f);
          lum += f * 0.6;
        }
      }
      this.project(x, y, z);
      let X = this.ox,
        Y = this.oy;
      size *= scale * this.of * 1.12;
      const f = melt * (1 + STAGGER) - p.late * STAGGER;
      if (f > 0) {
        // It sinks into its layer first, then runs out along the wave, stirred a little on the way.
        const q = smooth(f),
          run = (p.u + (t - this.poured) * (0.03 + 0.008 * p.lane)) % 1,
          along = run * 2 - 1,
          near = pulse(p.lane, along, t) ** 2;
        X = lerp(X, L.x + (along * 2.1 + 0.5) * L.k, smooth(f * 1.25 - 0.25));
        Y = lerp(
          Y,
          L.y - (height(p.lane, along, t) + (p.tone - 0.77) * 0.03) * L.k,
          smooth(f * 1.25),
        );
        if (q < 1) {
          const stir = Math.sin(q * Math.PI) * v.r * 0.1;
          X += stir * (noise1(p.x * 2.2 + p.lane * 7 + t * 0.35) * 1.6 + p.sw * 0.35);
          Y += stir * (noise1(p.y * 2.6 + p.x * 1.7 + 31 - t * 0.3) * 1.6 + Math.sin(p.ph) * 0.35);
        }
        size = lerp(size, p.s * 0.62 * (1 + 0.5 * Math.exp(-near * 160)), q);
        lum = lerp(lum, p.tone * smooth(run / 0.12) * smooth((1 - run) / 0.1), q);
        // the front that takes the brain apart is live
        const front = Math.max(0, 1 - Math.abs(f - 0.16) / 0.14);
        lum += front * 0.5;
        hot = near < 0.004 || (front > 0.3 && p.tone > 0.7) ? 1 : hot * (1 - q);
      }
      if (qr > 0 && grid && grid.length) {
        const cell = grid[i % grid.length],
          first = i < grid.length;
        const q = smooth(qr * 1.5 - ((cell[0] + cell[1]) / (this.gridN * 2)) * 0.5);
        const m = v.qs / this.gridN;
        X = lerp(X, v.qx + (cell[0] + 0.5) * m, q);
        Y = lerp(Y, v.qy + (cell[1] + 0.5) * m, q);
        size = lerp(size, first ? m * 0.42 : 0, q);
        lum = lerp(lum, 1, q);
        hot *= 1 - q;
      }
      lum = clamp(lum, 0, 1) * v.a * v.pts * (1 - gone);
      if (lum < 0.03 || size < 0.12) continue;
      B[Math.min(11, (lum * 12) | 0) + (hot > 0.5 ? 12 : 0)].push(X, Y, size);
    }
    // points of one brightness share one path: 24 fills a frame instead of 2,330
    for (let b = 0; b < 24; b++) {
      const L = B[b];
      if (!L.length) continue;
      const al = ((b % 12) + 0.7) / 12;
      g.beginPath();
      for (let i = 0; i < L.length; i += 3) {
        g.moveTo(L[i] + L[i + 2], L[i + 1]);
        g.arc(L[i], L[i + 1], L[i + 2], 0, TAU);
      }
      g.fillStyle =
        "rgba(" +
        (b > 11 ? this.colors.signal : this.colors.paper) +
        "," +
        (b > 11 ? Math.min(1, al * 1.35) : al) +
        ")";
      g.fill();
    }
  }

  /** Adds one stretch of a ring to the current path. */
  private curve(
    k: number,
    table: Float32Array,
    a0: number,
    a1: number,
    spin: number,
    hum: number,
    z: number,
  ) {
    const g = this.g,
      n = Math.max(
        2,
        Math.ceil((Math.abs(a1 - a0) / TAU) * (k === 3 && this.v.la > 0.02 ? 520 : 220)),
      );
    for (let i = 0; i <= n; i++) {
      const a = lerp(a0, a1, i / n),
        r = this.radius(k, a - spin, table, hum);
      this.project(Math.cos(a) * r, Math.sin(a) * r, z);
      i ? g.lineTo(this.ox, this.oy) : g.moveTo(this.ox, this.oy);
    }
  }

  private rings() {
    const g = this.g,
      v = this.v,
      S = signature(this.person, this.visit),
      C = this.colors,
      lw = clamp(v.r / 210, 0.7, 1.35);
    const open = 1 - v.dust,
      fade = 1 - smooth(v.qr * 3);
    if (fade <= 0) return;
    for (let k = 0; k < 4; k++) {
      const w = v[W[k]],
        T = S[k];
      if (w <= 0.001) continue;
      const e = this.entry(k),
        z = (k - 1.5) * -0.3 * v.depth,
        span = Math.PI * smooth(w),
        whole = w >= 0.999;
      const base = v.line * open * v.a * fade;
      g.lineWidth = lw;
      g.strokeStyle = `rgba(${C.paper},${base * (1 - v.la * 0.52)})`;
      g.beginPath();
      this.curve(k, T, e - span, e + span, 0, 0.008, z);
      g.stroke();
      if (!whole) {
        // the front of the winding is live
        g.strokeStyle = `rgba(${C.signal},${base * 1.6})`;
        g.lineWidth = lw * 1.5;
        const tail = Math.min(span, 0.5);
        g.beginPath();
        this.curve(k, T, e + span - tail, e + span, 0, 0.008, z);
        this.curve(k, T, e - span + tail, e - span, 0, 0.008, z);
        g.stroke();
      }
      const f = v[F[k]];
      if (f > 0.01) {
        this.glow(k, T, 0, TAU, z, f * v.a, lw * 1.3);
        g.strokeStyle = `rgba(${C.signal},${f * v.a})`;
        g.lineWidth = lw * (1 + f * 1.6);
        g.beginPath();
        this.curve(k, T, 0, TAU, 0, 0.008, z);
        g.stroke();
      }
      if (v.la > 0.01 && v.lit > 0.0005) {
        // the 90 second window, draining clockwise from the top
        const a0 = -Math.PI / 2,
          a1 = a0 + v.lit * TAU,
          al = v.la * v.a * fade * open * [0.34, 0.44, 0.6, 1][k];
        this.glow(k, T, a0, a1, z, al * (0.6 + v.beat * 0.6), lw);
        g.strokeStyle = `rgba(${C.signal},${al})`;
        g.lineWidth = lw * (k === 3 ? 1.9 : 1.2);
        g.beginPath();
        this.curve(k, T, a0, a1, 0, 0.012, z);
        g.stroke();
        if (k === 3 && v.lit < 0.999) this.dot(a1, T, k, z, al, 3.4 * lw);
      }
    }
    if (v.aa > 0.01) {
      // the agent's share of the outer ring
      const a0 = -Math.PI / 2,
        a1 = a0 + v.arc * TAU,
        al = v.aa * v.a * fade;
      this.glow(3, S[3], a0, a1, 0, al * 0.8, lw);
      g.strokeStyle = `rgba(${C.signal},${al})`;
      g.lineWidth = lw * 2.4;
      g.beginPath();
      this.curve(3, S[3], a0, a1, 0, 0.004, 0);
      g.stroke();
      this.dot(a1, S[3], 3, 0, al, 5 * lw);
    }
    if (v.ga > 0.01) this.second(lw);
    if (v.ringLabels > 0.01) this.ringNames(S, fade);
  }

  private ringNames(S: Float32Array[], fade: number) {
    const g = this.g,
      v = this.v,
      C = this.colors;
    g.font = `500 ${v.r < 170 ? 9.5 : 10.5}px ${this.mono}`;
    g.textBaseline = "middle";
    g.textAlign = "left";
    for (let k = 0; k < 4; k++) {
      if (this.names) {
        const a = v.r < 90 ? -1.55 + k * 0.56 : v.r < 130 ? -1.4 + k * 0.36 : -0.95 + k * 0.17,
          r = this.radius(k, a, S[k], 0),
          far = k > 1;
        this.project(Math.cos(a) * r, Math.sin(a) * r, 0);
        const R = clamp(v.r * 0.058, 10, 14),
          o = v.ringLabels * v.a * fade;
        g.beginPath();
        g.arc(this.ox, this.oy, R, 0, TAU);
        g.fillStyle = `rgba(${C.field},${o})`;
        g.fill();
        g.strokeStyle = `rgba(${far ? C.pale : C.paper},${0.75 * o})`;
        g.lineWidth = 1;
        g.stroke();
        g.fillStyle = `rgba(${far ? C.pale : C.paper},${o})`;
        g.font = `500 ${Math.round(R * 1.02)}px ${this.mono}`;
        g.textAlign = "center";
        g.fillText(this.names[k] ?? "", this.ox, this.oy + 0.7);
        g.textAlign = "left";
        continue;
      }
      const a = -0.62,
        r = this.radius(k, a, S[k], 0) + 0.035;
      this.project(Math.cos(a) * r, Math.sin(a) * r, 0);
      // too close together to read on small rings
      g.fillStyle =
        "rgba(" +
        C.paper +
        "," +
        0.62 * clamp((v.r - 88) / 14, 0, 1) * v.ringLabels * v.a * fade +
        ")";
      g.fillText(CHANNELS[k], this.ox, this.oy);
    }
  }

  private glow(
    k: number,
    table: Float32Array,
    a0: number,
    a1: number,
    z: number,
    al: number,
    lw: number,
  ) {
    const g = this.g;
    g.beginPath();
    this.curve(k, table, a0, a1, 0, 0.012, z);
    for (const [w, m] of [
      [4, 0.13],
      [8, 0.07],
      [14, 0.045],
      [22, 0.025],
    ] as const) {
      g.lineWidth = lw * w;
      g.strokeStyle = `rgba(${this.colors.signal},${al * m})`;
      g.stroke();
    }
  }

  private dot(a: number, S: Float32Array, k: number, z: number, al: number, r: number) {
    const g = this.g,
      rr = this.radius(k, a, S, 0.008);
    this.project(Math.cos(a) * rr, Math.sin(a) * rr, z);
    g.fillStyle = `rgba(${this.colors.signal},${al * 0.25})`;
    g.beginPath();
    g.arc(this.ox, this.oy, r * 2.6, 0, TAU);
    g.fill();
    g.fillStyle = `rgba(${this.colors.pale},${al})`;
    g.beginPath();
    g.arc(this.ox, this.oy, r, 0, TAU);
    g.fill();
  }

  /** The new reading: each ring is a tumbler that turns until it fits. */
  private second(lw: number) {
    const g = this.g,
      v = this.v,
      C = this.colors,
      mine = signature(this.person, this.visit),
      other = signature(this.guest, this.guestVisit);
    const same = this.guest === this.person,
      mix = this.mix;
    for (let k = 0; k < 4; k++) {
      const fit = v[K[k]];
      const spin =
        [1.9, -1.45, 1.2, -0.95][k] * (1 - fit) +
        Math.sin(this.t * (38 + k * 7)) * v.shake * 0.05 +
        (1 - fit) * Math.sin(this.t * 0.5 + k) * 0.05;
      const src = other[k],
        home = mine[k],
        m = same ? fit : fit * 0.25;
      for (let i = 0; i <= 360; i++) mix[i] = lerp(src[i], home[i], m);
      const al = v.ga * v.a * (0.6 + 0.4 * fit);
      g.setLineDash(fit > 0.98 && same ? [] : [5 * lw, 5 * lw]);
      g.lineWidth = lw * (1.25 + 0.5 * fit);
      g.strokeStyle = `rgba(${C.signal},${al})`;
      g.beginPath();
      this.curve(k, mix, 0, TAU, spin, 0.01, 0);
      g.stroke();
    }
    g.setLineDash([]);
  }

  /** The four EEG traces on either side of the presence. */
  private recording() {
    const g = this.g,
      v = this.v,
      C = this.colors,
      t = this.t,
      S = signature(this.person, this.visit);
    // the brain takes its recording in before it pours
    const kept = 1 - smooth(v.pour / DRAWN),
      amp = clamp(v.r * 0.045, 5, 13),
      hold = v.r * 1.12;
    for (let k = 0; k < 4; k++) {
      const w = v[W[k]],
        y0 = v.cy + (k - 1.5) * v.gap * v.r * lerp(1.08, 1, w);
      const e = this.entry(k),
        rr = at(S[k], e);
      const inL = lerp(v.cx - hold, v.cx + Math.cos(e) * rr * v.r, smooth(w * 4)),
        inR = lerp(v.cx + hold * 1.02, v.cx + BASE[k] * v.r * 0.99, smooth(w * 4));
      const line = (xa: number, xb: number, dir: 1 | -1) => {
        // from the presence (xa) outward (xb)
        const len = Math.abs(xb - xa);
        if (len < 3) return;
        const step = 4,
          n = Math.ceil(len / step),
          pts = this.trace;
        pts.length = 0;
        const period = 5.4 + k * 0.7,
          cyc = ((t + k * 1.63 + (dir > 0 ? 2.2 : 0)) % period) / period;
        const at0 = len * (1 - cyc * 1.35) + 40; // pulses travel toward the presence
        for (let i = 0; i <= n; i++) {
          const u = Math.min(i * step, len),
            x = xa + dir * u;
          const calm = smooth(u / 70) * smooth((len - u) / 30 + 0.2),
            q = (u - at0) / 26;
          const pulse =
            Math.exp(-q * q) * Math.sin(q * 1.9) * (k < 2 ? -0.9 : -2.5) * (k % 2 ? 1 : -1);
          pts.push(
            x,
            y0 +
              (wave(k, x + (dir > 0 ? 900 : 0) + dir * this.flow * 240, t, this.person) *
                (1 + v.read * 0.9) +
                pulse * (1 - v.read)) *
                amp *
                calm,
          );
        }
        const N = pts.length / 2;
        const path = (a: number, b: number) => {
          g.beginPath();
          for (let i = a; i <= b && i < N; i++)
            i === a ? g.moveTo(pts[i * 2], pts[i * 2 + 1]) : g.lineTo(pts[i * 2], pts[i * 2 + 1]);
        };
        if (v.knock > 0.01) {
          path(0, N - 1);
          g.strokeStyle = `rgba(${C.field},${v.knock * v.ta})`;
          g.lineWidth = 5;
          g.stroke();
        }
        const fade = g.createLinearGradient(xa, 0, xa + dir * Math.min(len, 90), 0);
        fade.addColorStop(0, `rgba(${C.paper},${0.02 * (1 - w)})`);
        fade.addColorStop(1, `rgba(${C.paper},${0.27 * v.ta})`);
        path(0, N - 1);
        g.strokeStyle = w > 0.02 ? `rgba(${C.paper},${0.3 * v.ta})` : fade;
        g.lineWidth = 1.1;
        g.stroke();
        if (v.read > 0.01) {
          path(0, N - 1);
          g.strokeStyle = `rgba(${C.signal},${v.read * v.ta})`;
          g.lineWidth = 1.7;
          g.stroke();
        }
        const i0 = Math.max(0, Math.floor((at0 - 58) / step)),
          i1 = Math.min(N - 1, Math.ceil((at0 + 58) / step));
        if (i1 > i0 + 1) {
          path(i0, i1);
          g.strokeStyle = `rgba(${C.signal},${0.95 * v.ta * smooth(at0 / 80)})`;
          g.lineWidth = 1.7;
          g.stroke();
        }
      };
      if (v.tl > 0.001) line(inL, lerp(inL, v.tx0 * this.w, v.tl * kept), -1);
      if (v.tr > 0.001) line(inR, lerp(inR, v.tx1 * this.w, v.tr * kept), 1);
      const named = v.labels * (1 - smooth((v.pour * 2.5) / DRAWN));
      if (named > 0.01) {
        g.font = `500 10.5px ${this.mono}`;
        g.textBaseline = "middle";
        g.textAlign = "left";
        const lx = v.tx0 * this.w + 24,
          tw = g.measureText(CHANNELS[k]).width;
        g.fillStyle = `rgba(${C.field},${named})`;
        g.fillRect(lx - 7, y0 - 9, tw + 14, 18);
        g.fillStyle = `rgba(${C.paper},${0.62 * named})`;
        g.fillText(CHANNELS[k], lx, y0 + 0.5);
      }
    }
  }
}

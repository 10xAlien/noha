/*
 * Where the signal sits on every screen, and what shape it has there.
 * Moving between screens is nothing more than moving from one of these poses to another.
 */
import type { Pose } from "./signal";

export type Screen =
  | "landing"
  /** the wallet's address, before the vault has answered */
  | "open"
  | "enroll"
  | "restore"
  | "unlock"
  | "create"
  | "wallet"
  | "send"
  | "review"
  | "sent"
  | "receive"
  | "history"
  | "security"
  | "agent"
  | "lab"
  | "transparency";

const APP = new Set<Screen>([
  "wallet",
  "send",
  "review",
  "sent",
  "receive",
  "history",
  "security",
  "agent",
  "lab",
  "transparency",
]);
const FIGURE = new Set<Screen>(["create", "wallet", "send", "review", "sent", "agent"]);
const MONEY = new Set<Screen>(["wallet", "send", "review", "sent"]);
const DOCKED = new Set<Screen>(["history", "lab", "transparency"]);

/** screens that live beside the sidebar */
export const isApp = (s: Screen | "") => APP.has(s as Screen);
/** screens that show the big number */
export const hasFigure = (s: Screen | "") => FIGURE.has(s as Screen);
/** screens that show recent activity and the heartbeat clock */
export const isMoney = (s: Screen | "") => MONEY.has(s as Screen);
/** screens where the rings shrink into the sidebar */
export const isDocked = (s: Screen | "") => DOCKED.has(s as Screen);

/** 1080 px and up has the full sidebar, 640 and up its icons, below that a tab bar. noha.css uses the same steps. */
export type Size = "wide" | "mid" | "phone";
export const sizeOf = (w: number): Size => (w >= 1080 ? "wide" : w >= 640 ? "mid" : "phone");

const clamp = (a: number, v: number, b: number) => Math.max(a, Math.min(b, v));

/** Side margins in pixels: `fl` for the flow, `al` and `ar` for the dashboard, `cw` the presence column. Same numbers as noha.css. */
export function edges(w: number) {
  const z = sizeOf(w);
  if (z === "phone") return { fl: 20, al: 20, ar: 20, cw: 0 };
  if (z === "mid") return { fl: 32, al: 106, ar: 32, cw: 0 };
  return {
    fl: clamp(20, w * 0.022 + 28, 72),
    al: 292,
    ar: clamp(32, w * 0.034, 64),
    cw: clamp(340, (w - 340) * 0.37, 480),
  };
}

/** The dashboard's stage: the rings sit to the right of the balance. */
export function stage(w: number, h: number) {
  const e = edges(w),
    z = sizeOf(w);
  if (z === "wide") {
    const r = Math.min(h * 0.205, e.cw * 0.46, (h * (h < 640 ? 0.65 : 0.615) - 132) / 2.21);
    return { cx: w - e.ar - e.cw / 2, cy: 66 + r * 1.15, r };
  }
  if (z === "mid") {
    const r = Math.min(w * 0.148, h * 0.122);
    return { cx: w - e.ar - r * 1.12, cy: 74 + r * 1.12, r };
  }
  // From 780 px on, recent activity stands at the foot and the balance is higher up. The rings leave the
  // words between them their place: the balance's label starts at h - 486 less the digits.
  const free = h < 780 ? h : h - 614 - Math.min(92, h * 0.112) * 0.7;
  const r = Math.min(w * 0.19, h * (h < 620 ? 0.08 : 0.087), free / 2.12);
  return { cx: w / 2, cy: 66 + r * 1.12, r };
}

/**
 * How wide the dashboard's number can get at this size: up to the rings where they stand beside it, and
 * otherwise up to the margin.
 */
export function room(w: number, h: number, size: number) {
  const { al, ar, cw } = edges(w),
    z = sizeOf(w);
  if (z === "wide") return w - al - ar - cw - 36;
  const { cx, cy, r } = stage(w, h);
  // The number's foot: --ab, --dh and --as in noha.css, counted from the bottom edge.
  const foot = h < 640 ? h * 0.65 - 160 : h * 0.6 - 170;
  const beside = z === "mid" && foot - size * 0.7 < cy + r * 1.12;
  return (beside ? cx - r * 1.12 - 16 : w - ar) - al;
}

/** History: height of the account line, and where it starts (the sidebar's edge). */
export const lineTop = (w: number, h: number) =>
  sizeOf(w) === "phone" ? 190 : Math.max(208, h * 0.262);
export const lineLeft = (w: number) => ({ phone: 0, mid: 78, wide: 256 })[sizeOf(w)];

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface PoseContext {
  w: number;
  h: number;
  /** XLM a day for the agent, and what is left of it: 10 XLM or more is the whole ring */
  allowance: number;
  agentLeft: number;
  revoked: boolean;
  beating: boolean;
  /** how far the landing page has scrolled the brain into the story, 0 to 1 */
  scrolled: number;
  /** the small ring in the sidebar that the presence shrinks into */
  dock: Box | null;
  /** where the sign-in words start, from the top edge */
  words: number;
}

const rings = (n: number) => ({ w0: n, w1: n, w2: n, w3: n });
/** The agent's share of the outer ring. */
export const share = (xlm: number) => clamp(0, xlm / 10, 1);

/** Side panels: the brain is above the headline while there is room, and behind it when there isn't. */
function landingMid(w: number, h: number) {
  const big = h < 560 ? Math.min(w * 0.155, h * 0.19) : w * 0.155; // the headline, --big in noha.css
  const top = Math.min(h * 0.436, h - 246 - big * 1.5),
    t = clamp(0, (h * 0.436 - top) / (h * 0.06), 1);
  const r = Math.min(w * 0.26, h * 0.18) * 1.08,
    cy = top + big * 0.53;
  return {
    cy: h * 0.27 * (1 - t) + cy * t,
    r: r * (1 - t) + Math.min(r, (h - 232 - cy) / 1.36) * t,
  };
}

/** Phones: the brain stands on the headline, which moves up in a short window. Same numbers as --ht in noha.css. */
function landingPhone(w: number, h: number) {
  const top = Math.min(h * 0.522, h - (w < 375 ? 225 : 200) - w * 0.275) - h * 0.032;
  const r = Math.min(Math.min(w * 0.36, h * 0.155) * 1.08, (top - 62) / 2.31);
  return { cy: Math.min(h * 0.27, top + 7 - r * 1.36), r };
}

/**
 * Sign-in on wide windows: the recording runs in from the left edge, above the words. Tall words lift the
 * presence, and make it a little smaller when it reaches the pills. The lowest windows have no room above their
 * words, so there the recording starts beside them, if there is room for it.
 */
function recorded(w: number, words: number, big: { cx: number; cy: number; r: number }) {
  // The lowest trace lies 0.373 radii under the centre and swings by 28 px. The brain is 0.72 radii tall
  // above it, and the pills end at 62.
  const r = Math.min(big.r, (words - 28 - 74) / 1.093);
  if (r >= big.r * 0.8)
    return { cx: big.cx, cy: Math.min(big.cy, words - 28 - r * 0.373), r, tx0: 0, on: 1 };
  const from = Math.max(w * 0.45, edges(w).fl + 576);
  return { ...big, tx0: from / w, on: big.cx - big.r * 1.12 - from < 60 ? 0 : 1 };
}

export function poseFor(screen: Screen, c: PoseContext): Partial<Pose> {
  const { w, h } = c,
    z = sizeOf(w),
    wide = z === "wide",
    e = edges(w),
    p = stage(w, h);

  const rest: Partial<Pose> = {
    led: 0,
    tl: 0,
    tr: 0,
    ta: 0,
    labels: 0,
    ringLabels: 0,
    knock: 0,
    aa: 0,
    qr: 0,
    dust: 0,
    pts: 1,
    a: 1,
    line: 0.42,
    read: 0,
    ga: 0,
    la: c.beating ? 1 : 0,
    tilt: 0,
    depth: 0,
    pour: 0,
  };

  // sign-in: larger, on the right, level with the headline's upper half, and inside the margin on huge screens
  const col = Math.max(420, Math.min(660, w * 0.4)),
    br = Math.min(h * 0.285, w * 0.172);
  const mr = Math.min(w * 0.26, h * 0.18, (h - 436) / 1.43);
  const above = (r: number) => ({ cx: w / 2, cy: 72 + r * 1.04, r });
  const pr = Math.min(w * 0.36, h * 0.155);
  const big = wide
    ? { cx: w - e.fl - Math.max(col / 2, br * 1.07), cy: h * 0.445, r: br }
    : z === "mid"
      ? { cx: w - 32 - mr * 1.14, cy: 84 + mr * 1.06, r: mr }
      : above(pr);
  /** Short phones: the words need this many pixels, and a drawing this many radii tall gets the rest. */
  const spare = (words: number, tall: number) =>
    z === "phone" ? above(clamp(32, (h - 80 - words) / tall, pr)) : big;

  if (screen === "landing") {
    const tall = clamp(0, (h - 640) / 200, 1); // short windows keep the brain clear of the words below it
    const place = wide
      ? { cy: h * (0.44 + 0.03 * tall), r: Math.min(w * 0.19, h * (0.28 + 0.035 * tall)) }
      : z === "mid"
        ? landingMid(w, h)
        : landingPhone(w, h);
    return {
      ...rest,
      ...rings(0),
      cx: w * 0.5,
      ...place,
      tl: 1,
      tr: 1,
      ta: 1,
      tx0: 0,
      tx1: 1,
      labels: 1,
      knock: 1,
      la: 0,
      pour: c.scrolled,
    };
  }
  // nobody knows yet whether the traces or the rings come next
  if (screen === "open") return { ...rest, ...big, ...rings(0), tx0: 0, tx1: 1, la: 0 };
  if (screen === "enroll" || screen === "restore") {
    const { on, ...place } = wide
      ? recorded(w, c.words, big)
      : { ...spare(screen === "enroll" ? 362 : 386, 2.4), tx0: 0, on: 1 };
    // In a very low window the traces lie so close that their names, and the headline, would touch them.
    const low = place.r < 70;
    return {
      ...rest,
      ...place,
      ...rings(0),
      tl: low && z === "mid" ? 0 : on,
      tr: 1,
      ta: 1,
      tx1: 1,
      labels: low ? 0 : on,
      la: 0,
    };
  }
  if (screen === "unlock")
    return {
      ...rest,
      ...spare(h < 780 ? 358 : 456, 2.1),
      ...rings(1),
      ringLabels: 1,
      la: 0,
    };
  if (screen === "create")
    return { ...rest, ...spare(330, 2.1), ...rings(1), aa: 1, arc: share(c.allowance), la: 0 };

  if (screen === "agent")
    return {
      ...rest,
      ...p,
      ...rings(1),
      aa: c.revoked ? 0 : 1,
      arc: c.revoked ? 0 : share(c.agentLeft),
      la: 0,
    };
  if (screen === "security") return { ...rest, ...p, ...rings(1), ringLabels: 1, la: 0 };
  if (screen === "receive") return { ...rest, ...p, ...rings(1), qr: 1, la: 0 };
  if (screen === "send") return { ...rest, ...p, ...rings(1), a: 0.5 };
  if (isDocked(screen)) {
    const b = c.dock ?? { x: 28, y: h - 130, w: 46, h: 46 };
    return {
      ...rest,
      ...rings(1),
      cx: b.x + b.w / 2,
      cy: b.y + b.h / 2,
      r: 20,
      pts: 0,
      line: 0.85,
      led: screen === "history" ? 1 : 0,
      ly: lineTop(w, h),
    };
  }
  return { ...rest, ...p, ...rings(1) };
}

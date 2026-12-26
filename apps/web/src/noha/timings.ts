/*
 * Every duration that script controls, in milliseconds. director.ts plays them.
 * The CSS side (sweep, layout, digits, paper) keeps its times in noha.css, next to what they move.
 */

/** How long the presence takes to change place. */
export const MOVES = {
  /** landing page to sign-in */
  handoff: 1700,
  /** between sign-in steps, and between sign-in and the dashboard */
  layout: 1500,
  /** one dashboard page to another */
  page: 1200,
  /** the arc closing when the agent is revoked */
  revoke: 900,
  /** the old and new words both stay mounted this long (CSS sweep: 960 out, 1050 in after 90) */
  sweep: 1250,
} as const;

/**
 * Beats of each choreography, counted from the press. A beat marked "waits" holds the whole timeline until
 * the real work has got that far, then everything after it keeps its distance.
 */
export const BEATS = {
  enroll: { wind: 350, encrypting: 2100, /* waits: enrolled */ locked: 2750, leave: 3350 },
  unlock: { /* waits: outcome */ decide: 380, identity: 950, key: 1800, ripple: 2320, leave: 2900 },
  refuse: { identity: 900, shake: 1750, release: 2150, rest: 2700 },
  create: { /* waits: created */ unfold: 500, /* waits: funded */ pulse: 1700, land: 2700 },
  send: {
    /* waits: matched */ decide: 380,
    alive: 1420,
    /* waits: signed */ settling: 2250,
    /* waits: settled */ settled: 3500,
  },
  renew: { /* waits: matched */ decide: 380, /* waits: active */ alive: 1350, rest: 1700 },
  agent: { /* waits: signed */ settling: 700, /* waits: settled */ settled: 1800 },
  fund: { /* waits: landed */ landed: 1700, clear: 4300 },
  attack: { least: 1300, spread: 260, stagger: 170 },
} as const;

/** The rings as tumblers: how long each takes to click home. The next one starts at 82% of the one before. */
export const TUMBLER = { unlock: 520, send: 320, renew: 300, overlap: 0.82 } as const;

/** With Reduce Motion on, timelines run at this share of their length and every move lands at once. */
export const CALM = 0.35;

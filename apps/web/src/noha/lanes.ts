/*
 * Where the landing page's brain goes when the page scrolls: into four waves, one per channel.
 *
 * The shell pours the brain's own points into them (signal.ts). Then the particle field of the story below draws
 * the same four waves and carries on from there (app/site/particles.ts). Both take their place and their clock
 * from here, so nobody sees where one drawing ends and the other begins.
 */
const TAU = Math.PI * 2;

/** What the two drawings share while the landing page is open. */
export const story = {
  /** seconds they have lived. Whichever of them runs keeps the time */
  t: 8.2,
  /** the element that holds the field, once it follows the brain */
  field: null as HTMLElement | null,
};

/** The waves in the field's world: shift, lift and scale. Narrow windows keep them in their upper part. */
export const WAVES = {
  wide: [-0.36, 0.5, 0.72],
  narrow: [-0.28, 0.48, 0.56],
} as const;
export const isWide = (w: number, h: number) => w / h > 1.15;

/** The field's camera sees 35 degrees from 5.2 units away. */
export const FOCAL = 1 / Math.tan((17.5 * Math.PI) / 180);

/** The same place in pixels: the middle of the waves' world, and the length of one unit. */
export function lanesAt(w: number, h: number) {
  const [shift, lift, scale] = WAVES[isWide(w, h) ? "wide" : "narrow"];
  const unit = (h * FOCAL) / (2 * 5.2);
  return { x: w / 2 + shift * unit, y: h / 2 - lift * unit, k: scale * unit };
}

/** How far the nearest pulse on a wave is from `x`, which runs from -1 to 1 along it. */
export function pulse(lane: number, x: number, t: number) {
  const at = x * 0.5 + 0.5 - t * 0.06 + lane * 0.31;
  return at - Math.floor(at) - 0.5;
}

/** The height of a wave at `x`, in units. The same line as trace() in particles.ts: change both together. */
export function height(lane: number, x: number, t: number) {
  const k = x * TAU;
  const near = pulse(lane, x, t);
  return (
    0.8 -
    lane * 0.53 +
    0.1 * Math.sin(k * (2 + lane) + t * 1.1 + lane * 1.9) +
    0.045 * Math.sin(k * (9 + 2 * lane) - t * 1.7) +
    0.02 * Math.sin(k * 21 + lane) +
    (lane % 2 ? -0.2 : 0.2) * Math.exp(-near * near * 260)
  );
}

/** The field shows itself while the last points arrive. */
export const reveal = (pour: number) => Math.max(0, Math.min(1, (pour - 0.8) / 0.18));

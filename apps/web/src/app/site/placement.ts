// Where the landing's particle field draws its form. Shared by the WebGL field and the static
// poster, without three.js, so the poster can take the field's first place before WebGL loads.

// Camera: a 35° vertical field of view, 5.2 units from the origin. HALF is half the visible
// height at the focal plane, in world units.
export const FOV = (35 * Math.PI) / 180;
export const HALF = Math.tan(FOV / 2) * 5.2;

export type Place = [shift: number, lift: number, scale: number];
export type Word = { top: number; size: number } | null;

// The form at each stage, in world units: the mind, the traces, the ear, the lattice, the seal
// and the ledger. Wide screens centre the mind behind the display type, then move each later
// form away from the copy that describes it; the ear sits right of its copy, so its signal runs
// out towards the edge. Narrow screens keep every form in the upper part of the screen.
export const placements: Record<"wide" | "narrow", Place[]> = {
  wide: [
    [0, 0.04, 1.24],
    [-0.36, 0.5, 0.72],
    [0.62, 0.02, 1.05],
    [1.2, 0.02, 1.12],
    [-1.18, 0.02, 1.34],
    [0, 0.18, 1],
  ],
  narrow: [
    [0, 0.7, 0.88],
    [-0.28, 0.48, 0.56],
    [-0.32, 0.62, 0.62],
    [0, 0.56, 0.78],
    [0, 0.58, 0.9],
    [0, 0.98, 0.62],
  ],
};

export const wide = (width: number, height: number) => width / height > 1.15;

/**
 * The hero's place for a field of width × height CSS pixels. Wide: centred behind the display
 * word; squarer screens get a smaller mind, so the word keeps about as many letters in view.
 * Narrow: seated above the word, whose top (at scroll 0) and font size the page measures. The
 * turning mind is about 1.6 units wide and its body reaches 0.74 units above and below its
 * centre, so its lower edge lands 0.18 em into the letters and its top stays under the masthead.
 */
export function heroPlacement(word: Word, width: number, height: number): Place {
  const [x, y, fit] = placements.wide[0] as Place;
  if (wide(width, height)) return [x, y, fit * Math.min(1, Math.max(0.82, width / height / 1.55))];
  if (!word) return placements.narrow[0] as Place;
  const unit = height / (2 * HALF);
  const edge = word.top + 0.18 * word.size;
  const byWidth = Math.min(1.04 * width, 0.62 * height) / (1.6 * unit);
  const byRoom = Math.max(0, edge - 70) / (1.48 * unit);
  const scale = Math.max(0.45, Math.min(byWidth, byRoom, 1.5));
  return [0, (height / 2 - (edge - 0.74 * scale * unit)) / unit, scale];
}

/** Eases between the places for the stages either side of `stage`. */
export function placement(stage: number, list: Place[]): Place {
  const last = list.length - 1;
  const k = Math.max(0, Math.min(last, Math.floor(stage)));
  const from = list[k] as Place;
  const to = list[Math.min(last, k + 1)] as Place;
  const x = Math.max(0, Math.min(1, stage - k));
  const e = x * x * (3 - 2 * x);
  return [0, 1, 2].map((i) => from[i] + (to[i] - from[i]) * e) as Place;
}

/**
 * The story position: 0 at the hero. Each mark morphs the field into the next stage while it
 * rises from 75% to 15% down the screen, then holds.
 */
export function storyStage(marks: HTMLElement[]) {
  let stage = 0;
  for (const mark of marks) {
    const top = mark.getBoundingClientRect().top;
    stage += Math.min(1, Math.max(0, (innerHeight * 0.75 - top) / (innerHeight * 0.6)));
  }
  return stage;
}

/*
 * The big number is a row of wheels, each carrying 0-9, a point and a comma. Changing the number turns the
 * wheels; it is never replaced. Wheels are counted from the decimal point, so 2.00 → 10.00 turns the units
 * wheel and opens a new one on the left, and nothing jumps sideways. There are enough of them for every
 * amount that Stellar can hold, down to the last stroop.
 *
 * Widths are the advance widths of Lexend Giga at weight 250, in em. If you change that font, measure them
 * again (canvas measureText at 1000px, divided by 1000), or the wheels will crop or drift.
 */
const ROW = "0123456789.,";
const WIDTH: Record<string, number> = {
  0: 0.736,
  1: 0.53,
  2: 0.675,
  3: 0.661,
  4: 0.708,
  5: 0.675,
  6: 0.713,
  7: 0.59,
  8: 0.711,
  9: 0.675,
  ".": 0.407,
  ",": 0.375,
};
/** empty space on the left of each first digit, so the number lines up with the text above and below it */
const BEARING: Record<string, number> = {
  0: 0.079,
  1: 0.112,
  2: 0.084,
  3: 0.059,
  4: 0.064,
  5: 0.079,
  6: 0.094,
  7: 0.047,
  8: 0.091,
  9: 0.082,
};

/** wheels before the point, commas included, and after it */
const WHOLE = 15;
const PART = 7;

/** What every wheel carries, one character per line. */
export const STRIP = ROW.split("").join("\n");

export interface Wheel {
  /** width in em: 0 when the wheel is not in use */
  w: number;
  /** how far the strip is turned, in % of its height */
  y: number;
  comma: boolean;
}

export interface Figure {
  wheels: Wheel[];
  /** width of the whole number in em */
  em: number;
  bearing: number;
}

/** An empty text closes every wheel: that is a number nobody knows yet. */
export function figure(text: string): Figure {
  const [whole = "", part = ""] = text.split(".");
  const point = text.includes(".") ? "." : "";
  const chars = [
    ...Array<string>(Math.max(0, WHOLE - whole.length)).fill(""),
    ...whole,
    point,
    ...part,
    ...Array<string>(Math.max(0, PART - part.length)).fill(""),
  ];
  let em = 0;
  const wheels = chars.map((c) => {
    const w = c === "" ? 0 : WIDTH[c];
    em += w;
    return { w, y: c === "" ? 0 : -((ROW.indexOf(c) / ROW.length) * 100), comma: c === "," };
  });
  return { wheels, em, bearing: BEARING[text[0]] ?? 0.06 };
}

import { encode } from "uqr";

export interface Modules {
  /** modules per side */
  n: number;
  /** dark modules as [column, row], in the order the points take them */
  cells: [number, number][];
}

/** The dark modules of a QR code, shuffled so the points arrive all over the code at once. */
export function modules(text: string): Modules {
  const { size: n, data } = encode(text, { ecc: "M", border: 0 });
  const order = (i: number) => {
    const v = Math.sin(i * 91.7) * 43758.5;
    return v - Math.floor(v);
  };
  const cells = data
    .flatMap((row, y) => row.flatMap((dark, x) => (dark ? [[x, y] as [number, number]] : [])))
    .map((cell, i) => ({ cell, at: order(i) }))
    .sort((a, b) => a.at - b.at)
    .map(({ cell }) => cell);
  return { n, cells };
}

/** The same modules as one SVG path, one unit per module. */
export const path = (m: Modules) => m.cells.map(([x, y]) => `M${x} ${y}h1v1h-1z`).join("");

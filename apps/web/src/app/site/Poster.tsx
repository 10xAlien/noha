import { mindPoints } from "./mind";

// A still of the particle mind for the first paint, reduced motion and browsers without WebGL.
const layers = (() => {
  const points = mindPoints(900);
  const paths = ["", "", "", ""];
  const [cy, sy] = [Math.cos(0.6), Math.sin(0.6)];
  const [cp, sp] = [Math.cos(0.12), Math.sin(0.12)];
  for (let i = 0; i < points.length; i += 3) {
    const [x0 = 0, y0 = 0, z0 = 0] = points.subarray(i, i + 3);
    const y1 = cp * y0 + sp * z0;
    const z1 = -sp * y0 + cp * z0;
    const x = cy * x0 + sy * z1;
    const z = -sy * x0 + cy * z1;
    const k = 5.2 / (5.2 - z);
    const layer = i % 7 === 0 ? 3 : z > 0.3 ? 2 : z > -0.3 ? 1 : 0;
    paths[layer] += `M${Math.round(x * k * 1000)} ${Math.round(-y1 * k * 1000)}h0`;
  }
  return paths;
})();
const strokes = [
  ["6", "0.3"],
  ["7.5", "0.5"],
  ["9", "0.78"],
  ["8", "0.7"],
];

export function Poster() {
  return (
    <svg className="nx-poster" viewBox="-1250 -1050 2500 2250" aria-hidden="true">
      {layers.map((d, i) => (
        <path
          key={strokes[i]?.[0]}
          d={d}
          className={i === 3 ? "accent" : undefined}
          strokeWidth={strokes[i]?.[0]}
          strokeOpacity={strokes[i]?.[1]}
        />
      ))}
    </svg>
  );
}

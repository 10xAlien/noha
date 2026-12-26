import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { height, lanesAt, reveal } from "./lanes";
import { poseFor } from "./poses";
import { NohaSignal } from "./signal";

/** The line that the field's shader draws, as a function. */
function shader(): (s: Record<"x" | "y" | "z" | "w", number>, t: number) => number[] {
  const file = readFileSync(new URL("../app/site/particles.ts", import.meta.url), "utf8");
  const [, body = ""] = file.match(/vec3 trace\(vec4 s, float t\) \{([\s\S]*?)\n\}/) ?? [];
  const { sin, exp, floor } = Math;
  const fract = (v: number) => v - floor(v);
  const mod = (v: number, by: number) => v - by * floor(v / by);
  const vec3 = (...v: number[]) => v;
  const run = new Function(
    "s",
    "t",
    "sin, exp, floor, fract, mod, vec3",
    body.replace(/float /g, "let "),
  );
  return (s, t) => run(s, t, sin, exp, floor, fract, mod, vec3);
}

/** The points of the drawing when the landing page has scrolled this far. */
function points(w: number, h: number, scrolled: number, t = 8.2) {
  const drawn: [x: number, y: number][] = [];
  const pen: object = new Proxy(
    {},
    {
      get: (_, name) => (name === "arc" ? (x: number, y: number) => drawn.push([x, y]) : () => pen),
      set: () => true,
    },
  );
  const signal = new NohaSignal({ getContext: () => pen } as unknown as HTMLCanvasElement);
  const pose = poseFor("landing", {
    w,
    h,
    scrolled,
    words: h,
    allowance: 1,
    agentLeft: 1,
    revoked: false,
    beating: false,
    dock: null,
  });
  signal.size(w, h);
  signal.lanes = lanesAt(w, h);
  signal.set(pose);
  drawn.length = 0;
  signal.still(t);
  return { drawn, pose };
}

test("the shell and the story draw the same four waves", () => {
  const trace = shader();
  for (const t of [0, 8.2, 41.7, 600])
    for (let lane = 0; lane < 4; lane++)
      for (let u = 0; u < 1; u += 0.01) {
        const [x = 0, y = 0] = trace({ x: (lane + 0.5) / 4, y: u, z: 0.5, w: 0.5 }, t);
        expect(height(lane, (x - 0.5) / 2.1, t)).toBeCloseTo(y, 3);
      }
});

test.each([
  [1440, 900],
  [768, 1024],
  [390, 844],
])("at %i × %i the brain pours into those waves, a quarter into each", (w, h) => {
  const { x, y, k } = lanesAt(w, h);
  /** Which wave a point lies on, if any. */
  const lane = ([px, py]: [number, number]) => {
    const along = ((px - x) / k - 0.5) / 2.1;
    return [0, 1, 2, 3].findIndex(
      (lane) => Math.abs(y - height(lane, along, 8.2) * k - py) < 0.02 * k,
    );
  };
  const share = (scrolled: number) => {
    const { drawn } = points(w, h, scrolled);
    return [0, 1, 2, 3].map((n) => drawn.filter((p) => lane(p) === n).length / drawn.length);
  };
  const all = (scrolled: number) => share(scrolled).reduce((a, b) => a + b);
  expect(all(0)).toBeLessThan(0.3);
  expect(all(0.6)).toBeGreaterThan(all(0));
  expect(all(0.9)).toBeGreaterThan(0.85);
  for (const quarter of share(0.9)) expect(quarter).toBeGreaterThan(0.18);
});

test("at the top the brain is whole, and at the end the story draws the waves alone", () => {
  const { drawn, pose } = points(1440, 900, 0);
  const { cx = 0, cy = 0, r = 0 } = pose;
  expect(drawn.length).toBeGreaterThan(1500);
  for (const [x, y] of drawn) {
    expect(Math.abs(x - cx)).toBeLessThan(r * 1.15);
    expect(y).toBeGreaterThan(cy - r * 0.85);
    expect(y).toBeLessThan(cy + r * 1.45);
  }
  expect(points(1440, 900, 1).drawn).toEqual([]);
  expect([0, 0.8, 1].map(reveal)).toEqual([0, 0, 1]);
});

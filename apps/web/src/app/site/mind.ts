// Seeded points for the landing's mind, shared by the WebGL field and its static poster.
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

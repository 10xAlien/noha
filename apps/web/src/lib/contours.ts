// One clock per visible illustration. Resume from its last phase after scrolling or tab changes.
export function animateContours(
  svg: SVGSVGElement,
  render: (seconds: number, delta: number) => void,
  reset: () => void,
) {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let visible = false;
  let frame = 0;
  let elapsed = 0;
  let last = 0;
  function tick(now: number) {
    const delta = last ? Math.min(0.05, (now - last) / 1000) : 0;
    last = now;
    elapsed += delta;
    render(elapsed, delta);
    frame = requestAnimationFrame(tick);
  }
  function update() {
    cancelAnimationFrame(frame);
    last = 0;
    if (reduced.matches) {
      elapsed = 0;
      reset();
    } else if (visible && !document.hidden) frame = requestAnimationFrame(tick);
  }
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    update();
  });
  observer.observe(svg);
  document.addEventListener("visibilitychange", update);
  reduced.addEventListener("change", update);
  return () => {
    observer.disconnect();
    document.removeEventListener("visibilitychange", update);
    reduced.removeEventListener("change", update);
    cancelAnimationFrame(frame);
  };
}

const bearings = Array.from({ length: 180 }, (_, i) => {
  const angle = (i * Math.PI) / 90;
  return { angle, x: Math.cos(angle), y: Math.sin(angle) };
});

export function sampleContour(signal: readonly number[]) {
  const n = signal.length;
  return bearings.map((_, i) => {
    if (!n) return 0;
    const index = (i * n) / bearings.length;
    const left = Math.floor(index);
    const blend = (1 - Math.cos((index - left) * Math.PI)) / 2;
    const value = signal[left] * (1 - blend) + signal[(left + 1) % n] * blend;
    return Math.max(-8, Math.min(8, value * 0.34));
  });
}

// Traveling lobes change shape independently of the measured displacement. Limit the
// combined excursion to less than half a channel gap so adjoining traces stay separate.
export function contour(i: number, time: number, signal?: number[]) {
  const phase = time * [1.12, -0.83, 0.71, -0.58][i] + i * 1.7;
  const breath = 1.6 * Math.sin(phase * 1.35);
  let points = "";
  for (let j = 0; j < bearings.length; j++) {
    const { angle, x, y } = bearings[j];
    const drift =
      4.4 * Math.sin(3 * angle + phase) +
      3.2 * Math.cos(5 * angle - phase * 1.35) +
      1.8 * Math.sin(2 * angle - phase * 0.83);
    const r = 82 + i * 22 + 10 * Math.tanh((breath + drift + (signal?.[j] ?? 0)) / 10);
    points += `${(160 + x * r).toFixed(2)},${(160 + y * r).toFixed(2)} `;
  }
  return points;
}

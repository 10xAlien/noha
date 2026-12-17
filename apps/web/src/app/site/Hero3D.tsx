"use client";
import { useEffect, useRef } from "react";

// Project the four depth planes and the floor into a common 760-unit view box.
const channels = ["AF7", "AF8", "TP9", "TP10"];
const rings = channels.map((name, i) => {
  const depth = 118 - i * 74;
  const radius = ((206 - i * 24) * 1600) / (1600 - depth);
  const center = 276 + i * (78 - 6 * i);
  const traces = [0, 1, 2].map(
    (trail) =>
      `${Array.from({ length: 240 }, (_, j) => {
        const a = (j * Math.PI) / 120;
        const wobble = 3 * Math.sin(13 * a + i) + 2 * Math.cos(21 * a + i) + 1.5 * Math.sin(32 * a);
        const r = radius + wobble;
        const vertical = 2.5 * Math.cos(11 * a + i) + 1.6 * Math.sin(24 * a + i);
        return `${j === 0 ? "M" : "L"}${(380 + Math.cos(a) * r).toFixed(1)} ${(center + 9 * trail + Math.sin(a) * r * 0.51 + vertical).toFixed(1)}`;
      }).join("")}Z`,
  );
  return { name, depth, center, radius, traces };
});
const floor = Array.from({ length: 18 }, (_, row) => {
  const y = 30 * (row - 8.5);
  const perspective = 1 + y / 1800;
  return Array.from({ length: 19 }, (_, col) => 30 * (col - 9))
    .filter((x) => Math.hypot(x, y) <= 280)
    .map((x) => ({
      x: Math.round(380 + x * perspective * 0.89),
      y: Math.round(488 + 0.58 * y * perspective),
      r: perspective,
    }));
}).flat();
export function Hero3D({ interactive = false }: { interactive?: boolean }) {
  const ref = useRef<SVGSVGElement>(null);
  useEffect(() => {
    const svg = ref.current;
    if (!svg || !interactive) return;
    const reduced = matchMedia("(prefers-reduced-motion: reduce), (hover: none)");
    const planes = svg.querySelectorAll("g[data-depth]");
    let visible = false,
      frame = 0,
      x = 0,
      y = 0,
      tx = 0,
      ty = 0,
      dx = 0,
      dy = 0;
    function render(time: number) {
      dx += (120 * (tx - x) - 20 * dx) / 60;
      dy += (120 * (ty - y) - 20 * dy) / 60;
      x += dx / 60;
      y += dy / 60;
      const blink = Math.max(0, 1 - Math.abs((time % 8000) - 4000) / 240);
      planes.forEach((plane) => {
        const depth = Number(plane.getAttribute("data-depth"));
        const scale = 1 + Math.sin((time * Math.PI) / 2500 + depth / 90) * 0.012 - 0.03 * blink;
        const offset = depth > 0 ? blink * 9 : 0;
        plane.setAttribute(
          "transform",
          `translate(${380 + depth * x * 0.25} ${380 + depth * y * 0.14 + offset}) scale(${scale} ${scale * (1 + y * 0.08)}) skewY(${x * 4}) translate(-380 -380)`,
        );
      });
      frame = requestAnimationFrame(render);
    }
    function update() {
      cancelAnimationFrame(frame);
      if (!reduced.matches && visible && !document.hidden) frame = requestAnimationFrame(render);
      else if (reduced.matches) for (const plane of planes) plane.removeAttribute("transform");
    }
    function tilt(e: PointerEvent) {
      if (e.pointerType === "touch") return;
      tx = (e.clientX / innerWidth) * 2 - 1;
      ty = (e.clientY / innerHeight) * 2 - 1;
    }
    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      update();
    });
    observer.observe(svg);
    window.addEventListener("pointermove", tilt);
    document.addEventListener("visibilitychange", update);
    reduced.addEventListener("change", update);
    return () => {
      observer.disconnect();
      window.removeEventListener("pointermove", tilt);
      document.removeEventListener("visibilitychange", update);
      reduced.removeEventListener("change", update);
      cancelAnimationFrame(frame);
    };
  }, [interactive]);
  return (
    <svg
      ref={ref}
      viewBox="0 0 760 760"
      className="site-object"
      aria-hidden="true"
      fill="currentColor"
    >
      <g data-depth="-178">
        {floor.map((dot) => (
          <circle key={`${dot.x}-${dot.y}`} cx={dot.x} cy={dot.y} r={dot.r} />
        ))}
      </g>
      <path stroke="currentColor" strokeDasharray="2 5" d="M380 254V492" />
      {rings.map(({ name, traces, depth, radius, center }) => (
        <g key={name} data-depth={depth}>
          {traces.map((d, i) => (
            <path
              key={d}
              d={d}
              stroke="currentColor"
              fill="none"
              opacity={[1, 0.8, 0.64][i]}
              strokeWidth={1.45}
            />
          ))}
          <text x={380 + radius + 14} y={center + 4}>
            {name}
          </text>
        </g>
      ))}
    </svg>
  );
}

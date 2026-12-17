"use client";
import { useEffect, useRef } from "react";
import { animateContours } from "@/lib/contours";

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
    if (!svg) return;
    const planes = Array.from(svg.querySelectorAll("g[data-depth]"), (plane) => ({
      plane,
      depth: Number(plane.getAttribute("data-depth")),
    }));
    let x = 0,
      y = 0,
      tx = 0,
      ty = 0;
    function tilt(e: PointerEvent) {
      if (e.pointerType === "touch") return;
      tx = (e.clientX / innerWidth) * 2 - 1;
      ty = (e.clientY / innerHeight) * 2 - 1;
    }
    const stop = animateContours(
      svg,
      (time, dt) => {
        const blend = 1 - Math.exp(-dt * 7);
        x += (tx - x) * blend;
        y += (ty - y) * blend;
        planes.forEach(({ plane, depth }, i) => {
          const phase = time * (0.64 + i * 0.18) + depth / 54;
          const rise = i ? 6 * Math.sin(phase) : 0;
          const sx = i ? 1 + 0.018 * Math.sin(phase * 1.32) : 1;
          const sy = 1 + y * 0.08 + (i ? 0.024 * Math.cos(phase) : 0);
          const skew = x * 4 + (i ? 1.35 * Math.cos(phase * 0.85) : 0);
          plane.setAttribute(
            "transform",
            `translate(${380 + depth * x * 0.25} ${380 + depth * y * 0.14 + rise}) scale(${sx} ${sy}) skewY(${skew}) translate(-380 -380)`,
          );
        });
      },
      () => {
        for (const { plane } of planes) plane.removeAttribute("transform");
      },
    );
    if (interactive) window.addEventListener("pointermove", tilt);
    return () => {
      window.removeEventListener("pointermove", tilt);
      stop();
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

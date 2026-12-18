"use client";
import { useEffect, useId, useRef, useState } from "react";
import { animateContours } from "@/lib/contours";
import { useInteractive } from "./controls";
import { Icon } from "./kit";
import { random } from "./mind";

// An illustration of the match: one closed print per channel, enrolled in ink and the new
// reading in blue. The shapes are drawn from seeds, not from recordings.
const channels = ["AF7", "AF8", "TP9", "TP10"];
const radii = [112, 158, 204, 250];
const depths = [54, 18, -18, -54];
const harmonics = [3, 4, 5, 6, 7, 9];

type Print = { amplitude: number; phase: number }[];
function person(seed: number) {
  const rand = random(seed);
  return channels.map(() =>
    harmonics.map((k) => ({
      amplitude: (5 + rand() * 9) / Math.sqrt(k - 1.5),
      phase: rand() * Math.PI * 2,
    })),
  );
}
// A month later the same person reads a little differently, but the shape holds.
function later(prints: Print[], seed: number) {
  const rand = random(seed);
  return prints.map((print) =>
    print.map(({ amplitude, phase }) => ({
      amplitude: amplitude * (0.88 + rand() * 0.24),
      phase: phase + (rand() - 0.5) * 0.16,
    })),
  );
}
function outline(print: Print, radius: number) {
  const steps = 120;
  let d = "";
  for (let j = 0; j < steps; j++) {
    const a = (j / steps) * Math.PI * 2;
    const r = print.reduce(
      (sum, { amplitude, phase }, n) => sum + amplitude * Math.sin((harmonics[n] ?? 3) * a + phase),
      radius,
    );
    d += `${j ? "L" : "M"}${Math.round(Math.cos(a) * r)} ${Math.round(Math.sin(a) * r)}`;
  }
  return `${d}Z`;
}
const owner = person(23);
const shapes = {
  enrolled: owner.map((print, i) => outline(print, radii[i] ?? 0)),
  owner: later(owner, 41).map((print, i) => outline(print, radii[i] ?? 0)),
  other: person(97).map((print, i) => outline(print, radii[i] ?? 0)),
};
const label = (-38 * Math.PI) / 180;

const outcomes = {
  owner: {
    name: "You, a month later",
    verdict: "Unlocks.",
    body: "The new reading lands on the signal you enrolled, so the vault releases your signer.",
  },
  other: {
    name: "Someone else",
    verdict: "Stays locked.",
    body: "Another person’s signal doesn’t line up. The vault never releases the signer.",
  },
} as const;
type Who = keyof typeof outcomes;

export function Match() {
  const ready = useInteractive();
  const group = useId();
  const ref = useRef<SVGSVGElement>(null);
  const [who, setWho] = useState<Who>("owner");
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
        const blend = 1 - Math.exp(-dt * 5);
        x += (tx - x) * blend;
        y += (ty - y) * blend;
        planes.forEach(({ plane, depth }, i) => {
          const phase = time * 0.42 + i * 1.7;
          const turn = 1.8 * Math.sin(phase) * (i % 2 ? -1 : 1);
          const dx = depth * x * 0.16 + 2.4 * Math.sin(phase * 0.8);
          const dy = depth * y * 0.16 + 2.4 * Math.cos(phase * 0.9);
          plane.setAttribute(
            "transform",
            `translate(${dx.toFixed(2)} ${dy.toFixed(2)}) rotate(${turn.toFixed(2)})`,
          );
        });
      },
      () => {
        for (const { plane } of planes) plane.removeAttribute("transform");
      },
    );
    window.addEventListener("pointermove", tilt, { passive: true });
    return () => {
      window.removeEventListener("pointermove", tilt);
      stop();
    };
  }, []);
  const outcome = outcomes[who];
  return (
    <div className="nx-match" data-who={who}>
      <div className="nx-print">
        <svg
          ref={ref}
          viewBox="-300 -300 600 600"
          className="site-object"
          aria-hidden="true"
          fill="none"
        >
          {channels.map((name, i) => {
            const r = radii[i] ?? 0;
            return (
              <g key={name} data-depth={depths[i]}>
                <path className="nx-enrolled" d={shapes.enrolled[i]} />
                <path className="nx-reading" data-try="owner" d={shapes.owner[i]} />
                <path className="nx-reading" data-try="other" d={shapes.other[i]} />
                <text
                  x={Math.round(Math.cos(label) * (r + 18))}
                  y={Math.round(Math.sin(label) * (r + 18))}
                >
                  {name}
                </text>
              </g>
            );
          })}
        </svg>
        <span className="nx-core">
          <Icon name={who === "owner" ? "unlock" : "lock"} />
        </span>
      </div>
      <div className="nx-match-foot">
        <fieldset className="nx-segment" disabled={!ready}>
          <legend>Who is trying to unlock?</legend>
          {(Object.keys(outcomes) as Who[]).map((key) => (
            <label key={key}>
              <input
                type="radio"
                name={group}
                value={key}
                checked={who === key}
                onChange={() => setWho(key)}
              />
              <span>{outcomes[key].name}</span>
            </label>
          ))}
        </fieldset>
        <p className="nx-verdict" aria-live="polite">
          <b>{outcome.verdict}</b> {outcome.body}
        </p>
        <small>Illustration · white is the enrolled signal, color is the new reading</small>
      </div>
    </div>
  );
}

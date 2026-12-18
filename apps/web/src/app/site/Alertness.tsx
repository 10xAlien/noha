"use client";
import { useId, useState } from "react";
import { useInteractive } from "./controls";
import { Icon } from "./kit";

// An illustration of the engine's wake gate. The waves are drawn, not recorded.
const period = 480;
function wave(parts: [amplitude: number, cycles: number, phase: number][]) {
  let d = "";
  for (let x = 0; x <= period * 2; x += 4) {
    const y = parts.reduce(
      (sum, [a, n, p]) => sum + a * Math.sin((2 * Math.PI * n * x) / period + p),
      0,
    );
    d += `${x ? "L" : "M"}${x} ${(48 - y).toFixed(1)}`;
  }
  return d;
}
const states = {
  Awake: {
    icon: "lock-keyhole-minimalistic-unlocked",
    title: "Signing allowed",
    body: "Two 30-second windows read awake, so the vault can unlock and sign.",
    path: wave([
      [6, 12, 0],
      [4, 19, 1],
      [2.5, 31, 2],
    ]),
  },
  Drowsy: {
    icon: "lock-keyhole-minimalistic",
    title: "Signing paused",
    body: "The wake check reads drowsy. The vault refuses to unlock or sign.",
    path: wave([
      [14, 6, 0],
      [5, 11, 1],
      [2, 23, 0.5],
    ]),
  },
  Asleep: {
    icon: "lock-keyhole-minimalistic",
    title: "Locked",
    body: "Asleep reads as locked. Without a fresh heartbeat, the account refuses owner payments after 90 seconds.",
    path: wave([
      [24, 2, 0],
      [9, 3, 1],
      [3, 17, 0],
    ]),
  },
} as const;
type State = keyof typeof states;

export function Alertness() {
  const ready = useInteractive();
  const group = useId();
  const [state, setState] = useState<State>("Awake");
  const shown = states[state];
  return (
    <div className="site-panel nx-alert" data-state={state}>
      <div className="site-between">
        <span className="site-tag">Illustration · not a recording</span>
        <fieldset className="nx-segment" disabled={!ready}>
          <legend>Wake state</legend>
          {(Object.keys(states) as State[]).map((name) => (
            <label key={name}>
              <input
                type="radio"
                name={group}
                value={name}
                checked={state === name}
                onChange={() => setState(name)}
              />
              <span>{name}</span>
            </label>
          ))}
        </fieldset>
      </div>
      <svg
        className="nx-wave"
        viewBox={`0 0 ${period} 96`}
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <path d={shown.path} />
      </svg>
      <div className="nx-status" aria-live="polite">
        <span className="site-orb">
          <Icon name={shown.icon} />
        </span>
        <div>
          <b>{shown.title}</b>
          <p>{shown.body}</p>
        </div>
      </div>
    </div>
  );
}

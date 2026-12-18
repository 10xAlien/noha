"use client";
import { useId, useState } from "react";
import { useInteractive } from "./controls";
import { Icon } from "./kit";

// An illustration of the engine's wake gate and the account's heartbeat window.
// The waves are drawn, not recorded.
const period = 480;
function wave(parts: [amplitude: number, cycles: number, phase: number][]) {
  let d = "";
  for (let x = 0; x <= period * 2; x += 4) {
    const y = parts.reduce(
      (sum, [a, n, p]) => sum + a * Math.sin((2 * Math.PI * n * x) / period + p),
      0,
    );
    d += `${x ? "L" : "M"}${x} ${(60 - y).toFixed(1)}`;
  }
  return d;
}
const states = {
  Awake: {
    title: "Signing allowed",
    body: "Two 30-second windows read awake, so the vault can unlock and sign.",
    path: wave([
      [7, 12, 0],
      [5, 19, 1],
      [3, 31, 2],
    ]),
  },
  Drowsy: {
    title: "Signing paused",
    body: "The wake check reads drowsy. The vault refuses to unlock or sign.",
    path: wave([
      [16, 6, 0],
      [6, 11, 1],
      [2.5, 23, 0.5],
    ]),
  },
  Asleep: {
    title: "Locked",
    body: "Asleep reads as locked. The vault refuses to unlock or sign.",
    path: wave([
      [28, 2, 0],
      [10, 3, 1],
      [3, 17, 0],
    ]),
  },
} as const;
type State = keyof typeof states;
const flat = wave([[0.6, 40, 0]]);

export function Presence() {
  const ready = useInteractive();
  const group = useId();
  const [state, setState] = useState<State>("Awake");
  const [wearing, setWearing] = useState(true);
  const shown = states[state];
  const open = wearing && state === "Awake";
  return (
    <div className="nx-monitor" data-state={wearing ? state : "Off"}>
      <div className="site-between">
        <small>MOCK · Illustration, not a recording</small>
        <span className="nx-light">{wearing ? state : "No signal"}</span>
      </div>
      <svg
        className="nx-wave"
        viewBox={`0 0 ${period} 120`}
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        <path d={wearing ? shown.path : flat} />
      </svg>
      <div className="nx-status" aria-live="polite">
        <span className="nx-lock">
          <Icon name={open ? "unlock" : "lock"} />
        </span>
        <div>
          <b>{wearing ? shown.title : "Spending paused"}</b>
          <p>
            {wearing
              ? `${shown.body} ${open ? "Each signed heartbeat keeps owner payments open for 90 seconds." : ""}`
              : "After 90 seconds without a heartbeat, the contract refuses the transfer. Only a fresh signed heartbeat can reopen the window."}
          </p>
        </div>
      </div>
      <div className="nx-controls">
        <fieldset className="nx-segment" disabled={!ready || !wearing}>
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
        <button
          type="button"
          role="switch"
          className="nx-switch"
          disabled={!ready}
          aria-checked={wearing}
          onClick={() => setWearing(!wearing)}
        >
          <i aria-hidden="true" />
          Wearing headset
        </button>
      </div>
    </div>
  );
}

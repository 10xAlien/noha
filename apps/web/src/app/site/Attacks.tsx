"use client";
import { useState } from "react";
import { useInteractive } from "./controls";
import { Icon, Receipt } from "./kit";

// The hosted wallet's ten Attack Lab checks, as described in the README.
const path = ["Sensor", "Identity", "Key", "Account"] as const;
type Kind = "Local" | "Testnet" | "Simulated";
const attacks: {
  icon: string;
  name: string;
  kind: Kind;
  body: string;
  stop: (typeof path)[number];
  receipt?: "invalid" | "expired";
}[] = [
  {
    icon: "user-cross",
    name: "Impostor",
    kind: "Local",
    body: "Another participant’s recording tries to open the vault. The match fails.",
    stop: "Identity",
  },
  {
    icon: "repeat",
    name: "Replayed EEG",
    kind: "Local",
    body: "The enrollment recording comes back as a new reading. The browser rejects it.",
    stop: "Identity",
  },
  {
    icon: "soundwave",
    name: "Synthetic EEG",
    kind: "Local",
    body: "A zero feature vector stands in for a brain signal. The browser rejects it.",
    stop: "Sensor",
  },
  {
    icon: "pulse",
    name: "Edited signal",
    kind: "Local",
    body: "Reordered features pose as a fresh reading. The browser rejects them.",
    stop: "Sensor",
  },
  {
    icon: "lock-keyhole-minimalistic",
    name: "Locked device",
    kind: "Local",
    body: "A payment arrives after the vault locks. The vault refuses to sign.",
    stop: "Key",
  },
  {
    icon: "database",
    name: "Helper integrity",
    kind: "Local",
    body: "Someone changes the encrypted record on the device. The browser rejects it.",
    stop: "Key",
  },
  {
    icon: "pen-new-square",
    name: "Forged signature",
    kind: "Testnet",
    body: "An altered ML-DSA signature reaches Stellar. The verifier rejects it.",
    stop: "Account",
    receipt: "invalid",
  },
  {
    icon: "history",
    name: "Signature replay",
    kind: "Testnet",
    body: "A second invocation reuses authorization that was already consumed. It fails.",
    stop: "Account",
  },
  {
    icon: "stopwatch",
    name: "Stale heartbeat",
    kind: "Testnet",
    body: "A signed transfer arrives outside the 90-second window. The contract refuses it.",
    stop: "Account",
    receipt: "expired",
  },
  {
    icon: "atom",
    name: "Quantum break",
    kind: "Simulated",
    body: "An attacker controls the fee payer. That key alone can’t authorize a wallet payment.",
    stop: "Account",
  },
];
const notes: Record<Kind, string> = {
  Local:
    "Checked in your browser. The wallet then submits a heartbeat without valid owner authorization, and the ledger records it as failed.",
  Testnet: "A real attempt against your own testnet account. The refusal is a ledger receipt.",
  Simulated: "Assumes a compromised fee payer. No real key is exposed.",
};

export function Attacks() {
  const ready = useInteractive();
  const [current, setCurrent] = useState(6);
  const attack = attacks[current] ?? attacks[0];
  if (!attack) return null;
  return (
    <div className="nx-attacks">
      <fieldset className="nx-cases">
        <legend>Choose an attack</legend>
        {attacks.map((item, i) => (
          <button
            key={item.name}
            type="button"
            disabled={!ready}
            aria-pressed={i === current}
            onClick={() => setCurrent(i)}
          >
            <Icon name={item.icon} />
            {item.name}
            <small>{item.kind}</small>
          </button>
        ))}
      </fieldset>
      <div className="site-panel nx-case" aria-live="polite">
        <div className="site-between">
          <small>
            {attack.kind} · {current + 1} of {attacks.length}
          </small>
          <span className="site-tag nx-blocked">
            <Icon name="shield-check" /> Blocked
          </span>
        </div>
        <h3>{attack.name}</h3>
        <p>{attack.body}</p>
        <ol className="nx-path" aria-label="Where it stops">
          {path.map((step) => (
            <li key={step} aria-current={step === attack.stop ? "step" : undefined}>
              {step}
            </li>
          ))}
        </ol>
        <p className="nx-note">{notes[attack.kind]}</p>
        {attack.receipt ? (
          <div className="site-between nx-receipt">
            <span>
              <Icon name="check-circle" /> Archived testnet receipt · FAILED
            </span>
            <Receipt kind={attack.receipt} />
          </div>
        ) : null}
      </div>
    </div>
  );
}

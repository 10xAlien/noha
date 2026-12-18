"use client";

import { useEffect, useState } from "react";
import { Button, Chip, GlassPanel, Heading, Logo } from "@/components/ui";
import tracks from "./bands.json";
import "../site/site.css";
import "../site/charts.css";
import s from "./demo.module.css";

const tabs = ["Payment", "Attack Lab", "Agent guardrails", "Evidence"] as const;
const receipts = [
  ["Muse v4 heartbeat", "e9bf089563ce79d39f5dab9f330b8cb99f9789effa6f0d1e8a3355d5018adf4a"],
  [
    "Muse v4 payment · 0.10 test XLM",
    "61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f",
  ],
  ["Muse v3 heartbeat", "59fbdbc4681c95b15fba3600100223c01507d30ebdbe2d879236235682fbd1c7"],
  [
    "Muse v3 payment · 0.25 test XLM",
    "0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc",
  ],
  ["Late payment · rejected", "15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910"],
  [
    "Invalid signature · rejected",
    "fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8",
  ],
  ["Agent escalation", "c303ce9f6cd4c1296f157eaabd6e0e0db769769ebb25e9307f0a330f0f87c4c6"],
  ["Agent revoked", "44018abb14325b7cf41e9b390db5ba9d7d761a2a351fbde20b6a997014696c5d"],
];
const stages = [
  "Enroll the owner",
  "Unlock the vault",
  "Approve with your mind",
  "Payment recorded",
];
const notes = [
  "Follow the recorded enrollment from Visit 2. Your practice profile lasts until you leave this page.",
  "Choose a return signal. Only the owner can unlock while awake with the headset on.",
  "Review 25.00 simulated XLM to Ada. Try taking off the headset before approval.",
  "The simulated balance changed by 25.00 XLM. Explore Evidence for the separate Stellar testnet transactions.",
];

export default function Demo() {
  const [frame, setFrame] = useState(0);
  const [playing, play] = useState(true);
  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(() => setFrame((index) => index + 1), 1000);
    return () => clearInterval(timer);
  }, [playing]);
  const [step, advance] = useState(0);
  const [tab, pick] = useState(0);
  const [alertness, change] = useState("Awake");
  const [on, wear] = useState(true);
  const [owner, select] = useState("Owner");
  const [age, adjust] = useState(91);
  const [revoked, revoke] = useState(false);
  const [amount, setAmount] = useState(86);
  const [until, setUntil] = useState(0);
  const [now, tick] = useState(0);
  useEffect(() => {
    const view = new URLSearchParams(window.location.search).get("view");
    pick(view === "attacks" ? 1 : view === "agents" ? 2 : view === "transparency" ? 3 : 0);
  }, []);
  useEffect(() => {
    if (step !== 2) return;
    const timer = setInterval(() => tick(Date.now()), 500);
    return () => clearInterval(timer);
  }, [step]);
  const track = tracks[Math.min(step, 2)];
  const bands = track[frame % track.length];
  const ready = on && owner === "Owner" && alertness === "Awake";
  const seconds = Math.max(0, Math.ceil((until - now) / 1000));
  useEffect(() => {
    if (step === 2 && (!ready || !seconds)) advance(1);
  }, [step, ready, seconds]);
  function next() {
    if (step === 3) {
      select("Owner");
      change("Awake");
      wear(true);
      setUntil(0);
      advance(0);
      return;
    }
    if (!ready) return;
    if (step === 1) {
      const time = Date.now();
      tick(time);
      setUntil(time + 90000);
    }
    if (step === 2 && Date.now() >= until) {
      advance(1);
      return;
    }
    advance(step + 1);
  }

  return (
    <main className={s.shell}>
      <header>
        <Logo />
        <Chip tone="info" icon="test-tube">
          MOCK · Wallet · Replayed EEG
        </Chip>
      </header>
      <div className={s.heading}>
        <h1>Neural Console</h1>
        <p>
          Watch recorded Muse 2 band power. The wallet, wake and identity controls are simulated. No
          keys or funds are used.
        </p>
      </div>
      <nav aria-label="Explore Noha">
        {tabs.map((name, index) => (
          <Button
            key={name}
            aria-pressed={tab === index}
            variant={tab === index ? "primary" : "secondary"}
            onClick={() => pick(index)}
          >
            {name}
          </Button>
        ))}
      </nav>
      {tab === 0 && (
        <div className={s.grid}>
          <GlassPanel className={s.panel}>
            <Heading
              as="h2"
              eyebrow="HEROIC · Muse 2 · Participant 5"
              title={
                ["Visit 2 · Enrollment", "Visit 4 A · Unlock", "Visit 4 B · Payment"][
                  Math.min(step, 2)
                ]
              }
            />
            <section className={s.bands} aria-label="Relative band power across four channels">
              {["Delta", "Theta", "Alpha", "Beta", "Gamma"].map((band, i) => (
                <div key={band}>
                  <span>{band}</span>
                  <progress max="100" value={bands[i]} aria-label={band} />
                  <span>{bands[i].toFixed(1)}%</span>
                </div>
              ))}
            </section>
            <div className={s.row}>
              <a href="https://doi.org/10.5281/zenodo.11493897">
                Adapted from R. Sugden · CC BY 4.0
              </a>
              <Button aria-pressed={!playing} onClick={() => play(!playing)}>
                {playing ? "Pause" : "Resume"}
              </Button>
            </div>
            <label>
              Return signal
              <select
                disabled={step === 0 || step === 3}
                value={owner}
                onChange={(e) => select(e.target.value)}
              >
                <option>Owner</option>
                <option>Other person</option>
              </select>
            </label>
            <label>
              Alertness
              <select value={alertness} onChange={(e) => change(e.target.value)}>
                <option>Awake</option>
                <option>Drowsy</option>
                <option>Asleep</option>
              </select>
            </label>
            <Button aria-pressed={on} onClick={() => wear(!on)}>
              {on ? "Remove headset" : "Put on headset"}
            </Button>
          </GlassPanel>
          <GlassPanel className={s.panel}>
            <div className={s.row}>
              <span>Simulated wallet</span>
              <Chip tone={step === 2 && ready ? "present" : "neutral"}>
                {step === 2 && ready ? `Unlocked · ${seconds}s` : "Locked"}
              </Chip>
            </div>
            <strong>{step === 3 ? "475.00" : "500.00"} XLM</strong>
            <progress value={step + 1} max={4} aria-label="Payment progress" />
            <div aria-live="polite">
              <h2>{stages[step]}</h2>
              <p>{notes[step]}</p>
            </div>
            {!ready && step !== 3 && (
              <p role="status">
                {!on ? "Headset removed" : owner !== "Owner" ? "Signal mismatch" : alertness} ·
                Approval blocked
              </p>
            )}
            <Button variant="primary" disabled={step !== 3 && !ready} onClick={next}>
              {step === 3 ? "Start again" : step === 2 ? "Approve 25.00 XLM" : stages[step]}
            </Button>
          </GlassPanel>
        </div>
      )}
      {tab === 1 && (
        <GlassPanel className={s.panel}>
          <Heading
            as="h2"
            eyebrow="Attack Lab · Simulated ledger time"
            title="Can a late payment pass?"
          />
          <label>
            Seconds since heartbeat <b>{age}s</b>
            <input
              type="range"
              min="0"
              max="120"
              value={age}
              onChange={(e) => adjust(Number(e.target.value))}
            />
          </label>
          <h2 aria-live="polite">
            {age <= 90 ? "Presence check passed" : "Blocked · heartbeat expired"}
          </h2>
          <p>
            Move the slider across 90 seconds. A payment at 91 seconds needs a new heartbeat. The
            historical receipt shows an actual rejected payment.
          </p>
          <Button onClick={() => pick(3)}>See testnet receipts</Button>
        </GlassPanel>
      )}
      {tab === 2 && (
        <GlassPanel className={s.panel}>
          <Heading as="h2" eyebrow="Agent guardrails · Simulated purchase" title="Northwind Air" />
          <label>
            Requested amount <b>{amount} XLM</b>
            <input
              type="range"
              min="1"
              max="220"
              value={amount}
              onChange={(e) => setAmount(Number(e.target.value))}
            />
          </label>
          <h2 aria-live="polite">
            {revoked
              ? "Agent revoked"
              : amount > 200
                ? "Blocked · daily limit"
                : amount > 50
                  ? "Needs your approval"
                  : "Within budget"}
          </h2>
          <p>
            Explore a 50 XLM allowance and a 200 XLM daily cap. Revocation blocks both autonomous
            and escalated payments.
          </p>
          <Button onClick={() => revoke(!revoked)}>
            {revoked ? "Reset simulation" : "Revoke agent"}
          </Button>
        </GlassPanel>
      )}
      {tab === 3 && (
        <GlassPanel className={s.panel}>
          <Heading
            as="h2"
            eyebrow="Recorded transactions · Stellar testnet"
            title="Inspect the receipts"
          />
          <p>
            Each Muse payment used a return visit for the heartbeat and transfer, with a separate
            enrollment date. The Guarded agent tests used disposable software keys.
          </p>
          {receipts.map(([label, hash]) => (
            <a
              className={s.row}
              href={`https://stellar.expert/explorer/testnet/tx/${hash}`}
              key={hash}
            >
              {label}
              <code>
                {hash.slice(0, 8)}…{hash.slice(-6)}
              </code>
            </a>
          ))}
          <a href="/site/research">Explore the public EEG results</a>
        </GlassPanel>
      )}
      <footer>
        <a href="/site">About Noha</a>
        <a href="/site/developers">Run with EEG locally</a>
      </footer>
    </main>
  );
}

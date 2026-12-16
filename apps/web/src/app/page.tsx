"use client";

import { useState } from "react";
import { mock, useEngine } from "../lib/engine";

const electrodes = ["AF7", "AF8", "TP9", "TP10"] as const;

/** Temporary protocol viewer for the platform bootstrap. */
export default function Preview() {
  const { connection, latest, recent } = useEngine();
  const system = latest["system.mode"];
  const presence = latest["presence.state"];
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [paused, setPaused] = useState<typeof recent>();
  async function run(action: () => Promise<unknown>) {
    setError("");
    setBusy(true);
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Action failed");
    } finally {
      setBusy(false);
    }
  }
  return (
    <main>
      <header>
        <strong>Noha</strong>
        <span role="status">
          {system
            ? system.mode === "replay"
              ? "REPLAYED"
              : system.mode.toUpperCase()
            : connection}
        </span>
      </header>
      <h1>Engine monitor</h1>
      <p>{system?.labels.join(" · ") ?? "Waiting for the local service on port 8787…"}</p>
      <section>
        <h2>Signal quality</h2>
        <div className="contacts">
          {electrodes.map((ch) => {
            const quality = latest["eeg.quality"]?.perChannel[ch];
            return (
              <div key={ch}>
                <label htmlFor={ch}>
                  {system?.mode === "replay" && ch.startsWith("TP")
                    ? `${ch.replace("TP", "T")} proxy`
                    : ch}
                </label>
                <b>{quality === undefined ? "—" : `${Math.round(quality * 100)}%`}</b>
                <meter id={ch} value={quality ?? 0} max={1} />
              </div>
            );
          })}
        </div>
      </section>
      {system?.mode === "mock" && (
        <section>
          <div className="row">
            <h2>Mock controls</h2>
            <output>
              {presence?.state} {presence?.reason?.replaceAll("_", " ")}
            </output>
          </div>
          <div className="actions">
            <button disabled={busy} onClick={() => run(mock.challenge)} type="button">
              Simulate blink
            </button>
            <button
              disabled={busy || presence?.state !== "PRESENT"}
              onClick={() => run(mock.transfer)}
              type="button"
            >
              Simulate payment
            </button>
            <button disabled={busy} onClick={() => run(mock.impostor)} type="button">
              Try impostor
            </button>
            <button disabled={busy} onClick={() => run(mock.remove)} type="button">
              Remove headset
            </button>
          </div>
          {error && <p role="alert">{error}</p>}
        </section>
      )}
      <section>
        <div className="row">
          <h2>Event stream</h2>
          <button type="button" onClick={() => setPaused(paused ? undefined : recent)}>
            {paused ? "Resume" : "Pause"}
          </button>
        </div>
        {(paused ?? recent).length === 0 && <p>Waiting for events…</p>}
        <ol>
          {(paused ?? recent).slice(0, 8).map(({ type, ts, data }) => (
            <li key={type + ts + JSON.stringify(data)}>
              <time>{new Date(ts).toISOString().slice(11, 19)} UTC</time>
              <code>{type}</code>
              <samp title={JSON.stringify(data)}>{JSON.stringify(data)}</samp>
            </li>
          ))}
        </ol>
      </section>
      <footer>
        Platform preview · No on-chain activity · Testnet only · Unaudited · Never use real funds
      </footer>
    </main>
  );
}

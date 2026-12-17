"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Chip, GlassPanel, Heading, Logo } from "@/components/ui";
import { engineOrigin } from "@/lib/loopback";
import s from "./live.module.css";

const channels = ["AF7", "AF8", "TP9", "TP10"] as const;
const stages = {
  off: "Connect your headset",
  connecting: "Finding the local stream",
  scanning: "Check all four contacts",
  enrolling: "Rest with your eyes open",
  enrolled: "Ready for review",
  checking: "Hold still with your eyes open",
  blink: "Follow the blink cue",
  verified: "Identity verified",
  locked: "Session locked",
};
type State = {
  phase: keyof typeof stages;
  contact: Record<string, boolean>;
  alertness: "awake" | "drowsy" | "asleep" | "unknown";
  progress: number;
  cue: number | null;
  slot: number | null;
  expiresIn: number;
  retryAfter: number;
  pending: boolean;
  receipt: string | null;
  reason: string | null;
};
type Action = "connect" | "status" | "stop" | "enroll" | "approve" | "confirm";

class ReviewError extends Error {}

async function send(token: string, action: Action, name?: string) {
  const response = await fetch(`${engineOrigin}/live`, {
    method: "POST",
    cache: "no-store",
    headers: { "X-Noha-Session": token, "Content-Type": "application/json" },
    body: JSON.stringify(action === "connect" ? { action, name, consent: true } : { action }),
    keepalive: action === "stop",
    signal: AbortSignal.timeout(3000),
  });
  if (response.status === 404) throw Error("Start the headset engine with make live.");
  const state = await response.json();
  if (response.status === 409 && action !== "connect" && action !== "status") {
    throw new ReviewError(state.error || "Check the headset and review again.");
  }
  if (!response.ok) throw Error(state.error || "Reconnect your headset.");
  return state as State;
}

export default function Live() {
  const [stream, setStream] = useState("");
  const [consent, setConsent] = useState(false);
  const [state, update] = useState<State>();
  const [error, fail] = useState("");
  const [busy, setBusy] = useState(false);
  const token = useRef("");
  const sequence = useRef(0);
  const pending = useRef(false);
  const stop = useCallback(() => {
    const current = token.current;
    token.current = "";
    sequence.current++;
    if (current) void send(current, "stop").catch(() => {});
    pending.current = false;
    setBusy(false);
    setConsent(false);
    update(undefined);
  }, []);
  const act = useCallback(
    async (action: Action, name?: string) => {
      if (action === "connect") token.current = crypto.randomUUID().replaceAll("-", "");
      if (!token.current || (pending.current && action === "status")) return;
      const seq = ++sequence.current;
      pending.current = true;
      if (action !== "status") {
        setBusy(true);
        fail("");
      }
      try {
        const result = await send(token.current, action, name);
        if (seq === sequence.current) update(result);
      } catch (err) {
        if (seq !== sequence.current) return;
        if (err instanceof ReviewError) {
          // A denied request leaves enrollment intact. The next poll refreshes eligibility.
          fail(err.message);
          return;
        }
        stop();
        fail(
          err instanceof Error && err.name === "Error"
            ? err.message
            : "Headset engine offline. Run make live and reconnect.",
        );
      } finally {
        if (seq === sequence.current) {
          pending.current = false;
          setBusy(false);
        }
      }
    },
    [stop],
  );
  useEffect(() => {
    const timer = window.setInterval(() => void act("status"), 180);
    const hide = () => {
      if (document.hidden) stop();
    };
    window.addEventListener("pagehide", stop);
    document.addEventListener("visibilitychange", hide);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("pagehide", stop);
      document.removeEventListener("visibilitychange", hide);
      stop();
    };
  }, [act, stop]);

  const phase = state?.phase ?? "off";
  const awake = state?.alertness === "awake";
  const contact = channels.every((key) => state?.contact[key]) && !state?.retryAfter;
  const clear = awake && contact;
  const blink = phase === "blink";
  return (
    <main className={s.shell} data-ready={awake}>
      <header>
        <Logo />
        <Chip icon="pulse" tone={contact ? "present" : "neutral"}>
          LIVE · Local
        </Chip>
      </header>
      <section>
        <div>
          <h1>Headset console</h1>
          <p>Muse · Local LSL stream · One-session vault</p>
        </div>
        {state && <Button onClick={stop}>Stop and clear</Button>}
      </section>
      <div className={s.grid}>
        <GlassPanel className={s.panel}>
          <Heading as="h2" eyebrow="01 · Signal" title="Electrode contact" />
          <div className={s.contacts}>
            {channels.map((key) => (
              <div key={key} data-ok={!!state?.contact[key]}>
                <span>{key}</span>
                <small>{state?.contact[key] ? "Good" : state ? "Check" : "Offline"}</small>
              </div>
            ))}
          </div>
          <div className={s.row}>
            <b>Alertness estimate</b>
            <Chip tone={awake ? "present" : state ? "challenge" : "neutral"}>
              {state?.alertness ?? "unknown"}
            </Chip>
          </div>
          <p>
            Approval needs four clean channels and two consecutive 30-second awake readings.
            Uncertain readings, drowsiness, sleep or signal loss stop approval.
          </p>
        </GlassPanel>
        <GlassPanel className={s.panel}>
          <div aria-live="polite">
            <Heading as="h2" eyebrow="02 · Identity" title={stages[phase]} />
          </div>
          {!state ? (
            <form
              className={s.form}
              onSubmit={(e) => {
                e.preventDefault();
                if (consent && stream.trim()) void act("connect", stream);
              }}
            >
              <label>
                Local stream name
                <input
                  required
                  autoComplete="off"
                  placeholder="Exact LSL outlet name"
                  value={stream}
                  maxLength={128}
                  onChange={(e) => setStream(e.target.value)}
                />
              </label>
              <label className={s.check}>
                <input
                  type="checkbox"
                  checked={consent}
                  onChange={(e) => setConsent(e.target.checked)}
                />
                I consent to processing my EEG on this computer. Leaving this tab clears my session.
              </label>
              <Button type="submit" variant="primary" disabled={busy || !consent || !stream.trim()}>
                Connect headset
              </Button>
              <p>
                Start your local outlet and run <code>make live</code>. Raw readings stay in memory.
              </p>
            </form>
          ) : (
            <>
              {phase === "scanning" && (
                <>
                  <p>
                    Keep your eyes open for 60 seconds. Your reference lasts until you stop or leave
                    this tab.
                  </p>
                  <Button
                    variant="primary"
                    disabled={busy || !contact || (!awake && state.alertness !== "unknown")}
                    onClick={() => act("enroll")}
                  >
                    Enroll for 60 seconds
                  </Button>
                </>
              )}
              {(phase === "checking" || phase === "enrolling" || blink) && (
                <progress aria-label="Capture progress" value={state.progress} max={1} />
              )}
              {(phase === "checking" || phase === "enrolling") && (
                <small>
                  {Math.ceil((1 - state.progress) * (phase === "checking" ? 20 : 60))}s left
                  {phase === "checking" && " · Three blink cues follow"}
                </small>
              )}
              {blink && (
                <div role="status" className={s.cue}>
                  <small>Cue {state.slot} / 3</small>
                  {state.cue === 1 ? "Blink once" : "Blink twice"}
                </div>
              )}
              {phase === "enrolled" && (
                <p>Approval checks a fresh 20-second reading and three blink cues.</p>
              )}
              {phase === "verified" && (
                <p>Confirm within {state.expiresIn}s to sign this review once.</p>
              )}
              {!!state.retryAfter && <p>Try again in {state.retryAfter}s.</p>}
              {state.reason && <p role="status">{state.reason}</p>}
              {phase === "locked" && <Button onClick={stop}>Clear and reconnect</Button>}
            </>
          )}
          {error && <p role="alert">{error}</p>}
        </GlassPanel>
      </div>
      <GlassPanel className={s.review}>
        <Heading as="h2" eyebrow="03 · Local signing test" title="1.00 XLM to Ada" />
        <p>
          Simulated balance · ML-DSA-44
          <br />
          No network payment
        </p>
        {phase === "verified" && state?.pending ? (
          <Button variant="primary" disabled={busy || !clear} onClick={() => act("confirm")}>
            Sign 1.00 local XLM
          </Button>
        ) : (
          <Button
            variant="primary"
            disabled={busy || !clear || phase !== "enrolled"}
            onClick={() => act("approve")}
          >
            Approve with your mind
          </Button>
        )}
        {state?.receipt && (
          <div className={s.receipt} role="status">
            Signature verified · Local digest <code>{state.receipt}</code>
          </div>
        )}
      </GlassPanel>
    </main>
  );
}

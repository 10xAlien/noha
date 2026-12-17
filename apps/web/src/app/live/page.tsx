"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Chip, GlassPanel, Heading, Icon, Logo } from "@/components/ui";
import { channels } from "@/lib/app";
import { contactAdvice, sites } from "@/lib/electrodes";
import { engineOrigin } from "@/lib/loopback";
import s from "./live.module.css";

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
  enrolled: boolean;
  persistent: boolean;
  unlocked: boolean;
  unlockExpiresIn: number;
  commitment: string | null;
  proofId: string | null;
  receipt: string | null;
  reason: string | null;
};
type Command =
  | { action: "connect"; name: string; consent: true }
  | { action: "enroll"; save?: true }
  | { action: "confirm"; proofId: string }
  | { action: "status" | "stop" | "unlock" | "approve" };

class ReviewError extends Error {}

async function send(token: string, command: Command) {
  const { action } = command;
  const response = await fetch(`${engineOrigin}/live`, {
    method: "POST",
    cache: "no-store",
    headers: { "X-Noha-Session": token, "Content-Type": "application/json" },
    body: JSON.stringify(command),
    keepalive: action === "stop",
    signal: AbortSignal.timeout(3000),
  });
  if (response.status === 404) throw Error("Start the headset engine with make live-local.");
  const state = await response.json();
  if (response.status === 409 && action !== "connect" && action !== "status") {
    throw new ReviewError(state.error || "Check the headset and review again.");
  }
  if (!response.ok) throw Error(state.error || "Reconnect your headset.");
  if (command.action === "confirm" && state.receipt !== command.proofId) {
    throw Error("The receipt did not match this review. Check the local journal before retrying.");
  }
  return state as State;
}

const vigilance = {
  unknown: "Keep your eyes open. Approval needs two consecutive 30-second awake readings.",
  awake: "Awake readings allow the identity and blink checks to proceed.",
  drowsy: "Approval paused. Rest, then wait for two consecutive awake readings.",
  asleep: "Signing blocked. Resume only when awake and the headset has a fresh signal.",
};

export default function Live() {
  const [stream, setStream] = useState("");
  const [consent, setConsent] = useState(false);
  const [save, setSave] = useState(false);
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
    if (current) void send(current, { action: "stop" }).catch(() => {});
    pending.current = false;
    setBusy(false);
    setConsent(false);
    setSave(false);
    fail("");
    update(undefined);
  }, []);
  const act = useCallback(
    async (command: Command) => {
      const { action } = command;
      if (action === "connect") token.current = crypto.randomUUID().replaceAll("-", "");
      if (!token.current || (pending.current && action === "status")) return;
      const seq = ++sequence.current;
      pending.current = true;
      if (action !== "status") {
        setBusy(true);
        fail("");
      }
      try {
        const result = await send(token.current, command);
        if (seq !== sequence.current) return;
        if (result.phase === "off") stop();
        else update(result);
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
            : "Headset engine offline. Run make live-local and reconnect.",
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
    const timer = window.setInterval(() => void act({ action: "status" }), 180);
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
  const measuring = !["off", "connecting", "locked"].includes(phase);
  const missing = channels.filter((key) => !state?.contact[key]);
  const contact = measuring && missing.length === 0;
  const awake = state?.alertness === "awake";
  const clear = awake && contact && !state?.retryAfter;
  const blink = phase === "blink";
  const restored = phase === "scanning" && state?.enrolled;
  const locked =
    phase === "enrolled" && state?.persistent && !(state.unlocked && state.unlockExpiresIn > 0);
  const title = restored
    ? "Checking your saved enrollment"
    : locked
      ? "Unlock your saved vault"
      : phase === "enrolled" && !clear
        ? "Review paused"
        : stages[phase];
  const canReview = phase === "enrolled" && clear && !locked && !state?.pending;
  const confirm = phase === "verified" && state?.pending;
  const proof =
    confirm && state.proofId && /^[0-9a-f]{64}$/.test(state.proofId) && state.expiresIn > 0
      ? state.proofId
      : undefined;
  const attention = state?.alertness ?? "unknown";
  return (
    <main className={s.shell} data-ready={clear}>
      <header>
        <Logo />
        <Chip icon="pulse" tone={clear ? "present" : measuring ? "challenge" : "neutral"}>
          LIVE · Local
        </Chip>
      </header>
      <section>
        <div>
          <h1>Headset console</h1>
          <p>
            Muse · Local LSL stream
            {state &&
              (state.persistent ? " · Encrypted vault on this Mac" : " · One-session vault")}
          </p>
        </div>
        {state && <Button onClick={stop}>Stop and clear</Button>}
      </section>
      <div className={s.grid}>
        <GlassPanel className={s.panel}>
          <div className={s.row}>
            <Heading as="h2" eyebrow="01 · Signal" title="Electrode contact" />
            {measuring && (
              <Chip
                icon={contact ? "check-circle" : "headphones-round"}
                tone={contact ? "present" : "challenge"}
              >
                {channels.length - missing.length} of 4 ready
              </Chip>
            )}
          </div>
          <div className={s.contacts}>
            {channels.map((key) => (
              <div key={key} data-ok={measuring ? !!state?.contact[key] : undefined}>
                <span>{key}</span>
                <small>{sites[key]}</small>
                <b>{measuring ? (state?.contact[key] ? "Good" : "Check") : "Offline"}</b>
              </div>
            ))}
          </div>
          <div className={s.advice} role="status">
            <Icon name={contact ? "check-circle" : "headphones-round"} />
            <div>
              {measuring && !contact && <strong>Check {missing.join(" · ")}</strong>}
              {measuring
                ? contactAdvice(missing)
                : phase === "locked"
                  ? "Clear this session and reconnect the local stream."
                  : "Center the band above your eyebrows. Place the ear sensors against your skin."}
            </div>
          </div>
          <div className={s.row}>
            <b>Alertness estimate</b>
            <Chip
              icon={attention === "asleep" ? "lock-keyhole-minimalistic" : "eye"}
              tone={
                awake
                  ? "present"
                  : attention === "asleep"
                    ? "locked"
                    : measuring
                      ? "challenge"
                      : "neutral"
              }
            >
              {attention}
            </Chip>
          </div>
          <p role="status">
            {measuring
              ? vigilance[attention]
              : "Approval needs four clean channels and two consecutive 30-second awake readings."}
          </p>
        </GlassPanel>
        <GlassPanel className={s.panel}>
          <div aria-live="polite">
            <Heading as="h2" eyebrow="02 · Identity" title={title} />
          </div>
          {!state ? (
            <form
              className={s.form}
              onSubmit={(e) => {
                e.preventDefault();
                if (!busy && consent && stream.trim())
                  void act({ action: "connect", name: stream.trim(), consent: true });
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
                I consent to processing my EEG on this computer. Leaving this tab stops the live
                session.
              </label>
              <Button type="submit" variant="primary" disabled={busy || !consent || !stream.trim()}>
                {busy ? "Connecting…" : "Connect headset"}
              </Button>
              <p>
                Start your local outlet and run <code>make live-local</code>. Raw readings stay in
                memory.
              </p>
              <details className={s.signer}>
                <summary>Local stream requirements</summary>
                <p>
                  Use one EEG outlet on this computer with AF7, AF8 and a TP9/TP10 or T9/T10 pair.
                  Include voltage units and an even sampling rate from 128 to 1024 Hz.
                </p>
              </details>
            </form>
          ) : (
            <>
              {phase === "connecting" && (
                <p>Keep this tab open while Noha checks the local LSL outlet.</p>
              )}
              {restored && (
                <>
                  <p>
                    Keep your eyes open for 60 seconds. Noha needs a fresh awake signal before you
                    can unlock.
                  </p>
                  <progress aria-label="Fresh signal check" value={state.progress} max={1} />
                </>
              )}
              {phase === "scanning" && !restored && (
                <>
                  <p>
                    Keep your eyes open for 60 seconds.{" "}
                    {state.persistent
                      ? "Stop clears the session. Your saved enrollment stays on this Mac."
                      : "Your reference lasts until you stop or leave this tab."}
                  </p>
                  {state.persistent && (
                    <label className={s.check}>
                      <input
                        type="checkbox"
                        checked={save}
                        onChange={(event) => setSave(event.target.checked)}
                      />
                      Save an encrypted enrollment on this Mac for future sessions.
                    </label>
                  )}
                  <Button
                    variant="primary"
                    disabled={
                      busy ||
                      !contact ||
                      !!state.retryAfter ||
                      (!awake && attention !== "unknown") ||
                      (state.persistent && !save)
                    }
                    onClick={() =>
                      act(
                        state.persistent ? { action: "enroll", save: true } : { action: "enroll" },
                      )
                    }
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
                <div role="status" aria-atomic="true" className={s.cue}>
                  <small>Cue {state.slot} / 3</small>
                  {state.cue === 1
                    ? "Blink once"
                    : state.cue === 2
                      ? "Blink twice"
                      : "Wait for the cue"}
                </div>
              )}
              {locked && (
                <>
                  <p>
                    Use a fresh 20-second reading and three blink cues to unlock. Signing requires a
                    separate check.
                  </p>
                  <Button
                    icon="lock-keyhole-minimalistic-unlocked"
                    variant="primary"
                    disabled={busy || !clear}
                    onClick={() => act({ action: "unlock" })}
                  >
                    Unlock with EEG
                  </Button>
                </>
              )}
              {phase === "enrolled" && !locked && (
                <>
                  {state.persistent && <p>Start one approval within {state.unlockExpiresIn}s.</p>}
                  <p>
                    Approval checks a fresh 20-second reading and three blink cues. Confirm the
                    payment after the checks pass.
                  </p>
                </>
              )}
              {confirm && (
                <p>
                  {proof
                    ? `Confirm within ${state.expiresIn}s to sign this review once.`
                    : "This review is unavailable. Wait for a fresh check."}
                </p>
              )}
              {!!state.retryAfter && <p>Try again in {state.retryAfter}s.</p>}
              {state.reason && <p role="status">{state.reason}</p>}
              {state.persistent && state.commitment && (
                <details className={s.signer}>
                  <summary>Saved signer commitment</summary>
                  <code>{state.commitment}</code>
                  <p>Stopping clears this session. Your encrypted enrollment stays on this Mac.</p>
                </details>
              )}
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
        {confirm ? (
          <Button
            variant="primary"
            disabled={busy || !clear || !proof}
            onClick={() => proof && act({ action: "confirm", proofId: proof })}
          >
            Sign 1.00 local XLM
          </Button>
        ) : (
          <Button
            variant={canReview ? "primary" : "secondary"}
            disabled={busy || !canReview}
            onClick={() => act({ action: "approve" })}
          >
            Approve with your mind
          </Button>
        )}
        {!canReview && !confirm && (
          <small className={s.reason}>
            {phase === "locked"
              ? "Reconnect to continue."
              : locked || restored
                ? "Unlock your saved enrollment first."
                : phase === "enrolled"
                  ? "Wait for an awake reading, good contact and any retry timer."
                  : phase === "checking" || blink
                    ? "Finish the identity and blink checks."
                    : "Complete enrollment to start a review."}
          </small>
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

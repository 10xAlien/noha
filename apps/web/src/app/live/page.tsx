"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Chip, GlassPanel, Heading, Icon, Logo } from "@/components/ui";
import { decimal } from "@/lib/amount";
import { channels } from "@/lib/app";
import { engineOrigin, pairedHeaders } from "@/lib/loopback";
import { saveReceipt } from "@/lib/vault";
import s from "./live.module.css";
import {
  type Draft,
  initialDraft,
  matches,
  type Order,
  PaymentFields,
  paymentFields,
} from "./Payment";
import { type History, observe, Signal } from "./Signal";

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
  availableStroops?: number;
  payment?: Order;
  signedReceipt?: { digest: string; instruction: Order };
  reason: string | null;
};
type Command =
  | { action: "connect"; name: string; consent: true }
  | { action: "enroll"; save?: true }
  | { action: "confirm"; proofId: string }
  | { action: "approve"; payment: Draft }
  | { action: "status" | "stop" | "unlock" };

class ReviewError extends Error {}

async function send(token: string, command: Command) {
  const { action } = command;
  const combined = new URLSearchParams(location.search).get("wallet") === "1";
  const response = await fetch(`${engineOrigin}${combined ? "/headset" : ""}/live`, {
    method: "POST",
    cache: "no-store",
    headers: {
      ...(combined ? pairedHeaders() : {}),
      "X-Noha-Session": token,
      "Content-Type": "application/json",
    },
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

function guidance(reason: string) {
  if (/exactly one|selected local EEG stream|named, local/i.test(reason))
    return "Start the EEG publisher on this computer. Copy its exact outlet name and close any duplicate outlets.";
  if (/Keychain|saved enrollment/i.test(reason))
    return "Check access to the original Mac account and vault folder before reconnecting.";
  if (/unit|voltage|channel labels|layout/i.test(reason))
    return "Check the publisher’s electrode labels, sampling rate and voltage units. Reconnect with the original settings.";
  if (/identity check|signature check/i.test(reason))
    return "Use the enrolled headset position. Sit still and keep your jaw relaxed during the next reading.";
  if (/blink/i.test(reason))
    return "Watch for each of the three prompts. Blink only after the new cue appears.";
  if (/stopped|delayed|discontinuity|timed out|repeated/i.test(reason))
    return "Restart the local EEG publisher and confirm it is sending fresh readings.";
  if (/contact lost|flat EEG/i.test(reason))
    return "Reseat the band above your eyebrows and clear hair from both ear contacts.";
}

function SessionSteps({ stage, saved }: { stage: number; saved: boolean }) {
  return (
    <ol aria-label="Headset session progress" className={s.steps}>
      {["Connect", "Fit", saved ? "Unlock" : "Enroll", "Review", "Sign"].map((step, i) => (
        <li key={step} data-done={i < stage} aria-current={i === stage ? "step" : undefined}>
          <span>{i < stage ? <Icon name="check" size="sm" /> : i + 1}</span>
          {step}
        </li>
      ))}
    </ol>
  );
}

function Capture({ state }: { state: State }) {
  const checking = state.phase === "checking";
  const restoring = state.phase === "scanning";
  const seconds = checking ? 20 : 60;
  const remaining = seconds - Math.floor(state.progress * seconds);
  return (
    <div className={s.capture}>
      <div className={s.row}>
        <b>
          {checking
            ? state.pending
              ? "Approval reading"
              : "Unlock reading"
            : restoring
              ? "Fresh contact and wake check"
              : "Enrollment reading"}
        </b>
        <strong>
          {remaining > 0 ? `${remaining}s left` : restoring ? "Checking wakefulness" : "Checking…"}
        </strong>
      </div>
      <progress
        aria-label={restoring ? "Fresh signal check" : "Capture progress"}
        value={state.progress}
        max={1}
      />
      <p>
        {checking
          ? "Keep watching the screen. Three blink cues follow, each lasting 1.5 seconds."
          : restoring
            ? "Keep your eyes open. Both 30-second readings must indicate wakefulness to unlock."
            : "Keep the band in place and relax your jaw. Both 30-second readings must indicate wakefulness."}
      </p>
    </div>
  );
}

function BlinkCue({ state }: { state: State }) {
  return (
    <div className={s.cue}>
      <div role="status" aria-atomic="true">
        <small>Cue {state.slot} / 3</small>
        <strong>
          {state.cue === 1 ? "Blink once" : state.cue === 2 ? "Blink twice" : "Wait for the cue"}
        </strong>
      </div>
      <div className={s.slots} aria-hidden="true">
        {[1, 2, 3].map((slot) => (
          <i key={slot} data-current={slot === state.slot} data-done={slot < (state.slot ?? 0)} />
        ))}
      </div>
      <progress
        className={s.readerOnly}
        aria-label="Capture progress"
        value={state.progress}
        max={1}
      />
    </div>
  );
}

export default function Live() {
  const [draft, setDraft] = useState(initialDraft);
  const [combined, setCombined] = useState(false);
  useEffect(() => setCombined(new URLSearchParams(location.search).get("wallet") === "1"), []);
  const [stream, setStream] = useState("");
  const [consent, setConsent] = useState(false);
  const [save, setSave] = useState(false);
  const [state, update] = useState<State>();
  const [history, setHistory] = useState<History>([]);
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
    setHistory([]);
    setDraft(initialDraft);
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
        if (result.phase === "off") {
          stop();
          return;
        }
        if (result.phase === "locked" || result.phase === "connecting") {
          setHistory([]);
        } else {
          const second = Math.floor(performance.now() / 1000);
          setHistory((previous) => observe(previous, result.contact, second));
        }
        update((previous) =>
          result.receipt && previous?.signedReceipt?.digest === result.receipt
            ? { ...result, signedReceipt: previous.signedReceipt }
            : result,
        );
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
  const attention = measuring ? (state?.alertness ?? "unknown") : "unknown";
  const awake = attention === "awake";
  const clear = awake && contact && !state?.retryAfter;
  const fitForEnrollment = contact && (awake || attention === "unknown") && !state?.retryAfter;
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
        : phase === "scanning" && contact
          ? fitForEnrollment
            ? "Ready to enroll"
            : "Enrollment paused"
          : stages[phase];
  const { display, issue } = paymentFields(draft, state?.availableStroops);
  const bound = state && matches(state.payment, draft, state.commitment);
  const canReview = phase === "enrolled" && clear && !locked && !state?.pending;
  const confirm = phase === "verified" && state?.pending;
  const proof =
    confirm && bound && state.proofId && /^[0-9a-f]{64}$/.test(state.proofId) && state.expiresIn > 0
      ? state.proofId
      : undefined;
  const saved = !!(state?.persistent && state.enrolled);
  const unlocking = (phase === "checking" || blink) && !state?.pending;
  const stage = !measuring
    ? 0
    : phase === "scanning" && !contact
      ? 1
      : phase === "scanning" || phase === "enrolling" || locked || unlocking
        ? 2
        : confirm
          ? 4
          : 3;
  const tone =
    phase === "locked" || state?.alertness === "asleep"
      ? "locked"
      : blink || (measuring && (!contact || attention === "drowsy" || !!state?.retryAfter))
        ? "challenge"
        : clear
          ? "present"
          : "neutral";
  const identity = useRef<HTMLDivElement>(null);
  useEffect(() => {
    // Keep a time-limited prompt visible when it follows a lower button on a small screen.
    if (["checking", "enrolling", "blink", "verified", "locked"].includes(phase)) {
      identity.current?.scrollIntoView({ block: "nearest", behavior: "instant" });
    }
  }, [phase]);
  const problem =
    error ||
    state?.reason ||
    (phase === "locked" && "Clear this session and reconnect to continue.");
  const help = problem && guidance(problem);
  return (
    <main className={s.shell} data-tone={tone}>
      <header className="sticky-mode-header">
        <Logo />
        {combined && (
          <a className="ui-button secondary" href="/?view=authentication" onClick={stop}>
            Back to replay
          </a>
        )}
        <Chip icon="pulse" tone={tone}>
          {measuring ? "LIVE · Local LSL" : phase === "connecting" ? "CONNECTING" : "OFFLINE"}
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
      <SessionSteps stage={stage} saved={saved} />
      <div
        className={s.grid}
        data-view={
          phase === "scanning" && !contact
            ? "fit"
            : stage >= 3 || locked || unlocking
              ? "review"
              : "setup"
        }
      >
        <Signal
          contact={measuring ? state?.contact : undefined}
          history={history}
          attention={attention}
          missing={missing}
        />
        <div ref={identity} className={s.identity}>
          <GlassPanel className={s.panel}>
            <div aria-live="polite">
              <Heading
                as="h2"
                eyebrow={
                  !measuring
                    ? "Connection"
                    : unlocking
                      ? "Unlock check"
                      : state?.pending
                        ? "Approval check"
                        : "Identity"
                }
                title={title}
              />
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
                <Button
                  type="submit"
                  variant="primary"
                  disabled={busy || !consent || !stream.trim()}
                >
                  {busy ? "Connecting…" : "Connect headset"}
                </Button>
                <p>
                  Use the exact name from your EEG publisher on this computer. Raw readings stay in
                  memory.
                </p>
                <details className={s.signer}>
                  <summary>Local stream requirements</summary>
                  <p>
                    Use one EEG outlet on this computer with AF7, AF8 and a TP9/TP10 or T9/T10 pair.
                    Include voltage units and an even sampling rate from 128 to 1024 Hz.
                  </p>
                  <p>
                    Start the engine with <code>make live-local</code>. Keep this tab open
                    throughout the check.
                  </p>
                </details>
              </form>
            ) : (
              <>
                {phase === "connecting" && (
                  <p>Keep this tab open while Noha checks the local LSL outlet.</p>
                )}
                {phase === "scanning" && !restored && (
                  <>
                    <p>
                      {!contact
                        ? "Adjust the highlighted sensors before you start."
                        : fitForEnrollment
                          ? "You have all four contacts. Keep your eyes open for 60 seconds."
                          : "Wait for an awake reading and any retry timer before you start."}{" "}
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
                      disabled={busy || !fitForEnrollment || (state.persistent && !save)}
                      onClick={() =>
                        act(
                          state.persistent
                            ? { action: "enroll", save: true }
                            : { action: "enroll" },
                        )
                      }
                    >
                      Enroll for 60 seconds
                    </Button>
                  </>
                )}
                {(restored || phase === "enrolling" || phase === "checking") && (
                  <Capture state={state} />
                )}
                {blink && <BlinkCue state={state} />}
                {locked && (
                  <>
                    <p>
                      Use a fresh 20-second reading and three blink cues to unlock. Signing requires
                      a separate check.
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
                {state.commitment && (
                  <details className={s.signer}>
                    <summary>
                      {state.persistent ? "Saved signer commitment" : "Signer commitment"}
                    </summary>
                    <code>{state.commitment}</code>
                    {state.persistent && (
                      <p>
                        Stopping clears this session. Your encrypted enrollment stays on this Mac.
                      </p>
                    )}
                  </details>
                )}
              </>
            )}
            {problem && (
              <div
                className={s.advice}
                data-ok={false}
                role={error || phase === "locked" ? "alert" : "status"}
              >
                <Icon name="danger-triangle" />
                <div>
                  {help ? (
                    <>
                      <strong>{problem}</strong>
                      {help}
                    </>
                  ) : (
                    problem
                  )}
                </div>
              </div>
            )}
            {phase === "locked" && (
              <Button variant="primary" icon="restart" onClick={stop}>
                Clear and reconnect
              </Button>
            )}
          </GlassPanel>
        </div>
        <GlassPanel className={`${s.panel} ${s.review}`}>
          <div className={s.row}>
            <Heading
              as="h2"
              eyebrow="Headset wallet"
              title={state?.pending ? `${display} XLM to ${draft.recipient}` : "Send local XLM"}
            />
            <Chip icon="shield-check" tone="neutral">
              ML-DSA-44
            </Chip>
          </div>
          <p>
            {state?.availableStroops != null &&
              `${decimal(BigInt(state.availableStroops))} XLM left · `}
            Simulated balance · No network payment
          </p>
          {state?.pending ? (
            bound ? (
              <code>{state.payment?.recipient}</code>
            ) : (
              <p role="alert">The payment details changed. Stop and reconnect.</p>
            )
          ) : (
            <PaymentFields draft={draft} change={setDraft} disabled={busy} issue={issue} />
          )}
          {confirm ? (
            <Button
              variant="primary"
              disabled={busy || !clear || !proof}
              onClick={() => proof && act({ action: "confirm", proofId: proof })}
            >
              Sign {display} local XLM
            </Button>
          ) : (
            <Button
              variant={canReview ? "primary" : "secondary"}
              disabled={busy || !canReview || !!issue}
              onClick={() => act({ action: "approve", payment: { ...draft, amount: display } })}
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
              {state.signedReceipt && state.receipt === state.signedReceipt.digest && (
                <Button
                  icon="download-minimalistic"
                  onClick={() =>
                    state.signedReceipt &&
                    saveReceipt(state.signedReceipt, state.signedReceipt.digest)
                  }
                >
                  Download receipt
                </Button>
              )}
            </div>
          )}
        </GlassPanel>
      </div>
    </main>
  );
}

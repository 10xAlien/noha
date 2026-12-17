"use client";
import type { Prompt } from "@noha/protocol";
import { useEffect, useRef, useState } from "react";
import { decimal, formatAmount, stroops } from "@/lib/amount";
import { channels, type Payment, shorten, useApp } from "@/lib/app";
import { mock } from "@/lib/engine";
import { EEGTrace } from "./NeuralConsole";
import { Button, Chip, DetailRow, Dialog, GlassPanel, Icon, Mindprint, useClock } from "./ui";
import "@/styles/approve.css";

const steps = ["Intent", "Presence", "Blink", "Sign", "Submit", "Sent", "Refused"] as const;
type Step = (typeof steps)[number];
const stages = [
  "Signal steady",
  "Hold still",
  "Follow the cue",
  "Signing",
  "Your part is done",
  "Approved",
  "No presence",
];
function IntentSummary({ payment }: { payment: Payment }) {
  const { account } = useApp();
  if (!account) return <p>Wallet unavailable</p>;
  const balance = account.balances.XLM ?? "0",
    amount = stroops(payment.amount);
  const after = stroops(balance) - amount,
    spent = stroops(account.spentToday) + amount;
  const cap = stroops(account.dailyCap);
  const contact = account.contacts.find((c) => c.name === payment.recipient);
  return (
    <div className="ticket">
      <strong className="ticket-amount">
        {formatAmount(payment.amount)} <span>XLM</span>
      </strong>
      <div className="ticket-route">
        <span className="orb">
          <Icon name="wallet" size="sm" />
        </span>
        <span>
          Your account<small>Mock</small>
        </span>
        <div>
          <Icon name="arrow-right" size="sm" />
        </div>
        <span>
          {shorten(payment.recipient)}
          <small>{contact ? shorten(contact.address) : payment.agent ? "Agent" : "Stellar"}</small>
        </span>
        <span className="orb">{payment.recipient[0]}</span>
      </div>
      <DetailRow label="Balance after">
        {formatAmount(balance)} → {formatAmount(decimal(after))} XLM
      </DetailRow>
      <DetailRow label="Daily limit">
        {decimal(spent)} of {account.dailyCap} XLM
      </DetailRow>
      <span className="meter">
        <i style={{ width: `${cap > 0n ? Number((100n * spent) / cap) : 0}%` }} />
      </span>
    </div>
  );
}
function MatchTrace() {
  const { recent } = useApp();
  const points = recent
    .flatMap((e) => (e.type === "auth.score" ? [{ confidence: e.data.confidence, ts: e.ts }] : []))
    .slice(0, 12)
    .reverse();
  return (
    <div className="trace-box">
      <p className="sub">Match confidence · last {points.length} readings</p>
      <svg aria-hidden viewBox="0 0 460 112" fill="none" stroke="currentColor">
        <polyline
          points={points
            .map((v, i) => [448 - (points.length - 1 - i) * 39, 104 - v.confidence * 92].join(","))
            .join(" ")}
        />
        {points.map((v, i) => (
          <circle
            key={v.ts}
            cx={448 - (points.length - 1 - i) * 39}
            cy={104 - v.confidence * 92}
            r={i === points.length - 1 ? 5 : 2}
          />
        ))}
      </svg>
      <p className="mono-note">Synthetic EEG · simulated match</p>
    </div>
  );
}
function BlinkWindow({ prompt }: { prompt?: Prompt }) {
  const { latest } = useApp();
  const now = useClock();
  return (
    <div className="trace-box">
      <p className="sub">Frontal signal · AF7 + AF8</p>
      <EEGTrace channel="AF7" frame={latest["eeg.frame"]} />
      <EEGTrace channel="AF8" frame={latest["eeg.frame"]} />
      <div className="spread mono-note">
        <span>Pattern · {prompt?.pattern.join(" → ")}</span>
        <span>
          Time left · {prompt ? Math.max(0, (prompt.deadline - now) / 1000).toFixed(1) : "—"} s
        </span>
      </div>
    </div>
  );
}

export function ApproveModal({
  payment,
  close,
  demo,
}: {
  payment: Payment;
  close: () => void;
  demo?: Step;
}) {
  const { latest, present, mode, account, refresh, go, unlock } = useApp();
  const [step, change] = useState<Step>(demo ?? "Intent");
  const [error, fail] = useState("");
  const [prompt, setPrompt] = useState<Prompt>();
  const [ref, setRef] = useState("");
  const [id, setId] = useState("");
  const current = useRef({ latest, present });
  current.current = { latest, present };
  const { agent, amount, recipient } = payment;
  const busy = step === "Sign" || step === "Submit";
  const index = steps.indexOf(step);
  const contact = channels.filter((c) => (latest["eeg.quality"]?.perChannel[c] ?? 0) >= 0.7).length;
  const confidence = latest["auth.score"]?.confidence;
  const name = shorten(recipient);
  const titles = [
    (agent ? "Let your agent pay " : "Send ") +
      amount.replace(/\.00$/, "") +
      " XLM" +
      (agent ? "" : ` to ${name}`) +
      "?",
    "Hold still",
    "Blink on cue",
    "Signing with your mind key",
    "Submitting payment",
    `Sent to ${name}`,
    "Not sent",
  ];
  const explanations = [
    agent
      ? `${agent.reason} · agent budget ${account?.agentBudget ?? "—"} XLM per payment.`
      : "Check the details. Your mind approves it next.",
    "Checking the signal and current presence. Relax your face and look ahead.",
    "The mock engine simulates the blink response for this payment.",
    "The mock checks the approved request before it can update the wallet.",
    "The mock wallet checks presence and the remaining limit again.",
    "The mock wallet recorded the approved payment.",
    error || "Presence is required to spend.",
  ];
  useEffect(() => {
    if (demo || step === "Intent" || step === "Sent" || step === "Refused") return;
    let active = true;
    async function advance() {
      const { latest: events, present: ready } = current.current;
      try {
        if (!ready) throw Error("Spending paused. Restore awake presence and try again.");
        if (step === "Presence") {
          const challenge = await mock.challenge();
          if (active) {
            setPrompt(challenge);
            change("Blink");
          }
        } else if (step === "Blink") {
          const result = events["liveness.result"];
          if (
            !prompt ||
            !result?.passed ||
            result.id !== prompt.challengeId ||
            prompt.deadline < Date.now()
          )
            throw Error("Blink response missing or expired.");
          const intent = agent ? agent.id : (await mock.build(amount, recipient)).intentId;
          if (active) {
            setId(intent);
            change("Sign");
          }
        } else if (step === "Sign") {
          const approval = agent ? agent.id : (await mock.approve(id)).signatureRef;
          if (active) {
            setRef(approval);
            change("Submit");
          }
        } else if (step === "Submit") {
          if (agent) await mock.resolve(agent.id, "approve");
          else await mock.submit(id);
          refresh();
          if (active) change("Sent");
        }
      } catch (e) {
        if (active) {
          fail(e instanceof Error ? e.message : "Check your connection.");
          change("Refused");
        }
      }
    }
    const timer = setTimeout(advance, step === "Blink" ? 1800 : step === "Presence" ? 1600 : 1100);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [step, demo, agent, amount, recipient, id, refresh, prompt]);
  const stage = (
    <aside className="approval-stage">
      <div className="spread">
        <span>{agent ? "Agent request · needs your mind" : "Approve with your mind"}</span>
        <span className="mono-note">{index < 5 ? `${index + 1} / 5` : step}</span>
      </div>
      {step === "Sign" ? (
        <span className="sign-figure" aria-hidden />
      ) : (
        <Mindprint progress={index > 0 && index < 5 ? index * 20 : undefined} still={index >= 4}>
          {step === "Presence" && (
            <>
              <strong>{confidence === undefined ? "—" : `${Math.round(100 * confidence)}%`}</strong>
              <small>Match confidence</small>
            </>
          )}
          {step === "Blink" && (
            <>
              <strong>{prompt?.pattern.join(" · ")}</strong>
              <small>Simulated</small>
            </>
          )}
          {step === "Submit" && (
            <div className="submit-strip">
              {["Intent", "Presence", "Blink", "Sign", "Submit"].map((name) => (
                <span key={name}>
                  <Icon name={name === "Submit" ? "stopwatch" : "check-circle"} size="sm" />
                  {name}
                </span>
              ))}
            </div>
          )}
          {index >= 3 && (
            <Icon name={["branching-paths-up", "pulse", "check", "close"][index - 3]} size="lg" />
          )}
        </Mindprint>
      )}
      <div>
        <p>{stages[index]}</p>
        <p className="mono-note">
          {mode === "mock" ? "MOCK" : mode === "replay" ? "REPLAYED" : "LIVE"} · {contact} of 4
          sensors · {demo ? "Tour preview" : "Simulated"}
        </p>
      </div>
    </aside>
  );
  const body = (
    <div className={`approval-layout step-${step}`}>
      {stage}
      <section className="approval-body">
        <div className="approve-steps">
          {steps.slice(0, 5).map((item, i) => (
            <div
              key={item}
              aria-current={step === item ? "step" : undefined}
              className={i < index ? "complete" : ""}
            >
              <i />
              {item}
            </div>
          ))}
          <button
            type="button"
            disabled={busy || !!demo}
            aria-label="Close approval"
            onClick={close}
          >
            <Icon name="close" />
          </button>
        </div>
        <header aria-live="polite">
          <h1>{titles[index]}</h1>
          <p>{explanations[index]}</p>
        </header>
        {step === "Intent" && (
          <>
            <IntentSummary payment={payment} />
            <div className="flex-line factor">
              <span className="orb">
                <Icon name="soundwave" />
              </span>
              <div>
                Your mind<p className="sub">Presence + blink</p>
              </div>
              <span>Required</span>
            </div>
          </>
        )}
        {step === "Presence" && <MatchTrace />}
        {step === "Blink" && <BlinkWindow prompt={prompt} />}
        {step === "Submit" && (
          <div className="submit-strip">
            {["Intent", "Presence", "Blink", "Sign", "Submit"].map((name) => (
              <span key={name}>
                <Icon name={name === "Submit" ? "stopwatch" : "check-circle"} size="sm" />
                {name}
              </span>
            ))}
          </div>
        )}
        {index >= 3 && (
          <div className="decision-details">
            {index === 5 && (
              <strong className="ticket-amount">
                {formatAmount(amount)} <span>XLM</span>
              </strong>
            )}
            <DetailRow label="To">{name}</DetailRow>
            <DetailRow label="Amount">{amount} XLM</DetailRow>
            {step === "Refused" ? (
              <>
                <DetailRow label="Balance">{account?.balances.XLM} XLM</DetailRow>
                <DetailRow label="Rule">Awake presence required</DetailRow>
              </>
            ) : (
              <>
                <DetailRow label="Request">{id}</DetailRow>
                <DetailRow label="Approval">{ref || "Checking"}</DetailRow>
                <DetailRow label="Wallet">{agent ? "Agent escalation" : "Mock transfer"}</DetailRow>
              </>
            )}
          </div>
        )}
        <footer>
          <Chip icon="test-tube">{demo ? "Tour preview" : "MOCK · Simulated"}</Chip>
          {index < 5 && (
            <Button variant="ghost" disabled={busy || !!demo} onClick={close}>
              Cancel
            </Button>
          )}
          {step === "Intent" && (
            <Button
              icon="soundwave"
              variant="primary"
              disabled={!!demo}
              onClick={() => change("Presence")}
            >
              Approve with your mind
            </Button>
          )}
          {step === "Sent" && (
            <Button
              variant="primary"
              onClick={() => {
                close();
                go(agent ? "agents" : "wallet");
              }}
            >
              Done
            </Button>
          )}
          {step === "Refused" && (
            <>
              <Button variant="ghost" onClick={close}>
                Close
              </Button>
              <Button
                variant="primary"
                onClick={() => {
                  if (!present) {
                    close();
                    unlock();
                  } else {
                    fail("");
                    change("Intent");
                  }
                }}
              >
                Try again
              </Button>
            </>
          )}
        </footer>
      </section>
    </div>
  );
  return demo ? (
    <GlassPanel raised className="tour-approval">
      {body}
    </GlassPanel>
  ) : (
    <Dialog className="approval" label="Approve with your mind" onClose={close} locked={busy}>
      {body}
    </Dialog>
  );
}

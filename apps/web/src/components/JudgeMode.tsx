"use client";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useApp } from "@/lib/app";
import { ApproveModal } from "./ApproveModal";
import { Button, Chip, GlassPanel, Icon } from "./ui";
import "@/styles/tour.css";

const captions = [
  [
    "Meet Noha",
    "Follow a payment from the EEG signal to a Stellar smart account. The signer checks a fresh reading. The account checks the signer, the spending limit and the last heartbeat.",
    "",
  ],
  [
    "Choose a source",
    "Run make demo for public recordings or make dev for interactive mock controls. The mode chip identifies the source. The separate live command reads a named LSL stream.",
    "mode",
  ],
  [
    "Signal check",
    "Check the four contact indicators first. Mock draws each synthetic channel. Replay shows band power and contact estimates, keeping the raw recording on this device.",
    "signal",
  ],
  [
    "Enroll",
    "Enrollment builds a reference from earlier recordings. Later readings must match it. In replay, choose Enroll with EEG. Day-one recordings seal the key. Use a later visit to unlock it.",
    "match",
  ],
  [
    "Create a quantum-safe account",
    "The Stellar testnet account verifies ML-DSA-44 authorizations. Open the transaction journal from Transparency to inspect the heartbeat and payment hashes.",
    "account",
  ],
  [
    "Approve a payment with your mind",
    "Review the recipient and amount. In replay a second reading signs that exact instruction with ML-DSA. The mock simulates a blink response. The tour leaves your balance unchanged.",
    "",
  ],
  [
    "Try to break it",
    "Attack Lab shows what each check measures. Compare the replay control with the invalid-signature receipt. The fee-payer quantum break is simulated.",
    "lab",
  ],
  [
    "Take the headset off",
    "Losing contact locks the local session. Without another heartbeat, the contract rejects everyday spending after 90 seconds. The local proof tests seconds 90 and 91.",
    "heartbeat",
  ],
  [
    "Reissue your credential",
    "Reissue creates a fresh local credential for the same signer. Save a new recovery kit. Earlier kits can still unlock that signer.",
    "reissue",
  ],
  [
    "Agent guardrails",
    "The agent has a per-payment limit and a merchant list. Review an over-budget request before approving it. The guarded contract tests run on a local ledger.",
    "",
  ],
  [
    "Transparency",
    "Compare genuine and other-person results, enrollment failures and the cost of signature checks. Use make demo to inspect the recorded cross-day measurements.",
    "evidence",
  ],
] as const;

export function JudgeMode({ step, setStep }: { step: number; setStep: (value: number) => void }) {
  const [title, text, target] = captions[step - 1];
  const { account, request, mode } = useApp();
  const dialog = useRef<HTMLDialogElement>(null);
  const [box, spotlight] = useState<DOMRect>();
  const next = () => setStep(step === captions.length ? 0 : step + 1);
  useEffect(() => {
    const el = dialog.current;
    el?.showModal();
    return () => {
      el?.close();
      window.scrollTo(0, 0);
    };
  }, []);
  useLayoutEffect(() => {
    function locate() {
      const el = target ? document.querySelector<HTMLElement>(`[data-focus="${target}"]`) : null;
      if (!el?.offsetWidth) {
        spotlight(undefined);
        return;
      }
      const rect = el.getBoundingClientRect();
      if (rect.bottom > innerHeight - 12 || rect.top < 4)
        el.scrollIntoView({ block: "center", behavior: "instant" });
      spotlight(el.getBoundingClientRect());
    }
    locate();
    const handle = requestAnimationFrame(locate);
    window.addEventListener("resize", locate);
    return () => {
      cancelAnimationFrame(handle);
      window.removeEventListener("resize", locate);
    };
  }, [target]);
  const sent = account?.history.find((item) => item.kind === "sent");
  const payment =
    mode !== "mock"
      ? null
      : step === 6 && sent
        ? { amount: sent.amount, recipient: sent.party }
        : step === 10 && request
          ? { amount: request.amount, recipient: request.merchant, agent: request }
          : null;
  return (
    <>
      {step === 9 && (
        <GlassPanel className="notice flex-line" data-focus="reissue">
          <Icon name="restart" />
          <div>
            Reissue your credential<p className="sub">Keep the signer · save a new kit</p>
          </div>
        </GlassPanel>
      )}
      {step === 8 && (
        <GlassPanel className="notice flex-line">
          <Icon name="lock-keyhole-minimalistic" />
          <div>
            Headset removal<p className="sub">Tour preview · heartbeats stop on lock</p>
          </div>
        </GlassPanel>
      )}
      <dialog
        className={`judge-dialog ${payment ? "with-preview" : ""}`}
        ref={dialog}
        aria-label="Judge mode"
        onCancel={(e) => {
          e.preventDefault();
          setStep(0);
        }}
        onKeyDown={(e) => {
          if (e.key === "ArrowRight") next();
          else if (e.key === "ArrowLeft") setStep(Math.max(1, step - 1));
          else if (e.key.toLowerCase() === "r") setStep(1);
        }}
      >
        {box ? (
          <div
            className="spot"
            style={{
              left: box.left - 8,
              top: box.top - 8,
              width: box.width + 16,
              height: box.height + 16,
            }}
          />
        ) : (
          <div className="shade" />
        )}
        {payment && (
          <div className="preview-holder" inert>
            <ApproveModal
              key={step}
              payment={payment}
              demo={step === 6 ? "Presence" : "Intent"}
              close={() => {}}
            />
          </div>
        )}
        <GlassPanel
          raised
          className={
            "caption " +
            (step === 1
              ? "intro"
              : box && box.right > window.innerWidth - 510 && box.bottom > window.innerHeight - 360
                ? step === 7
                  ? "edge"
                  : "left"
                : "")
          }
        >
          <div className="spread">
            <Chip tone="info" icon="play">
              Judge mode
            </Chip>
            <span className="mono-note">
              {mode === "replay" ? "REPLAYED" : mode?.toUpperCase()} · Step {step} of{" "}
              {captions.length}
            </span>
          </div>
          <div aria-live="polite" key={step}>
            <h2>{title}</h2>
            <h3>What’s happening</h3>
            <p>{text}</p>
          </div>
          <progress aria-label="Tour progress" value={step} max={captions.length} />
          <footer className="flex-line">
            <Button variant="ghost" onClick={() => setStep(0)}>
              Skip tour
            </Button>
            <Button
              variant="ghost"
              aria-label="Replay tour"
              icon="restart"
              onClick={() => setStep(1)}
            />
            <Button variant="ghost" disabled={step === 1} onClick={() => setStep(step - 1)}>
              Back
            </Button>
            <Button variant="primary" icon="alt-arrow-right" onClick={next}>
              {step === 11 ? "Finish tour" : "Next"}
            </Button>
          </footer>
        </GlassPanel>
      </dialog>
    </>
  );
}

"use client";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useApp, type View } from "@/lib/app";
import { museSource } from "@/lib/muse";
import { ApproveModal } from "./ApproveModal";
import { Button, Chip, GlassPanel, Icon } from "./ui";
import "@/styles/tour.css";

const guide = (
  replay: boolean,
  testnet: boolean,
  muse: boolean,
  source: ReturnType<typeof museSource>,
) =>
  [
    [
      "Meet Noha",
      muse
        ? `Follow a payment from a public ${source.headset} recording to a verified ML-DSA signature. The vault checks a separate recording for each step.`
        : "Follow a payment from the EEG signal to a Stellar smart account. The signer checks a fresh reading. The account checks the signer, the spending limit and the last heartbeat.",
      "",
    ],
    [
      "Choose a source",
      source.field
        ? "UNIVERSE replays public Muse S recordings from the lab and a later day in the field. Every signature stays on this device."
        : muse
          ? "This session replays public HEROIC recordings. Each participant wore a Muse 2 headband at home. The mode chip shows the source and where signing happens."
          : "Run make demo for recorded EEG or make dev for interactive mock controls. The mode chip identifies the source. Run make live to connect a named LSL stream.",
      "mode",
    ],
    [
      "Signal check",
      muse
        ? `Choose Open setup to check AF7, AF8, TP9 and TP10. Both ${source.first} readings need enough clean intervals across all four channels.`
        : "Check the four contact indicators first. Mock draws each synthetic channel. Replay shows band power and contact estimates, keeping the raw recording on this device.",
      "signal",
    ],
    [
      "Enroll",
      source.field
        ? "The first and second halves of Lab 1 seal the key. Field A from a later date must recover it and verify a fresh challenge."
        : muse
          ? "Visit 2, the first home visit, seals the key. Choose recording A from a later visit to unlock it. The engine verifies a new challenge against the enrolled signer."
          : "Enrollment builds a reference from earlier recordings. Later readings must match it. In replay, choose Enroll with EEG. Day-one recordings seal the key. Use a later visit to unlock it.",
      "match",
    ],
    [
      testnet ? "Create a testnet account" : "Explore the local wallet",
      testnet
        ? "After unlocking, choose Open Stellar testnet. Review the deposit and destination, then choose Create and fund. A disposable fee payer deploys the ML-DSA account. The local balance stays separate."
        : replay
          ? "Enrollment creates a local wallet with a simulated balance. The vault checks each payment with a return reading and verifies the signature on this device."
          : "The mock account lets you try a payment without calling Stellar. Run make demo to enroll with recorded EEG and create an account on Stellar testnet.",
      "account",
    ],
    [
      "Approve a payment with your mind",
      testnet
        ? "Review the recipient and amount. Check the separate payment reading, then select Approve with your mind. The account checks the signed heartbeat and payment. The tour submits nothing."
        : source.field
          ? "Choose Sign a payment and review the amount and recipient. Field B signs the local instruction. Field A stays reserved for unlock."
          : muse && !testnet
            ? "Choose Sign a payment, review the amount and recipient, then approve with recording B. The engine signs this instruction with a separate set of EEG intervals."
            : replay
              ? "Choose Sign a payment. Review the amount and recipient. A second reading signs that exact instruction with ML-DSA. The transfer stays local."
              : "Review the recipient and amount. The mock engine simulates a blink response before recording a local payment. The tour leaves the balance unchanged.",
      "",
    ],
    [
      "Try to break it",
      muse
        ? "Attack Lab runs fresh local checks and shows archived experiments. For a new check against this vault, choose another participant in Return recording or Signing recording and review the result."
        : replay
          ? "Compare the recorded replay check with the forged-signature receipt. The receipt links to a testnet transaction rejected by the account contract."
          : "Attack Lab runs ten local checks. Try a changed signature or a stale heartbeat. The quantum break of the fee-payer key is simulated.",
      "lab",
    ],
    [
      replay && !testnet
        ? "The local signing window"
        : replay
          ? "Two 90-second windows"
          : "Take the headset off",
      replay && !testnet
        ? "A verified recording opens the vault for 90 seconds. The vault closes when time runs out or all available signing recordings have been used."
        : replay
          ? "A return reading unlocks the local vault for 90 seconds. On Stellar, the contract starts its own 90-second window when it accepts a signed heartbeat."
          : "The mock session locks when you remove the headset. Heartbeats stop. The stale heartbeat check compares spending at 90 and 91 seconds.",
      "heartbeat",
    ],
    [
      "Reissue your credential",
      replay
        ? "In Security, choose Reissue credential and verify a return reading. Noha renews the credential and replaces the encrypted local backup while keeping the same signer."
        : "Reissue creates a fresh mock credential for the same signer. Save a new recovery kit. Earlier mock kits still work with a matching signal.",
      "reissue",
    ],
    [
      "Agent guardrails",
      muse
        ? "Review the local agent’s merchant, amount and reason. An approval uses its own return recording and counts toward the local spending limit."
        : "The agent has a per-payment limit and a merchant list. Review an over-budget request before approving it. The guarded contract tests run on a local ledger.",
      "",
    ],
    [
      "Transparency",
      muse
        ? `Check which ${source.study} recordings took part in the replay. The metrics report covers separate studies. Download a local receipt from Security to inspect the signature.`
        : "Compare genuine and other-person results, enrollment failures and the cost of signature checks. Use make demo to inspect the recorded cross-day measurements.",
      "evidence",
    ],
  ] as const;

export function JudgeMode({ step, setStep }: { step: number; setStep: (value: number) => void }) {
  const { account, request, mode, vault, go } = useApp();
  const replay = mode === "replay";
  const captions = guide(
    replay,
    replay && !!vault?.testnet,
    !!vault?.muse,
    museSource(vault?.museProfile),
  );
  const [title, text, target] = captions[step - 1];
  const links: Record<number, [string, View]> = {
    2: ["Open setup", "onboarding"],
    3: ["Check signal", "console"],
    4: account ? ["Review credential", "security"] : ["Start enrollment", "onboarding"],
    5:
      vault?.testnet && account ? ["Review testnet account", "testnet"] : ["Open wallet", "wallet"],
    6: account
      ? ["Review a payment", vault?.testnet ? "testnet" : "send"]
      : ["Start enrollment", "onboarding"],
    7: ["Open Attack Lab", "attacks"],
    9: ["Open Security", "security"],
    10: ["Review agent requests", "agents"],
    11: ["Explore measurements", "transparency"],
  };
  const jump = links[step];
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
            Reissue your credential
            <p className="sub">
              {replay ? "Same signer · new local backup" : "Keep the signer · save a new kit"}
            </p>
          </div>
        </GlassPanel>
      )}
      {step === 8 && mode === "mock" && (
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
              {replay ? "REPLAYED" : (mode?.toUpperCase() ?? "OFFLINE")} · Step {step} of{" "}
              {captions.length}
            </span>
          </div>
          <div aria-live="polite" key={step}>
            <h2>{title}</h2>
            <h3>What’s happening</h3>
            <p>{text}</p>
          </div>
          {jump && (
            <Button
              onClick={() => {
                setStep(0);
                go(jump[1]);
              }}
            >
              {jump[0]}
            </Button>
          )}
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

"use client";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { shorten, useApp, type View } from "@/lib/app";
import { museSource } from "@/lib/muse";
import archived from "../../../../deployments/muse-console.json";
import { ApproveModal } from "./ApproveModal";
import { Button, Chip, DetailRow, GlassPanel, Icon, Mindprint } from "./ui";
import "@/styles/tour.css";

const guide = (
  replay: boolean,
  testnet: boolean,
  muse: boolean,
  source: ReturnType<typeof museSource>,
  simulatedWake: boolean,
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
          ? "This session replays public HEROIC recordings from a Muse 2 headband. Try participant 5. The mode chip identifies the source on every screen."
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
          ? "Visit 2 seals the key. Enrollment is fast-forwarded. Test the encrypted backup, then unlock with Visit 4 A. The engine verifies a fresh signature from the same signer."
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
        ? muse
          ? "Review the amount and recipient. Visit 4 A authorizes the heartbeat. Visit 4 B signs the payment when you choose Approve with your mind. Inspect both hashes on Stellar Expert."
          : "Review the recipient and amount. Check the separate payment reading, then select Approve with your mind. The account checks the signed heartbeat and payment. The tour submits nothing."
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
      testnet
        ? "Open Attack Lab to submit a disposable transfer on Stellar testnet. Try a forged signature or the simulated quantum key break. Even a failed transaction has a receipt."
        : muse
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
        : simulatedWake
          ? "A match opens the vault for 90 seconds. While awake, the funded account gets a heartbeat every 30 seconds. Choose Drowsy or Asleep to stop them. After 90 seconds, Stellar blocks spending."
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
      replay ? "agents" : "",
    ],
    [
      "Transparency",
      muse
        ? `Check which ${source.study} recordings took part in the replay. The metrics report covers separate studies. Download a local receipt from Security to inspect the signature.`
        : "Compare genuine and other-person results, enrollment failures and the cost of signature checks. Use make demo to inspect the recorded cross-day measurements.",
      "evidence",
    ],
  ] as const;

// The tour can show an intent before enrollment without creating a local account.
function ReplayReview({ agent }: { agent: boolean }) {
  return (
    <GlassPanel raised className="tour-approval">
      <div className="approval-layout step-Intent">
        <aside className="approval-stage">
          <div className="spread">{agent ? "Agent request" : "Approve with your mind"}</div>
          <Mindprint>
            <Icon name={agent ? "cpu" : "pulse"} size="lg" />
          </Mindprint>
          <div className="mono-note">REPLAYED · Tour preview</div>
        </aside>
        <section className="approval-body">
          <Chip icon={agent ? "cpu" : "global"}>
            {agent ? "Example · Local agent" : "Archived · Stellar testnet"}
          </Chip>
          <h2>{agent ? "Review a flight change" : "Review the payment"}</h2>
          <div className="decision-details">
            <strong className="ticket-amount">
              {agent ? "86.00" : archived.transfer.amount} <span>XLM</span>
            </strong>
            {agent ? (
              <>
                <DetailRow label="Merchant">Northwind Air</DetailRow>
                <DetailRow label="Agent budget">50 XLM per payment</DetailRow>
                <DetailRow label="Over budget">Needs approval</DetailRow>
              </>
            ) : (
              <>
                <DetailRow label="From">{shorten(archived.wallet)}</DetailRow>
                <DetailRow label="To">{shorten(archived.transfer.recipient)}</DetailRow>
                <DetailRow label="Heartbeat">Ledger {archived.receipts.heartbeat.ledger}</DetailRow>
                <DetailRow label="Payment">Ledger {archived.receipts.payment.ledger}</DetailRow>
              </>
            )}
          </div>
        </section>
      </div>
    </GlassPanel>
  );
}

export function JudgeMode({ step, setStep }: { step: number; setStep: (value: number) => void }) {
  const { account, request, mode, vault, go, latest, pauseTour } = useApp();
  const labels = latest["system.mode"]?.labels ?? [];
  const simulatedWake = labels.some((label) => label.includes("Simulated wake"));
  const fallback = labels.find((label) => /fallback/i.test(label));
  const replay = mode === "replay";
  const captions = guide(
    replay,
    replay && !!vault?.testnet,
    !!vault?.muse,
    museSource(vault?.museProfile),
    simulatedWake,
  );
  const [title, text, target] = captions[step - 1];
  const links: Record<number, [string, View]> = {
    2: ["Open setup", "onboarding"],
    3: ["Check signal", replay && !account ? "onboarding" : "console"],
    4: account ? ["Review credential", "security"] : ["Start enrollment", "onboarding"],
    5: !account
      ? ["Start enrollment", "onboarding"]
      : vault?.testnet
        ? ["Review testnet account", "testnet"]
        : ["Open wallet", "wallet"],
    6: account
      ? ["Review a payment", vault?.testnet ? "testnet" : "send"]
      : ["Start enrollment", "onboarding"],
    7: ["Open Attack Lab", "attacks"],
    8: [
      simulatedWake && account ? "Try the wake controls" : "Inspect the window",
      simulatedWake && account ? "testnet" : "console",
    ],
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
  const preview =
    replay && ((step === 6 && vault?.muse && vault.testnet) || (step === 10 && !account));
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
        className={`judge-dialog ${payment || preview ? "with-preview" : ""}`}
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
        {preview && (
          <div className="preview-holder">
            <ReplayReview agent={step === 10} />
          </div>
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
            {step === 1 && (
              <p className="tour-note">
                About 3 minutes · Next previews each step without submitting a payment.
                {fallback && ` ${fallback}`}
              </p>
            )}
            {step === 2 && simulatedWake && (
              <p className="tour-note">Wake and blink responses are simulated.</p>
            )}
            {vault?.testnet && vault.muse && (step === 5 || step === 6) && (
              <a
                className="tour-note flex-line"
                target="_blank"
                rel="noreferrer"
                href={
                  step === 5
                    ? `https://stellar.expert/explorer/testnet/contract/${archived.wallet}`
                    : `https://stellar.expert/explorer/testnet/tx/${archived.receipts.payment.hash}`
                }
              >
                Archived {step === 5 ? "account" : "payment"} ·{" "}
                {shorten(step === 5 ? archived.wallet : archived.receipts.payment.hash)}{" "}
                <Icon name="arrow-right-up" size="sm" />
              </a>
            )}
          </div>
          {jump && (
            <Button
              onClick={() => {
                pauseTour(Math.min(captions.length, step + 1));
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

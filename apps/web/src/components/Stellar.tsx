"use client";

import type { LedgerStep, TestnetState, VaultSnapshot } from "@noha/protocol";
import { useEffect, useRef, useState } from "react";
import { validAddress } from "@/lib/address";
import { decimal, stroops } from "@/lib/amount";
import { shorten, useApp } from "@/lib/app";
import { stellarApi, vaultApi } from "@/lib/vault";
import { readingName, signingReading } from "./CrossDay";
import { ReplayWake, useReplayWake } from "./Presence";
import {
  Button,
  Chip,
  DetailRow,
  GlassPanel,
  Heading,
  Icon,
  Mindprint,
  TestnetHeartbeat,
  useClock,
} from "./ui";
import "@/styles/stellar.css";

const explorer = "https://stellar.expert/explorer/testnet/";

function paymentTitle(amount: string, recipient: string | null) {
  return `${recipient ? "Send" : "Return"} ${amount === "1.00" ? "1" : amount} XLM`;
}

function Ledger({ state }: { state: TestnetState }) {
  const { visible: demo } = useReplayWake();
  const steps = (
    [
      ["Friendbot", "Create fee payer"],
      ["deploy", "Deploy smart account"],
      ["fund", `Fund ${state.amount} XLM`],
      ["heartbeat", "Confirm heartbeat"],
      ["payment", paymentTitle(state.amount, state.recipient)],
    ] as const
  ).slice(demo ? 1 : 0);
  const active = state.phase === "creating" || state.phase === "signing";
  const count = steps.filter(([name]) =>
    state.steps.some((row) => row.action === name && row.status === "SUCCESS"),
  ).length;
  const pending = steps.findIndex(
    ([name]) => !state.steps.some((row) => row.action === name && row.status === "SUCCESS"),
  );
  return (
    <GlassPanel className="stellar-ledger">
      <div className="spread">
        <Heading eyebrow="Network activity" title="Stellar testnet" />
        <Chip tone={count === steps.length ? "present" : "neutral"}>
          {count} / {steps.length}
        </Chip>
      </div>
      <ol>
        {steps.map(([name, title], i) => {
          const row = state.steps.find((item) => item.action === name);
          return (
            <Record
              key={name}
              title={title}
              index={i}
              row={row}
              working={active && pending === i}
            />
          );
        })}
      </ol>
      <p className="sub">
        Select a transaction hash to inspect it on Stellar Expert. Fees are in stroops.
      </p>
    </GlassPanel>
  );
}
function Record({
  title,
  index,
  row,
  working,
}: {
  title: string;
  index: number;
  row?: LedgerStep;
  working: boolean;
}) {
  const done = row?.status === "SUCCESS",
    failed = ["ERROR", "FAILED"].includes(row?.status ?? "");
  return (
    <li data-state={done ? "done" : failed ? "error" : working ? "working" : "waiting"}>
      <span className="orb">
        {done ? <Icon name="check" /> : failed ? <Icon name="close" /> : index + 1}
      </span>
      <div>
        <h3>{title}</h3>
        <span className="sub">
          {done
            ? "Confirmed"
            : failed
              ? "Rejected"
              : working
                ? "In progress"
                : (row?.status ?? "Waiting")}
          {row && row.ledger !== "unavailable" && ` · Ledger ${row.ledger}`}
          {row && row.fee !== "unavailable" && ` · Fee ${row.fee}`}
        </span>
        {row?.hash && (
          <a
            href={`${explorer}tx/${row.hash}`}
            target="_blank"
            rel="noreferrer"
            aria-label={`View ${title} transaction`}
            title={row.hash}
          >
            {shorten(row.hash)} <Icon name="arrow-right-up" size="sm" />
          </a>
        )}
      </div>
    </li>
  );
}

function Accounts({ state }: { state: TestnetState }) {
  return (
    <details className="stellar-accounts">
      <summary>Account details</summary>
      {state.wallet && (
        <DetailRow label="Smart account">
          <a href={`${explorer}contract/${state.wallet}`} target="_blank" rel="noreferrer">
            <code>{state.wallet}</code> <Icon name="arrow-right-up" size="sm" />
          </a>
        </DetailRow>
      )}
      {state.payer && (
        <DetailRow label="Fee payer">
          <code>{state.payer}</code>
        </DetailRow>
      )}
      {state.recipient && (
        <DetailRow label="Recipient">
          <code>{state.recipient}</code>
        </DetailRow>
      )}
      <DetailRow label="Signer">
        <code>{state.commitment}</code>
      </DetailRow>
    </details>
  );
}

export function Stellar() {
  const { vault, go, mode } = useApp();
  if (!vault?.testnet || !vault.account)
    return (
      <GlassPanel className="stellar-empty">
        <Icon name="global" size="lg" />
        <h2>{vault?.testnet ? "Enroll your signer" : "Stellar testnet is off"}</h2>
        <p>
          {vault?.museProfile === "v6" || vault?.museProfile === "v7"
            ? "The UNIVERSE replay verifies signatures on this device. Open your local wallet to sign a simulated payment."
            : vault?.testnet
              ? "Set up your EEG vault before creating a testnet account."
              : vault?.muse
                ? "Start with make demo to review a public Muse 2 payment."
                : mode === "mock"
                  ? "Run make demo to use the testnet wallet."
                  : "Start the engine with make demo to enable testnet review."}
        </p>
        <Button variant="primary" onClick={() => go(vault?.testnet ? "onboarding" : "console")}>
          {vault?.testnet ? "Get started" : "Neural Console"}
        </Button>
      </GlassPanel>
    );
  return (
    <Session vault={vault} signer={vault.account.credentialId} key={vault.account.credentialId} />
  );
}

function Session({ vault, signer }: { vault: VaultSnapshot; signer: string }) {
  const { go, present, unlock, setVault, refresh } = useApp();
  const wake = useReplayWake();
  const [live, update] = useState<TestnetState>();
  const [newSession, start] = useState<string>();
  const [chosen, pick] = useState(5);
  const [entry, enter] = useState("1.00");
  const [custom, setCustom] = useState(false);
  const [address, setAddress] = useState("");
  const [error, fail] = useState("");
  const [busy, setBusy] = useState(false);
  const [probe, reload] = useState(0);
  const sending = useRef(false);
  const now = useClock();
  const left = Math.max(0, Math.ceil(((vault.unlockedUntil ?? 0) - now) / 1000));
  // biome-ignore lint/correctness/useExhaustiveDependencies: restart polling after submissions and manual refresh.
  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    async function read() {
      try {
        const current = await stellarApi.state();
        if (!active) return;
        if (!sending.current) update(current);
        timer = setTimeout(read, ["creating", "signing"].includes(current.phase) ? 900 : 5000);
      } catch {
        if (active) fail("Check the engine connection and refresh the testnet activity.");
      }
    }
    read();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [probe]);
  async function run(fn: () => Promise<void>) {
    if (sending.current) return;
    sending.current = true;
    setBusy(true);
    fail("");
    try {
      await fn();
    } catch (reason) {
      fail(reason instanceof Error ? reason.message : "Refresh before trying again.");
      refresh();
    } finally {
      sending.current = false;
      setBusy(false);
      reload((n) => n + 1);
    }
  }
  const previousSigner = live?.commitment && live.commitment !== signer;
  const draft = entry.startsWith(".") ? `0${entry}` : entry;
  const value = /^[01](?:\.[0-9]{0,2})?$/.test(draft) ? stroops(draft) : 0n;
  const validAmount = value > 0n && value <= 10_000_000n;
  const validRecipient = !custom || validAddress(address);
  const target = custom ? address : null;
  const processing = live?.phase === "creating" || live?.phase === "signing";
  const state: TestnetState | undefined =
    live && (newSession === live.session || (previousSigner && !processing))
      ? {
          ...live,
          phase: "idle",
          steps: [],
          payer: null,
          wallet: null,
          commitment: null,
          error: null,
          amount: "1.00",
          recipient: null,
        }
      : live;
  if (!state)
    return (
      <GlassPanel className="stellar-empty">
        <p role="status">{error || "Reading testnet activity…"}</p>
        {error && (
          <Button
            onClick={() => {
              fail("");
              reload((n) => n + 1);
            }}
          >
            Retry
          </Button>
        )}
      </GlassPanel>
    );
  const { phase, payer, wallet, amount, recipient } = state;
  const waiting = phase === "creating" || phase === "signing";
  const same = state.commitment === signer;
  const done = phase === "complete";
  const failed = phase === "failed";
  const funded = phase === "funded" && same;
  const report = done || failed;
  const current = state.steps.at(-1);
  const signed = state.steps.find((row) => row.action === "payment" && row.status === "SUCCESS");
  const choice = vault.minutes.filter(
    (n) =>
      n !== vault.unlockMinute &&
      !vault.usedMinutes.includes(n) &&
      (!vault.muse || Math.ceil(n / 2) === Math.ceil((vault.unlockMinute ?? 0) / 2)),
  );
  const minute = choice.includes(chosen) ? chosen : signingReading(vault, choice);
  const expired = !present || !minute || left < 30;
  const needsUnlock = !waiting && !report && expired;
  const title =
    previousSigner && waiting
      ? "Finishing the previous session"
      : done
        ? "Payment confirmed"
        : failed
          ? signed
            ? "Payment recorded"
            : "Testnet run stopped"
          : phase === "creating"
            ? "Creating your account"
            : phase === "signing"
              ? current?.action === "payment"
                ? "Confirming payment"
                : "Verifying both readings"
              : funded
                ? `${paymentTitle(amount, recipient)}?`
                : "Create a smart account";
  const description = done
    ? `${amount} test XLM ${recipient ? "sent to the reviewed account" : "returned to the fee payer"}. Your local balance is unchanged.`
    : failed
      ? state.error
      : waiting
        ? "You can leave this page and return to check progress. Keep the engine running."
        : funded
          ? "Confirm a heartbeat and a payment with two different return readings. Both transactions are public."
          : wake.visible
            ? "The funded demo payer deploys your EEG account and deposits the amount below. You’ll review the payment separately."
            : "Friendbot funds the testnet fee payer. It deploys your EEG account and deposits the amount below. You’ll review the payment separately.";
  const review = {
    network: "testnet",
    revision: vault.revision,
    session: state.session,
    commitment: signer,
  } as const;
  async function open() {
    if (present) setVault(await vaultApi.lock(vault.revision));
    unlock();
  }
  return (
    <div className="stellar-grid">
      <GlassPanel className="stellar-main">
        <div className="spread">
          <Chip icon="global" tone={done ? "present" : "info"}>
            Stellar testnet
          </Chip>
          <Button variant="ghost" onClick={() => go("wallet")} icon="wallet">
            Local wallet
          </Button>
        </div>
        <div className="stellar-visual" data-working={waiting} data-done={done}>
          <Mindprint
            quiet={!waiting}
            progress={
              (state.steps.filter(
                (step) =>
                  step.status === "SUCCESS" && (!wake.visible || step.action !== "Friendbot"),
              ).length *
                100) /
              (wake.visible ? 4 : 5)
            }
          >
            <Icon
              name={
                done
                  ? "check-circle"
                  : failed
                    ? "danger-triangle"
                    : waiting
                      ? "pulse"
                      : funded
                        ? "plain-3"
                        : "xlm"
              }
              size="lg"
            />
          </Mindprint>
        </div>
        <header aria-live="polite">
          <h2>{title}</h2>
          <p>{description}</p>
        </header>
        {funded && wallet && payer ? (
          <div className="stellar-ticket">
            <DetailRow label="From">
              <code>{shorten(wallet)}</code>
            </DetailRow>
            <DetailRow label={recipient ? "Send to" : "Return to fee payer"}>
              <code>{recipient ?? payer}</code>
            </DetailRow>
            <DetailRow label="Amount">{amount} test XLM</DetailRow>
            {!expired && (
              <div className="day-fields">
                <div>
                  Heartbeat
                  <span className="flex-line">
                    <Icon name="heart-pulse" />
                    {readingName(vault, vault.unlockMinute)}
                  </span>
                </div>
                <label>
                  Payment reading
                  <select
                    aria-label="Payment reading"
                    value={minute}
                    onChange={(e) => pick(Number(e.target.value))}
                  >
                    {choice.map((n) => (
                      <option value={n} key={n}>
                        {readingName(vault, n)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            )}
          </div>
        ) : !waiting && !report ? (
          <div className="stellar-ticket">
            <DetailRow label="Enrolled signer">
              <code>{shorten(signer)}</code>
            </DetailRow>
            <div className="day-fields">
              <label>
                Deposit (test XLM)
                <input
                  className="flex-line"
                  inputMode="decimal"
                  autoComplete="off"
                  value={entry}
                  disabled={busy}
                  aria-invalid={!validAmount}
                  onChange={(e) => enter(e.target.value)}
                  onBlur={() => validAmount && enter(decimal(value))}
                />
              </label>
              <label>
                Payment recipient
                <select
                  disabled={busy}
                  value={custom ? "custom" : "payer"}
                  onChange={(e) => setCustom(e.target.value === "custom")}
                >
                  <option value="payer">Fee payer</option>
                  <option value="custom">Testnet address</option>
                </select>
              </label>
            </div>
            {custom && (
              <div className="day-fields">
                <label>
                  Existing Stellar testnet account
                  <input
                    className="flex-line"
                    autoComplete="off"
                    spellCheck={false}
                    placeholder="G…"
                    disabled={busy}
                    value={address}
                    aria-invalid={!!address && !validRecipient}
                    onChange={(e) => setAddress(e.target.value.trim())}
                  />
                </label>
              </div>
            )}
            {validRecipient && target && (
              <DetailRow label="Send to">
                <code>{target}</code>
              </DetailRow>
            )}
            {!validAmount && (
              <p className="day-error" role="alert">
                Enter 0.01 to 1.00 test XLM with up to two decimal places.
              </p>
            )}
            {!validRecipient && address && (
              <p className="day-error" role="alert">
                Check the 56-character G address and its checksum.
              </p>
            )}
            <p className="sub">
              Deposit 0.01 to 1.00 test XLM. The amount and recipient lock at creation. Public keys
              and signed transactions appear on testnet. EEG stays on this device.
            </p>
          </div>
        ) : (
          <div className="stellar-ticket">
            <DetailRow label="Network">
              {phase === "creating"
                ? "Preparing account"
                : phase === "signing"
                  ? "Waiting for ledger"
                  : done
                    ? "Confirmed"
                    : "Check activity"}
            </DetailRow>
            {done && <DetailRow label="Verified balance">0.00 test XLM</DetailRow>}
            <DetailRow label="Authorization">ML-DSA-44</DetailRow>
          </div>
        )}
        {wake.visible && !report && (
          <>
            <ReplayWake />
            <p className="sub">
              Funding authorizes a public heartbeat every 30 seconds while the vault is unlocked and
              the replay is awake. Drowsy or asleep locks the vault and stops new heartbeats.
            </p>
          </>
        )}
        {wake.visible && <TestnetHeartbeat />}
        {state.payer && <Accounts state={state} />}
        {previousSigner && !waiting && (
          <details className="stellar-accounts">
            <summary>Previous signer’s activity</summary>
            <Ledger state={live} />
            {live.phase === "complete" && (
              <Button disabled={busy} onClick={() => run(() => stellarApi.download(live.session))}>
                Download previous proof
              </Button>
            )}
          </details>
        )}
        {error && (
          <div role="alert" className="day-error">
            {error}{" "}
            <Button
              onClick={() => {
                fail("");
                reload((n) => n + 1);
              }}
            >
              Refresh
            </Button>
          </div>
        )}
        {needsUnlock && !wake.paused && (
          <p className="sub">
            {present
              ? "Refresh the unlock to allow time for ledger confirmation."
              : "Unlock with a return recording to continue."}
          </p>
        )}
        {funded && !expired && (
          <p className="mono-note">REPLAYED · {left} s left · Fees paid by the testnet fee payer</p>
        )}
        <footer>
          {waiting ? (
            <p className="day-progress flex-line" role="status">
              <Icon name="pulse" />{" "}
              {current?.action === "heartbeat"
                ? "Confirming heartbeat…"
                : current?.action === "payment"
                  ? "Checking ledger…"
                  : phase === "creating"
                    ? "Waiting for Stellar…"
                    : "Checking the EEG signer…"}
            </p>
          ) : done ? (
            <>
              <Button
                icon="download-minimalistic"
                disabled={busy}
                onClick={() => run(() => stellarApi.download(state.session))}
              >
                Download proof
              </Button>
              {signed?.hash && (
                <a
                  className="ui-button primary"
                  href={`${explorer}tx/${signed.hash}`}
                  target="_blank"
                  rel="noreferrer"
                >
                  View payment <Icon name="arrow-right-up" />
                </a>
              )}
            </>
          ) : failed ? (
            <Button onClick={() => go("console")}>Neural Console</Button>
          ) : needsUnlock ? (
            <Button
              variant="primary"
              disabled={busy || wake.paused}
              onClick={() => run(open)}
              icon="soundwave"
            >
              {present ? "Refresh unlock" : "Unlock with EEG"}
            </Button>
          ) : funded && wallet && payer && vault.unlockMinute ? (
            <Button
              variant="primary"
              icon="soundwave"
              disabled={busy || wake.paused}
              onClick={() =>
                run(async () =>
                  update(
                    await stellarApi.pay({
                      ...review,
                      action: "heartbeat-and-pay",
                      amount,
                      recipient,
                      wallet,
                      payer,
                      heartbeat: vault.unlockMinute as number,
                      minute,
                    }),
                  ),
                )
              }
            >
              Approve with your mind
            </Button>
          ) : (
            <Button
              variant="primary"
              icon="global"
              disabled={busy || wake.paused || !validAmount || !validRecipient}
              onClick={() =>
                run(async () =>
                  update(
                    await stellarApi.create({
                      ...review,
                      action: "create-and-fund",
                      amount: decimal(value),
                      recipient: target,
                    }),
                  ),
                )
              }
            >
              Create and fund
            </Button>
          )}
        </footer>
        {report && (
          <Button
            variant="ghost"
            icon="restart"
            disabled={busy}
            onClick={() => {
              start(state.session);
              enter("1.00");
              setCustom(false);
              setAddress("");
            }}
          >
            New account
          </Button>
        )}
      </GlassPanel>
      <Ledger
        state={
          phase === "idle"
            ? {
                ...state,
                amount: validAmount ? decimal(value) : "—",
                recipient: target,
              }
            : state
        }
      />
    </div>
  );
}

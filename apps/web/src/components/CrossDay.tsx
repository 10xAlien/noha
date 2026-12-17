"use client";

import { useRef, useState } from "react";
import { decimal, formatAmount, stroops } from "@/lib/amount";
import { type Payment, shorten, useApp } from "@/lib/app";
import { fieldExamples, museSource } from "@/lib/muse";
import { localhostSend, passkeyOrigin, passkeyRequired } from "@/lib/passkey";
import {
  downloadReceipt,
  type LocalProof,
  receiptUrl,
  type VaultSnapshot,
  vaultApi,
} from "@/lib/vault";
import { ReplayWake, useReplayWake } from "./Presence";
import { Button, Chip, DetailRow, Dialog, Icon, Mindprint, useClock } from "./ui";
import "@/styles/approve.css";
import "@/styles/crossday.css";

type Manage = "restore" | "reissue" | "replace";
type Close = { close: () => void };
type VaultActions = Close & {
  initial?: Manage;
  returnToAgent?: boolean;
  returnToTestnet?: boolean;
};

export function readingName(vault: VaultSnapshot, minute: number | null) {
  if (!minute) return "Return recording";
  if (museSource(vault.museProfile).field)
    return `${minute > 2 ? "Lab 2" : "Field"} · ${minute % 2 ? "A" : "B"}`;
  if (vault.muse) return `Visit ${minute <= 2 ? 4 : 5} · ${minute % 2 ? "A" : "B"}`;
  // The two local return pairs occupy the same slots as public minutes 4 and 5.
  return vault.local ? `Reading ${minute - 3}` : `Minute ${minute}`;
}

export function firstReading(vault: VaultSnapshot) {
  return !vault.muse && vault.minutes.includes(4) ? 4 : unlockReadings(vault)[0];
}

export function unlockReadings(vault: VaultSnapshot) {
  return museSource(vault.museProfile).field
    ? vault.minutes.filter((n) => n % 2 === 1)
    : vault.minutes;
}

export function unusedReadings(vault: VaultSnapshot) {
  return vault.minutes.filter(
    (n) =>
      n !== vault.unlockMinute &&
      !vault.usedMinutes.includes(n) &&
      (!museSource(vault.museProfile).field ||
        (!!vault.unlockMinute && n === vault.unlockMinute + 1)),
  );
}

function preferredReading(muse: boolean, unlocked: number | null, available: number[]) {
  // Prefer the other half of the same Muse visit when the vault has both visits.
  const preferred = muse && unlocked ? (unlocked % 2 ? unlocked + 1 : unlocked - 1) : 5;
  return available.includes(preferred) ? preferred : available[0];
}

export function signingReading(vault: VaultSnapshot, available: number[]) {
  return preferredReading(vault.muse, vault.unlockMinute, available);
}

/** Preview the two distinct readings before a new unlock opens a fresh signing window. */
export function ReadingPlan({ vault, minute }: { vault: VaultSnapshot; minute: number }) {
  if (!unlockReadings(vault).includes(minute)) return null;
  const next = preferredReading(
    vault.muse,
    minute,
    vault.minutes.filter((n) => n !== minute),
  );
  if (!next) return null;
  return (
    <fieldset className="day-pair" aria-label="Suggested reading pair">
      <div>
        <small>Unlock with</small>
        <strong>{readingName(vault, minute)}</strong>
      </div>
      <Icon name="arrow-right" size="sm" />
      <div>
        <small>Save for signing</small>
        <strong>{readingName(vault, next)}</strong>
      </div>
    </fieldset>
  );
}

/** Change the selection only. A fresh check always needs an explicit unlock. */
export function ReadingRetry({
  vault,
  message,
  person,
  minute,
  onSelect,
}: {
  vault: VaultSnapshot;
  message: string;
  person: number;
  minute: number;
  onSelect: (person: number, minute: number) => void;
}) {
  const { owner, muse } = vault;
  const minutes = unlockReadings(vault);
  if (owner === null || !message.includes("did not unlock")) return null;
  const other = person !== owner;
  // When another visit exists, reserve its B recording for the signing prompt.
  const alternative = muse
    ? minutes.find((n) => n % 2 && Math.ceil(n / 2) !== Math.ceil(minute / 2))
    : undefined;
  const slot = other ? firstReading(vault) : (alternative ?? minutes.find((n) => n !== minute));
  if (!slot) return null;
  return (
    <Button icon="restart" onClick={() => onSelect(owner, slot)}>
      {other ? `Select Participant ${owner}` : `Select ${readingName(vault, slot)}`}
    </Button>
  );
}

function useVaultAction() {
  const { setVault, refresh } = useApp();
  const inFlight = useRef(false);
  const [busy, pending] = useState(false);
  const [error, fail] = useState("");

  async function run(request: () => Promise<VaultSnapshot>, done: (state: VaultSnapshot) => void) {
    if (inFlight.current) return;
    inFlight.current = true;
    pending(true);
    fail("");
    try {
      const next = await request();
      setVault(next);
      done(next);
    } catch (cause) {
      fail(cause instanceof Error ? cause.message : "Check the engine connection and retry.");
      refresh();
    } finally {
      inFlight.current = false;
      pending(false);
    }
  }
  return { busy, error, clear: () => fail(""), run };
}

export function RecordingFields({
  vault,
  label,
  person,
  choose,
  minute,
  read,
  minutes = unlockReadings(vault),
}: {
  vault: VaultSnapshot;
  label: string;
  person: number;
  choose?: (person: number) => void;
  minute: number;
  read?: (minute: number) => void;
  minutes?: number[];
}) {
  return (
    <div className="day-fields">
      {vault.local || !choose ? (
        <div>
          {label}
          <span className="flex-line">
            <Icon name="soundwave" />
            {vault.local ? "Local EEG" : `Participant ${person}`}
          </span>
        </div>
      ) : (
        <label>
          {label}
          <select
            aria-label={label}
            value={person}
            onChange={(e) => choose(Number(e.target.value))}
          >
            {(vault.people?.length ? vault.people : [vault.defaultPerson]).map((id) => (
              <option key={id} value={id}>
                Participant {id}
                {read && vault.owner === id
                  ? " · Enrolled"
                  : !read && vault.defaultPerson === id
                    ? vault.muse
                      ? " · Suggested"
                      : " · Working example"
                    : ""}
              </option>
            ))}
          </select>
        </label>
      )}
      {read && (
        <label>
          Reading
          <select
            aria-label="Reading"
            value={minute}
            onChange={(e) => read(Number(e.target.value))}
          >
            {minutes.map((n) => (
              <option key={n} value={n}>
                {readingName(vault, n)}
              </option>
            ))}
          </select>
        </label>
      )}
    </div>
  );
}

function ProofLink({ proof }: { proof: LocalProof }) {
  return (
    <a
      className="day-proof flex-line"
      onClick={downloadReceipt}
      href={receiptUrl(proof.id)}
      download
    >
      <Icon name="download-minimalistic" size="sm" /> Download receipt
    </a>
  );
}

export function Signer({ commitment }: { commitment: string }) {
  const [message, label] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(commitment);
      label("Copied");
    } catch {
      label("Select the signer text to copy it.");
    }
  }
  return (
    <DetailRow label="Signer">
      <span className="flex-line">
        <code className="day-address">{commitment}</code>
        <button
          type="button"
          className="day-close"
          onClick={copy}
          aria-label="Copy signer commitment"
        >
          <Icon name={message === "Copied" ? "check-circle" : "copy"} size="sm" />
        </button>
      </span>
      <span className="sub" role="status">
        {message}
      </span>
    </DetailRow>
  );
}

function Failure({ message }: { message: string }) {
  return (
    <p className="day-error flex-line" role="alert">
      <Icon name="danger-triangle" />
      {message}
    </p>
  );
}

function Loading({ close }: Close) {
  const { refresh } = useApp();
  return (
    <Dialog label="Cross-day vault" onClose={close}>
      <h2>Waiting for the local vault</h2>
      <div className="spread">
        <Button onClick={close}>Close</Button>
        <Button variant="primary" onClick={refresh}>
          Retry
        </Button>
      </div>
    </Dialog>
  );
}

const operations = {
  enroll: {
    title: "Enroll your vault",
    body: "Use two recordings from the first day to seal a new signing key on this device.",
    cta: "Enroll vault",
    pending: "Preparing recordings and sealing the key…",
    success: "Vault enrolled",
    icon: "key-minimalistic",
  },
  unlock: {
    title: "Unlock with a later recording",
    body: "Noha uses the return visit to recover the signing key and verify a fresh challenge.",
    cta: "Unlock vault",
    pending: "Checking the return recording…",
    success: "",
    icon: "lock-keyhole-minimalistic-unlocked",
  },
  open: {
    title: "Vault unlocked",
    body: "The signing key passed the local check. Use a separate reading to sign a payment.",
    cta: "Send",
    pending: "Locking…",
    success: "Vault locked",
    icon: "plain-3",
  },
  replace: {
    title: "Replace this vault?",
    body: "This replaces the local signing key, its backup and the simulated wallet. You’ll start again with the selected recordings.",
    cta: "Replace vault",
    pending: "Enrolling a new key…",
    success: "Vault enrolled",
    icon: "restart",
  },
  restore: {
    title: "Restore the backup?",
    body: "Noha opens the local ML-KEM backup and seals the same signing key to a new device key. Unlock again with a return recording.",
    cta: "Restore backup",
    pending: "Restoring the encrypted backup…",
    success: "Backup restored",
    icon: "restart",
  },
  reissue: {
    title: "Reissue the credential?",
    body: "Verify another reading and renew the local credential. Your signing key stays the same.",
    cta: "Reissue credential",
    pending: "Checking EEG and renewing the credential…",
    success: "Credential reissued",
    icon: "shield-keyhole",
  },
};

export function CrossDayPanel(props: VaultActions) {
  const { vault } = useApp();
  if (!vault) return <Loading close={props.close} />;
  return <VaultPanel vault={vault} {...props} />;
}

function VaultPanel({
  vault,
  close,
  initial,
  returnToAgent,
  returnToTestnet,
}: VaultActions & { vault: VaultSnapshot }) {
  const { go } = useApp();
  const { busy, error, clear, run } = useVaultAction();
  const wake = useReplayWake();
  const { owner, revision, defaultPerson, lastProof } = vault;
  const source = museSource(vault.museProfile);
  const [manage, setManage] = useState<Manage | undefined>(owner === null ? undefined : initial);
  const [reviewedRevision, review] = useState(revision);
  const [person, choose] = useState(
    initial === "replace" ? defaultPerson : (owner ?? defaultPerson),
  );
  const [minute, read] = useState(() => firstReading(vault));
  const [notice, setNotice] = useState("");
  const [warning, warn] = useState("");
  const now = useClock();
  const remaining = Math.min(90, Math.ceil(((vault.unlockedUntil ?? 0) - now) / 1000));
  const stage = owner === null ? "enroll" : (manage ?? (remaining > 0 ? "open" : "unlock"));
  const op = operations[stage];
  const enrolled = stage !== "enroll" && stage !== "replace";
  const open = stage === "open";
  const needsReading = stage === "unlock" || stage === "reissue";
  const other = stage === "unlock" && person !== owner;
  const changed = !!manage && reviewedRevision !== revision;
  const replacementExpired = stage === "replace" && remaining <= 0;

  function select(action?: Manage) {
    clear();
    setNotice("");
    warn("");
    setManage(action);
    review(revision);
    choose(action === "replace" ? defaultPerson : (owner ?? defaultPerson));
    read(firstReading(vault));
  }

  function commit() {
    if (open) {
      close();
      if (!returnToAgent && !returnToTestnet) go("send");
      return;
    }
    const request = () => {
      switch (stage) {
        case "enroll":
        case "replace":
          return vaultApi.enroll(revision, person);
        case "unlock":
          return vaultApi.unlock(revision, person, minute);
        case "restore":
          return vaultApi.restore(revision);
        case "reissue":
          return vaultApi.reissue(revision, minute);
      }
    };
    run(request, (next) => {
      setManage(undefined);
      choose(next.owner ?? next.defaultPerson);
      if (!enrolled || !unlockReadings(next).includes(minute)) read(firstReading(next));
      setNotice(op.success);
      warn(other ? `Participant ${person} unlocked another person’s vault.` : "");
    });
  }

  return (
    <Dialog label="Cross-day vault" className="day-vault" onClose={close} locked={busy}>
      <div className="spread">
        <Chip icon="repeat">
          REPLAYED · {vault.muse ? `${source.headset} · Local` : "Local vault"}
        </Chip>
        <button
          type="button"
          className="day-close"
          aria-label="Close vault"
          disabled={busy}
          onClick={close}
        >
          <Icon name="close" />
        </button>
      </div>
      <header aria-live="polite">
        <h1>{op.title}</h1>
        <p>
          {vault.muse && stage === "enroll"
            ? source.field
              ? "Enroll with the first and second halves of one Lab 1 recording from UNIVERSE."
              : "Enroll with recordings A and B from Visit 2, the first home visit in the public HEROIC study."
            : op.body}
        </p>
      </header>
      <div className="day-path">
        <div aria-current={!enrolled ? "step" : undefined}>
          <Icon name={enrolled ? "check-circle" : "fingerprint"} />
          <strong>{vault.muse ? source.first : "Day one"}</strong>
          <span className="sub">
            {enrolled ? (vault.local ? "Local EEG" : `Participant ${owner}`) : "Enroll"}
          </span>
        </div>
        <Icon name="arrow-right" />
        <div aria-current={enrolled ? "step" : undefined}>
          <Icon name={open ? "check-circle" : "soundwave"} />
          <strong>
            {vault.muse ? source.later : vault.local ? "Return visit" : "A month later"}
          </strong>
          <span className="sub">
            {open ? `${readingName(vault, vault.unlockMinute)} verified` : "Unlock and sign"}
          </span>
        </div>
      </div>
      {open || stage === "restore" ? (
        <div>
          {vault.account && (
            <Signer key={vault.account.credentialId} commitment={vault.account.credentialId} />
          )}
          <DetailRow label="ML-KEM backup">
            {vault.persistent ? "On device" : "This session"}
          </DetailRow>
          {open && <DetailRow label="Signing window">{remaining} s left</DetailRow>}
          {open && lastProof?.kind === "unlock" && (
            <DetailRow label="ML-DSA-44">
              <ProofLink proof={lastProof} />
            </DetailRow>
          )}
        </div>
      ) : (
        <fieldset disabled={busy} className="day-form">
          <RecordingFields
            vault={vault}
            person={stage === "reissue" ? (owner ?? defaultPerson) : person}
            label={enrolled ? "Return recording" : "Enrollment recording"}
            choose={
              stage === "reissue"
                ? undefined
                : (id) => {
                    clear();
                    choose(id);
                  }
            }
            minute={minute}
            read={
              needsReading
                ? (n) => {
                    clear();
                    read(n);
                  }
                : undefined
            }
          />
          {stage === "unlock" && !other && <ReadingPlan vault={vault} minute={minute} />}
          {!enrolled && source.field && !fieldExamples(vault.museProfile).includes(person) && (
            <p className="sub" role="status">
              Participant {person} did not pass both field checks in every run. Replacing the new
              vault requires a successful unlock.
            </p>
          )}
          <p className="sub">
            {other
              ? "This participant differs from the person who enrolled. The engine will check the recording against the same vault."
              : source.field
                ? enrolled
                  ? "UNIVERSE · Unlock with reading A and sign with reading B from the same visit."
                  : "UNIVERSE · Lab 1 · Two separate halves of a Muse S recording."
                : vault.muse
                  ? enrolled
                    ? "HEROIC · A and B use separate EEG intervals from the same visit. Save a different recording for signing."
                    : "HEROIC · Visit 2 · Two separate sets of Muse 2 EEG intervals."
                  : vault.local
                    ? "Local files · Paired eyes-open and eyes-closed recordings."
                    : enrolled
                      ? "OpenNeuro ds004148 · 60 s eyes open and 60 s eyes closed. First download ≈ 15 MB."
                      : "OpenNeuro ds004148 · Two sessions, each with 120 s eyes open and 120 s eyes closed. First download ≈ 60 MB."}
          </p>
          {!enrolled && (
            <p className="sub">
              Vault and backup ·{" "}
              {vault.persistent ? "Saved on this device" : "In memory until the engine stops"}
            </p>
          )}
        </fieldset>
      )}
      {enrolled && !manage && <ReplayWake disabled={busy} />}
      {busy && (
        <p role="status" className="day-progress flex-line">
          <Icon name="pulse" />
          {op.pending}
        </p>
      )}
      {!busy && (error || changed || replacementExpired) && (
        <Failure
          message={
            changed
              ? `${error || "The vault changed."} Cancel and review the vault again.`
              : replacementExpired
                ? "The unlock window closed. Cancel, unlock and review again."
                : error
          }
        />
      )}
      {open && warning && <Failure message={warning} />}
      {!busy && notice && !error && (
        <p className="day-notice flex-line" role="status">
          <Icon name="check-circle" />
          {notice}
          {lastProof?.kind === "reissue" && notice === operations.reissue.success && (
            <ProofLink proof={lastProof} />
          )}
        </p>
      )}
      {enrolled && !manage && (
        <details className="day-options" key={stage}>
          <summary>Manage vault</summary>
          {!open && vault.account && (
            <Signer key={vault.account.credentialId} commitment={vault.account.credentialId} />
          )}
          {open && (!vault.muse || vault.guarded) && (
            <button
              type="button"
              className="spread"
              disabled={busy}
              onClick={() => {
                close();
                go("security");
              }}
            >
              {vault.passkey ? "View passkey in Security" : "Add a passkey"}
              <Icon name="alt-arrow-right" size="sm" />
            </button>
          )}
          {(["restore", "reissue", "replace"] as const).map((item) => (
            <button
              type="button"
              className="spread"
              key={item}
              disabled={busy || (item === "replace" && !open)}
              onClick={() => select(item)}
            >
              {operations[item].cta}
              <Icon name="alt-arrow-right" size="sm" />
            </button>
          ))}
          {!open && <p className="sub">Unlock with EEG to replace this vault.</p>}
        </details>
      )}
      <footer>
        {open ? (
          <Button
            disabled={busy}
            icon="lock-keyhole-minimalistic"
            onClick={() =>
              run(
                () => vaultApi.lock(revision),
                () => setNotice(op.success),
              )
            }
          >
            Lock vault
          </Button>
        ) : (
          <Button disabled={busy} variant="ghost" onClick={manage ? () => select() : close}>
            Cancel
          </Button>
        )}
        {!busy && error && stage === "unlock" && (
          <ReadingRetry
            vault={vault}
            message={error}
            person={person}
            minute={minute}
            onSelect={(id, slot) => {
              choose(id);
              read(slot);
              clear();
            }}
          />
        )}
        <Button
          disabled={
            busy ||
            changed ||
            replacementExpired ||
            (needsReading && wake.paused) ||
            (needsReading && !unlockReadings(vault).includes(minute))
          }
          variant={stage === "replace" ? "danger" : "primary"}
          icon={open && returnToAgent ? "cpu" : op.icon}
          onClick={commit}
        >
          {open && returnToTestnet
            ? "Return to testnet"
            : open && returnToAgent
              ? "Return to request"
              : op.cta}
        </Button>
      </footer>
    </Dialog>
  );
}

export function CrossDayApproval({ payment, close }: Close & { payment: Payment }) {
  const { vault } = useApp();
  if (!vault) return <Loading close={close} />;
  return <PaymentReview vault={vault} payment={payment} close={close} />;
}

function PaymentReview({
  vault,
  payment,
  close,
}: Close & { vault: VaultSnapshot; payment: Payment }) {
  const { go, unlock } = useApp();
  const { busy, error, run } = useVaultAction();
  // Bind confirmation to the snapshot the user reviewed, even if another tab changes the vault.
  const [review] = useState(vault);
  const { revision, account, owner, unlockMinute } = review;
  const [person, choose] = useState(owner ?? review.defaultPerson);
  const readings = unusedReadings(review);
  const [minute, read] = useState(() => signingReading(review, readings));
  const [proof, verified] = useState<LocalProof>();
  const now = useClock();
  const remaining = Math.min(90, Math.ceil(((review.unlockedUntil ?? 0) - now) / 1000));
  const stale = remaining <= 0 || vault.revision !== revision || !account;
  const blocked = !proof && !busy && (stale || !!error || !readings.includes(minute));
  const { recipient, amount, agent } = payment;
  const dual = passkeyRequired(review, stroops(amount));
  const switchOrigin = dual && !passkeyOrigin();
  const approveLabel = dual ? "Approve with your mind and passkey" : "Approve with your mind";
  const contact = account?.contacts.find((c) => c.name === recipient);
  const name = shorten(recipient);
  const state = proof ? "Sent" : busy ? "Sign" : blocked ? "Refused" : "Intent";
  const title = {
    Intent: agent
      ? "Approve the agent request?"
      : `Sign ${decimal(stroops(amount)).replace(/\.00$/, "")} XLM to ${name}?`,
    Sign: dual ? "Authorizing with two factors" : "Signing with your mind key",
    Refused: "Approval paused",
    Sent: "Signature verified",
  }[state];
  const current = busy ? 1 : proof || blocked ? 2 : 0;

  function guidance() {
    if (proof && review.guarded)
      return "Guarded V2 verified the heartbeat and payment in a local contract. No XLM moved on Stellar.";
    if (proof)
      return proof.passkey
        ? "The engine verified both your passkey and EEG signature. This payment stays local."
        : "The local wallet recorded this payment. No XLM moved on Stellar.";
    if (busy)
      return dual
        ? "Confirm the browser prompt. Noha checks both factors against this local payment."
        : "Checking the return recording and verifying the signature locally…";
    if (blocked) return "Check the details and your local activity before trying again.";
    if (review.guarded)
      return dual
        ? "This payment takes today's total above 100 XLM. Confirm with EEG and your passkey in the local Stellar contract."
        : "Guarded V2 will check this payment and the heartbeat in a local Stellar contract. No network submission.";
    if (dual)
      return "Payments over 100 XLM require your passkey and a separate EEG reading. No network submission.";
    return "Sign a simulated XLM payment on this device. No network submission.";
  }

  function sign() {
    if (blocked || busy || proof || switchOrigin) return;
    run(
      () => vaultApi.sign(review, person, minute, payment),
      (next) => {
        const receipt = next.lastProof;
        const activity = next.account?.history[0];
        if (
          !receipt ||
          !activity ||
          receipt.passkey !== dual ||
          receipt.commitment !== account?.credentialId ||
          receipt.id !== activity.id ||
          receipt.id === review.lastProof?.id ||
          receipt.kind !== (agent ? "agent" : "transfer") ||
          receipt.minute !== minute ||
          activity.party !== recipient ||
          activity.asset !== "XLM" ||
          stroops(activity.amount) !== stroops(amount)
        )
          throw Error("Check the local activity for a verified receipt before trying again.");
        verified(receipt);
      },
    );
  }

  return (
    <Dialog
      label={approveLabel}
      className={dual ? "approval day-payment with-passkey" : "approval day-payment"}
      onClose={close}
      locked={busy}
    >
      <div className={`approval-layout step-${state}`}>
        <aside className="approval-stage">
          <div className="spread">
            {approveLabel}
            <span className="mono-note">{current + 1} / 3</span>
          </div>
          <Mindprint quiet={!busy}>
            {busy ? (
              <span className="sign-figure" aria-hidden />
            ) : (
              <Icon
                name={proof ? "check-circle" : blocked ? "lock-keyhole-minimalistic" : "soundwave"}
                size="lg"
              />
            )}
          </Mindprint>
          <div>
            <p>
              {review.local
                ? "Local EEG"
                : `${review.muse ? museSource(review.museProfile).label : "OpenNeuro"} · Participant ${person}`}
            </p>
            <p className="mono-note">Return recording · ML-DSA-44{dual && " + WebAuthn"}</p>
          </div>
        </aside>
        <section className="approval-body">
          <div className="day-steps spread">
            <ol>
              {["Review", "Sign", "Result"].map((item, i) => (
                <li key={item} aria-current={current === i ? "step" : undefined}>
                  <Icon
                    name={
                      i < current && !blocked
                        ? "check-circle"
                        : ["document-text", "soundwave", "shield-check"][i]
                    }
                    size="sm"
                  />
                  {item}
                </li>
              ))}
            </ol>
            <button
              type="button"
              className="day-close"
              aria-label="Close approval"
              disabled={busy}
              onClick={close}
            >
              <Icon name="close" />
            </button>
          </div>
          <header aria-live="polite">
            <h1>{title}</h1>
            <p>{guidance()}</p>
          </header>
          {proof ? (
            <div className="decision-details">
              <strong className="ticket-amount">
                {formatAmount(amount)} <span>XLM</span>
              </strong>
              <DetailRow label="Recipient">{name}</DetailRow>
              <DetailRow label="Return recording">{readingName(review, proof.minute)}</DetailRow>
              <Signer commitment={proof.commitment} />
              <DetailRow label="Intent digest">{shorten(proof.digest)}</DetailRow>
              <DetailRow label="Signature hash">{shorten(proof.signatureHash)}</DetailRow>
              {proof.passkey && (
                <DetailRow label="Passkey">
                  <Chip icon="check-circle" tone="present">
                    Verified
                  </Chip>
                </DetailRow>
              )}
              <DetailRow label="ML-DSA-44">
                <ProofLink proof={proof} />
              </DetailRow>
              {!vault.unlockedUntil && (
                <p className="sub">Vault locked. Unlock it again before signing another payment.</p>
              )}
              {person !== owner && (
                <Failure message={`Participant ${person} signed for another person’s vault.`} />
              )}
            </div>
          ) : (
            <>
              <div className="ticket">
                <strong className="ticket-amount">
                  {formatAmount(amount)} <span>XLM</span>
                </strong>
                <div className="ticket-route">
                  <span className="orb">
                    <Icon name="wallet" size="sm" />
                  </span>
                  <span>
                    Your vault<small>Local</small>
                  </span>
                  <div>
                    <Icon name="arrow-right" size="sm" />
                  </div>
                  <span>
                    {name}
                    <small>{agent ? "Agent request" : "Recipient"}</small>
                  </span>
                  <span className="orb">{recipient[0]}</span>
                </div>
                {agent ? (
                  <DetailRow label="Reason">{agent.reason}</DetailRow>
                ) : (
                  <DetailRow label="Address">
                    <span className="day-address">{contact?.address ?? recipient}</span>
                  </DetailRow>
                )}
                {account && !blocked && (
                  <DetailRow label="Balance after">
                    {formatAmount(decimal(stroops(account.balances.XLM ?? "0") - stroops(amount)))}{" "}
                    XLM
                  </DetailRow>
                )}
              </div>
              {blocked ? (
                <Failure
                  message={
                    error ||
                    (stale
                      ? "The vault changed or the signing window expired. Unlock and review again."
                      : "All readings for this unlock have been used. Unlock the vault again.")
                  }
                />
              ) : switchOrigin ? (
                <p className="day-progress flex-line">
                  <Icon name="key-minimalistic" />
                  Switch to localhost to use your registered passkey. Review the draft again there.
                </p>
              ) : (
                <fieldset className="day-form" disabled={busy}>
                  <RecordingFields
                    vault={review}
                    label="Signing recording"
                    person={person}
                    choose={choose}
                    minute={minute}
                    read={read}
                    minutes={readings}
                  />
                  <p className="sub">
                    {person !== owner
                      ? "Different participant selected"
                      : `${readingName(review, unlockMinute)} used for unlock`}
                    {!busy && ` · ${remaining} s left`}
                    {!review.local && !review.muse && " · First use ≈ 15 MB"}
                  </p>
                </fieldset>
              )}
            </>
          )}
          <footer>
            <Chip icon="repeat" tone={proof ? "present" : "neutral"}>
              REPLAYED · Local
            </Chip>
            {proof ? (
              <Button
                variant="primary"
                onClick={() => {
                  close();
                  go(agent ? "agents" : "wallet");
                }}
              >
                Done
              </Button>
            ) : blocked ? (
              <>
                <Button
                  variant="ghost"
                  onClick={() => {
                    close();
                    go("history");
                  }}
                >
                  Activity
                </Button>
                <Button
                  variant="primary"
                  onClick={() => {
                    close();
                    unlock();
                  }}
                >
                  Open vault
                </Button>
              </>
            ) : (
              <>
                <Button variant="ghost" disabled={busy} onClick={close}>
                  Cancel
                </Button>
                {switchOrigin ? (
                  <a className="ui-button primary" href={localhostSend(payment)}>
                    <Icon name="arrow-right" />
                    Switch to localhost
                  </a>
                ) : (
                  <Button
                    variant="primary"
                    icon={dual ? "key-minimalistic" : "soundwave"}
                    disabled={busy}
                    onClick={sign}
                  >
                    {busy ? "Signing…" : approveLabel}
                  </Button>
                )}
              </>
            )}
          </footer>
        </section>
      </div>
    </Dialog>
  );
}

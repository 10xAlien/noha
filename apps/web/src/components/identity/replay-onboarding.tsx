import type { Account, EnrollmentQuality, VaultSnapshot } from "@noha/protocol";
import { useState } from "react";
import {
  CrossDayPanel,
  firstReading,
  ReadingPlan,
  ReadingRetry,
  RecordingFields,
  readingName,
  Signer,
  signingReading,
  unlockReadings,
  unusedReadings,
} from "@/components/CrossDay";
import { AddPasskey } from "@/components/LocalPasskey";
import { ReplayWake, useReplayWake } from "@/components/Presence";
import { Button, Chip, HeartbeatPulse, Icon } from "@/components/ui";
import { formatAmount } from "@/lib/amount";
import { shorten, useApp } from "@/lib/app";
import { fieldExamples, fieldRuns, museSource } from "@/lib/muse";
import { downloadReceipt, receiptUrl, vaultApi } from "@/lib/vault";
import v5 from "../../../../../ml/metrics/muse-v5.json";
import repeat from "../../../../../ml/metrics/muse-v7-repeat.json";
import { useAction } from "./hooks";
import { date } from "./kit";
import { Detail, Flow, Notice, Point, ProgressLine, Visual } from "./layout";
import { Portable } from "./Portable";
import { HeadMap, RecordingSensors, RecordingSummary } from "./sensors";
import "./replay-onboarding.css";

const steps = ["Source", "Signal", "Enroll", "Backup", "Unlock", "Account"];

function verifiedVisits(person: number) {
  return v5.verified_pairs_every_run
    .filter(([, wearer]) => wearer === person)
    .map(([visit]) => visit);
}

function v5ReturnTip(person: number) {
  const visits = verifiedVisits(person).map((visit) => `Visit ${visit}`);
  return visits.length
    ? `Participant ${person} passed both checks on ${new Intl.ListFormat("en").format(visits)} in all ${v5.protocol.runs} runs.`
    : `No return visit for Participant ${person} passed both checks in every run.`;
}

const bothVisits = [...new Set(v5.verified_pairs_every_run.map(([, person]) => person))].filter(
  (person) => v5.protocol.evaluate.every((visit) => verifiedVisits(person).includes(visit)),
);

function fieldTip(person: number, profile?: string | null) {
  if (profile === "v7" && repeat.verified_every_run.includes(person)) {
    const offsets: Record<string, number[]> = repeat.return_day_offsets;
    const [first, second] = offsets[person];
    return `Participant ${person} unlocked and signed on both return dates, ${first} and ${second} days after enrollment, in all ${fieldRuns(profile)} runs.`;
  }
  return fieldExamples(profile).includes(person)
    ? `Participant ${person} unlocked with Field A and signed with Field B in all ${fieldRuns(profile)} runs.`
    : `Participant ${person} did not complete both field checks in every run. You can still check the Lab 1 signal.`;
}

function MuseExamples({
  vault,
  person,
  select,
}: {
  vault: VaultSnapshot;
  person: number;
  select: (id: number) => void;
}) {
  const field = museSource(vault.museProfile).field;
  const verified = field ? fieldExamples(vault.museProfile) : bothVisits;
  const roster = vault.people?.length ? vault.people : [vault.defaultPerson];
  const examples = roster.filter((id) => verified.includes(id));
  return (
    <div className="id-examples">
      {examples.length > 0 && (
        <>
          <strong>
            {field
              ? "Unlocked and signed with field EEG"
              : "Unlocked and signed on both return dates"}
          </strong>
          <div className="id-example-options">
            {examples.map((id) => (
              <button
                type="button"
                key={id}
                aria-pressed={person === id}
                onClick={() => select(id)}
              >
                Participant {id}
              </button>
            ))}
          </div>
        </>
      )}
      <p role="status">{field ? fieldTip(person, vault.museProfile) : v5ReturnTip(person)}</p>
    </div>
  );
}

export function ReplayOnboarding() {
  const { vault, go } = useApp();
  return vault ? (
    <main className="id-replay" aria-label="Authentication">
      <Setup vault={vault} />
    </main>
  ) : (
    <CrossDayPanel close={() => go("console")} />
  );
}

function AccountCard({ account }: { account: Account }) {
  return (
    <div className="id-wallet">
      <div>
        <span className="id-mark" />
        <Chip icon="atom">ML-DSA-44</Chip>
      </div>
      <p>
        Local signer<strong>{shorten(account.credentialId)}</strong>
      </p>
      <div>
        <p>
          Simulated balance<small>{formatAmount(account.balances.XLM)} XLM</small>
        </p>
        <Chip icon="soundwave">EEG required</Chip>
      </div>
    </div>
  );
}

function Setup({ vault }: { vault: VaultSnapshot }) {
  const { go, startTour, setVault, refresh, present } = useApp();
  const wake = useReplayWake();
  const { local, muse, defaultPerson, account, revision, persistent, lastProof, passkey } = vault;
  const { run, busy, error, setError } = useAction();
  // Resume from the engine's active credential. A refresh cannot reopen an expired window.
  const [returning, setReturning] = useState(!!account);
  const [step, setStep] = useState(account ? (present ? 7 : 5) : 0);
  const [person, choose] = useState(vault.owner ?? defaultPerson);
  const [minute, read] = useState(() => firstReading(vault));
  const [probe, selectProbe] = useState(vault.owner ?? defaultPerson);
  const [check, report] = useState<EnrollmentQuality>();
  const [signer, pin] = useState(account?.credentialId);
  const [adding, showPasskey] = useState(false);
  const source = local ? "Local EEG" : `Participant ${person}`;
  const study = museSource(vault.museProfile);
  const personal = vault.museProfile === "v7";
  const fieldTrial = study.field && !fieldExamples(vault.museProfile).includes(person);
  const first = muse ? study.first : "Day one";
  const other = muse && probe !== person;
  const warning = other && (
    <Notice error>
      Participant {probe} unlocked Participant {person}’s vault.
    </Notice>
  );
  const duration = persistent ? "On this Mac" : "This session";
  const close = () => go("console");
  const shared = { step, steps, busy, error };

  function move(next: number) {
    setError("");
    setStep(next);
  }

  function selectEnrollment(id: number) {
    choose(id);
    report(undefined);
    setError("");
  }

  function resume(next: VaultSnapshot) {
    if (!next.account || next.owner === null) return;
    pin(next.account.credentialId);
    choose(next.owner);
    selectProbe(next.owner);
    read(firstReading(next));
    setReturning(true);
    move(5);
  }

  function lock() {
    run(async () => {
      const next = await request(vaultApi.lock(revision));
      setVault(next);
      resume(next);
    });
  }

  async function request<T>(operation: Promise<T>) {
    try {
      return await operation;
    } catch (err) {
      refresh();
      throw err;
    }
  }

  function preview() {
    run(async () => {
      const next = await request(vaultApi.preview(revision, person));
      report(next);
      move(2);
    });
  }

  function enroll() {
    if (account || !check || Math.min(check.first, check.second) < check.required) return;
    run(async () => {
      const next = await request(vaultApi.enroll(revision, person));
      if (!next.account || next.owner !== person) {
        refresh();
        throw Error("Check the current enrollment in the console.");
      }
      pin(next.account.credentialId);
      read(firstReading(next));
      selectProbe(person);
      setVault(next);
      move(4);
    });
  }

  function open(action: "restore" | "unlock") {
    if (!signer || account?.credentialId !== signer) return;
    run(async () => {
      const next = await request(
        action === "restore"
          ? vaultApi.restore(revision)
          : vaultApi.unlock(revision, muse ? probe : person, minute),
      );
      if (
        next.account?.credentialId !== signer ||
        next.owner !== person ||
        (action === "unlock" &&
          (next.lastProof?.kind !== "unlock" ||
            next.lastProof.commitment !== signer ||
            next.unlockMinute !== minute ||
            !next.unlockedUntil))
      ) {
        refresh();
        throw Error("The vault changed. Review the signer in the console.");
      }
      setVault(next);
      move(action === "restore" ? 4 : returning ? 7 : 6);
    });
  }

  const back = (
    <Button variant="ghost" disabled={busy} onClick={() => move(step - 1)}>
      Back
    </Button>
  );
  const tour = (
    <Button variant="ghost" icon="play" onClick={startTour}>
      Watch the judge tour
    </Button>
  );
  const consoleButton = (
    <Button variant="primary" disabled={busy} onClick={close}>
      Open the console
    </Button>
  );

  // Never let an in-progress review overwrite a signer changed in another tab.
  if ((account && signer !== account.credentialId && !busy) || (step >= 4 && !account))
    return <CrossDayPanel close={close} />;

  if (step === 0)
    return (
      <Flow
        {...shared}
        display
        eyebrow="Authentication"
        title="Your mind is the key."
        body={
          personal
            ? "Replay public Muse S recordings from UNIVERSE. Enroll on one day and use the same signer on later dates, all on this device."
            : study.field
              ? "Replay public Muse S EEG from UNIVERSE. Enroll with Lab 1 and use two readings from a later field recording to unlock and sign locally."
              : muse
                ? "Replay public Muse 2 EEG from the HEROIC study. Enroll, unlock and sign on this device without a headset."
                : local
                  ? "Use your two recorded visits to set up a vault and sign with EEG on this device."
                  : "Try Noha with real EEG recordings from two visits a month apart. You can start without a headset."
        }
        stage={{
          label: "Noha",
          meta: "Local vault",
          visual: <Visual />,
          caption: (
            <span className="id-word" lang="ar" dir="rtl">
              نُهى
            </span>
          ),
          note: "Noha · Arabic for mind, intellect",
        }}
        footer={
          <>
            <Button variant="ghost" onClick={close}>
              Go to console
            </Button>
            <Portable onImport={resume} />
            <Button variant="primary" icon="alt-arrow-right" onClick={() => move(1)}>
              Get started
            </Button>
          </>
        }
      >
        <div className="id-features">
          <Point
            icon="soundwave"
            title={
              study.field ? "Enroll with Lab 1" : muse ? "Enroll on Visit 2" : "Enroll on day one"
            }
            detail={
              study.field
                ? "Two non-overlapping halves of one lab recording seal the signing key."
                : muse
                  ? "Two recordings from the first home visit seal a signing key."
                  : "Two recordings seal a signing key on this device."
            }
          />
          <Point
            icon="lock-keyhole-minimalistic-unlocked"
            title="Unlock on a later visit"
            detail={
              personal
                ? "Choose Field or Lab 2. Reading A recovers the Lab 1 signing key."
                : study.field
                  ? "Field A must recover the Lab 1 signing key."
                  : muse
                    ? "Use recording A from a later visit to recover the key."
                    : "A return reading must recover the same key."
            }
          />
          <Point
            icon="shield-keyhole"
            title={vault.guarded ? "Approve with Guarded V2" : "Approve with your mind"}
            detail={
              study.field
                ? vault.guarded
                  ? "Reading B from the same visit signs the payment. A local Stellar contract checks the signature, heartbeat and daily limit."
                  : "Reading B from the same visit signs the reviewed instruction on this device."
                : muse
                  ? "Sign a local payment with recording B and ML-DSA."
                  : "Another reading signs the exact payment with ML-DSA."
            }
          />
        </div>
      </Flow>
    );

  if (step === 1)
    return (
      <Flow
        {...shared}
        title="Choose a signal source"
        body={
          study.field
            ? vault.museProfile === "v7"
              ? "Muse S v7 enrolls one wearer with Lab 1. Choose a public recording to check the signal in both halves."
              : "Muse S v6 uses Lab 1 for enrollment. Choose a UNIVERSE participant to check both halves of their first recording."
            : vault.museProfile === "v5"
              ? "Muse 2 v5 uses only Visit 2 for calibration and enrollment. Choose any participant or try a measured example."
              : vault.museProfile === "v4.2"
                ? "Muse 2 v4.2 uses Visit 2 for calibration and enrollment. Try participant 2, 5 or 11 to unlock and sign on both later dates."
                : vault.museProfile === "v4.1"
                  ? "Try participant 2, 5 or 11 to unlock and sign on two later visits. Muse 2 v4.1 uses only Visit 2 for calibration and enrollment."
                  : muse
                    ? "Choose a HEROIC participant. Noha checks the Muse 2 recordings from Visit 2 before creating a vault."
                    : local
                      ? "Noha reads the two visits configured on this computer. Only the first visit is used for enrollment."
                      : "Choose a public recording for day one. Try the selected example first, then explore another participant with a new vault."
        }
        stage={{
          label: "Recording layout",
          meta: "4 channels",
          visual: <HeadMap />,
          caption: source,
          note: muse ? study.label : local ? "Configured local files" : "OpenNeuro · ds004148",
        }}
        footer={
          <>
            {back}
            <Button variant="primary" disabled={busy} onClick={preview}>
              {busy ? "Checking signal…" : "Check signal"}
            </Button>
          </>
        }
      >
        <fieldset className="day-form" disabled={busy}>
          <RecordingFields
            vault={vault}
            label="Enrollment recording"
            person={person}
            minute={minute}
            choose={selectEnrollment}
          />
          {(vault.museProfile === "v5" || study.field) && (
            <MuseExamples vault={vault} person={person} select={selectEnrollment} />
          )}
        </fieldset>
        <div className="id-features">
          <Point
            icon={muse ? "soundwave" : "eye"}
            title={muse ? `${first} · Recordings A and B` : "Two first-day readings"}
            detail={
              study.field
                ? "A uses the earlier half of the clean intervals. B uses the later half. They share no samples."
                : muse
                  ? "A and B use separate sets of four-second EEG intervals."
                  : local
                    ? "Each pairs open and closed rest from your FCz-referenced cap. Noha checks both recordings."
                    : "Each pairs 120 s eyes open with 120 s eyes closed. Eight minutes total."
            }
          />
          {vault.museProfile !== "v5" && !study.field && (
            <Point
              icon="database"
              title={
                muse
                  ? "Public home recordings"
                  : local
                    ? "Local recordings"
                    : "Public lab recordings"
              }
              detail={
                muse
                  ? "The engine checks all four channels locally. Raw EEG stays on this device."
                  : local
                    ? "No raw samples enter the browser."
                    : "First download ≈ 60 MB. Noha verifies the files before use."
              }
            />
          )}
        </div>
        {busy && (
          <p className="day-progress" role="status">
            {muse
              ? `Checking both ${first} readings…`
              : "Reading day one and checking all four channels…"}
          </p>
        )}
      </Flow>
    );

  if (step === 2 && check) {
    const good = Math.min(check.first, check.second) >= check.required;
    return (
      <Flow
        {...shared}
        title="Check the signal"
        body={
          muse
            ? `Each recording needs ${check.required} clean intervals across all four channels. Each row shows the lower count for A and B.`
            : `Both readings need ${check.required} of ${check.total} clean intervals across all channels with eyes open and closed. Each row shows the lower count.`
        }
        stage={{
          label: "Signal check",
          meta: source,
          visual: <HeadMap check={check} />,
          caption: good ? "Both readings passed" : "Too few clean intervals",
          note: `${first} · usable intervals`,
        }}
        footer={
          <>
            {back}
            <Button variant="primary" onClick={() => move(good ? 3 : 1)}>
              {good ? "Continue" : "Review source"}
            </Button>
          </>
        }
      >
        <RecordingSensors check={check} />
        <RecordingSummary check={check} muse={muse} local={local} />
      </Flow>
    );
  }

  if (step === 3 && check)
    return (
      <Flow
        {...shared}
        title="Enroll your vault"
        body={
          muse
            ? `Noha uses ${first} readings A and B and a device key to seal the signer. EEG from later visits stays separate.`
            : "Noha learns from both first-day readings and seals a new key with your EEG and a device key. The return visit stays separate."
        }
        stage={{
          label: "Enrollment",
          meta: source,
          visual: <Visual paused={!!error} />,
          caption: busy ? "Learning your signal" : error ? "Enrollment stopped" : "Ready to enroll",
          note: `${first} · ML-DSA-44`,
        }}
        footer={
          <>
            {back}
            {fieldTrial && (
              <Button disabled={busy} onClick={() => move(1)}>
                Change participant
              </Button>
            )}
            <Button variant="primary" disabled={busy} onClick={enroll}>
              {busy ? "Enrolling…" : "Enroll vault"}
            </Button>
          </>
        }
      >
        {fieldTrial && (
          <Notice>
            Lab 1 passed the signal check. Participant {person} did not complete both field checks
            in every run. Replacing this vault requires a successful unlock.
          </Notice>
        )}
        <div className="id-lines">
          <ProgressLine
            done
            title={muse ? "Recording A" : "First reading"}
            detail={
              study.field
                ? "Lab 1 · Earlier half"
                : muse
                  ? "Visit 2 · First set"
                  : "Eyes open and closed"
            }
            value={`${check.first}/${check.total} clean`}
          />
          <ProgressLine
            done
            title={muse ? "Recording B" : "Second reading"}
            detail={
              study.field
                ? "Lab 1 · Later half"
                : muse
                  ? "Visit 2 · Separate intervals"
                  : "Separate first-day recording"
            }
            value={`${check.second}/${check.total} clean`}
          />
          <ProgressLine title="Seal the signer" detail="Keep the raw recording on this device" />
          <ProgressLine
            title="Create the local backup"
            detail={
              persistent
                ? "Encrypted snapshot with macOS Keychain"
                : "Held in memory until the engine stops"
            }
          />
        </div>
        {busy && (
          <p role="status">Encoding {muse ? first : "day one"} and creating an encrypted backup…</p>
        )}
      </Flow>
    );

  if (!account || !signer) return <CrossDayPanel close={close} />;

  if (step === 4)
    return (
      <Flow
        {...shared}
        title="Your backup is ready"
        body="The vault sealed a local backup with ML-KEM. You can test recovery now. A restore changes the device key and keeps the same signer."
        stage={{
          label: "Recovery",
          meta: "Encrypted",
          visual: (
            <div className="id-kit">
              <Point icon="shield-keyhole" title="ML-KEM-768" detail="Encrypted backup" />
              <pre>{signer}</pre>
              <Detail label="Signer">{shorten(signer)}</Detail>
              <Detail label="Storage">{duration}</Detail>
              <Detail label="Enrolled">{date(account.issuedAt)}</Detail>
            </div>
          ),
          caption: "Local backup",
          note: "Signer commitment · SHA-256",
        }}
        footer={
          <>
            <Button variant="ghost" disabled={busy} onClick={close}>
              Exit setup
            </Button>
            <Button variant="primary" disabled={busy} onClick={() => move(5)}>
              Continue
            </Button>
          </>
        }
      >
        <Signer commitment={signer} />
        <Notice>
          {persistent
            ? "This backup uses the vault directory and this Mac’s Keychain. Keep both to reopen the vault."
            : "The vault and its backup last until the local engine stops. Reloading this page keeps both."}
        </Notice>
        {vault.restoredAt ? (
          <p className="flex-line" role="status">
            <Icon name="shield-check" /> Backup restored · Same signer verified
          </p>
        ) : (
          <div>
            <Button disabled={busy} icon="restart" onClick={() => open("restore")}>
              {busy ? "Restoring…" : "Test restore"}
            </Button>
          </div>
        )}
      </Flow>
    );

  if (step === 5 || !present) {
    const expired = step > 5;
    return (
      <Flow
        {...shared}
        step={5}
        eyebrow={returning ? "Authentication · Welcome back" : undefined}
        title={expired ? "Unlock the vault again" : "Unlock with a later recording"}
        body={
          expired
            ? "The signing window closed. Verify a return reading to continue."
            : study.field
              ? personal && vault.minutes.includes(3)
                ? "Choose the field visit or Lab 2. Reading A unlocks the same signer for 90 seconds. Reading B from that visit signs the payment."
                : "Field A comes from a later date. A successful check against the Lab 1 signer opens a 90-second window to sign with Field B."
              : muse
                ? "Choose recording A from a later visit. The engine checks it against the Visit 2 signer and opens a 90-second signing window on success."
                : "The engine checks a fresh challenge against the day-one signer. A successful check opens a 90-second signing window."
        }
        stage={{
          label: study.field
            ? minute > 2
              ? "Lab 2 recording"
              : "Field recording"
            : local || muse
              ? "Return visit"
              : "A month later",
          meta: source,
          visual: <AccountCard account={account} />,
          caption: busy ? "Verifying the return reading" : "Vault locked",
          note: "Use a separate reading to sign a payment",
        }}
        footer={
          <>
            <Button variant="ghost" disabled={busy} onClick={returning ? close : () => move(4)}>
              {returning ? "Go to console" : "Back"}
            </Button>
            {!busy && error && (
              <ReadingRetry
                vault={vault}
                message={error}
                person={muse ? probe : person}
                minute={minute}
                onSelect={(id, slot) => {
                  selectProbe(id);
                  read(slot);
                  setError("");
                }}
              />
            )}
            <Button
              variant="primary"
              icon="lock-keyhole-minimalistic-unlocked"
              disabled={busy || wake.paused || !unlockReadings(vault).includes(minute)}
              onClick={() => open("unlock")}
            >
              {busy ? "Checking…" : "Unlock vault"}
            </Button>
          </>
        }
      >
        <fieldset className="day-form" disabled={busy}>
          <RecordingFields
            vault={vault}
            label="Return recording"
            person={muse ? probe : person}
            choose={
              muse
                ? (id) => {
                    selectProbe(id);
                    setError("");
                  }
                : undefined
            }
            minute={minute}
            read={(n) => {
              read(n);
              setError("");
            }}
          />
          {!other && <ReadingPlan vault={vault} minute={minute} />}
        </fieldset>
        <ReplayWake disabled={busy} />
        <Notice>
          {other
            ? `This recording belongs to a different person. Noha will check it against Participant ${person}’s vault.`
            : study.field
              ? error.includes("did not unlock")
                ? "Reading A did not recover this signer. Reading B is reserved for signing. Review the enrolled participant in Security."
                : "The return recording is split in time. Its two readings share no EEG samples."
              : muse
                ? vault.museProfile === "v5"
                  ? v5ReturnTip(person)
                  : vault.museProfile === "v4.2"
                    ? "Use A to unlock and B to sign. In testing, participants 2, 5 and 11 passed both visits, 3, 6 and 7 passed Visit 4, and 4 and 12 passed Visit 5."
                    : "Recordings A and B use separate intervals. Keep the other recording for approval."
                : local
                  ? "Each return reading pairs distinct eyes-open and eyes-closed recordings."
                  : "Each reading pairs 60 s eyes open with 60 s eyes closed. First download ≈ 15 MB. If a reading fails, try another minute."}
        </Notice>
        {!returning && (
          <div>
            <Button variant="ghost" disabled={busy} onClick={close}>
              Finish later
            </Button>
          </div>
        )}
      </Flow>
    );
  }

  if (step === 6)
    return (
      <>
        <Flow
          {...shared}
          title="Your vault is unlocked"
          body={
            muse
              ? "Review the signer and your local wallet. Noha will ask for a separate recording when you approve a payment."
              : "Review your local wallet. You can add a passkey now or later in Security. The passkey applies to local payments over 100 XLM."
          }
          stage={{
            label: "Your account",
            meta: "Local wallet",
            visual: <AccountCard account={account} />,
            caption: "Signer verified",
            note: `${source} · ${readingName(vault, vault.unlockMinute)}`,
          }}
          footer={
            <>
              {!muse && !passkey && (
                <Button icon="key-minimalistic" onClick={() => showPasskey(true)}>
                  Add passkey
                </Button>
              )}
              <Button variant="primary" onClick={() => move(7)}>
                Continue
              </Button>
            </>
          }
        >
          <div className="id-lines">
            <ProgressLine
              done
              title={muse ? `${first} signer` : "Day-one signer"}
              detail={shorten(signer)}
            />
            <ProgressLine
              done
              title="Return visit verified"
              detail="ML-DSA-44 challenge signature"
            />
            <ProgressLine
              done
              title="Daily spending limit"
              detail={`${formatAmount(account.dailyCap)} XLM · local wallet`}
            />
            {passkey && <ProgressLine done title="Passkey added" detail="Required above 100 XLM" />}
          </div>
          {warning}
          <HeartbeatPulse />
        </Flow>
        {adding && <AddPasskey close={() => showPasskey(false)} />}
      </>
    );

  return (
    <Flow
      {...shared}
      display
      eyebrow="Authentication · Vault unlocked"
      title="You’re in."
      body={
        muse
          ? `${readingName(vault, vault.unlockMinute)} unlocked your vault. Sign with ${readingName(vault, signingReading(vault, unusedReadings(vault)))}.`
          : "Your return recording unlocked the signer you enrolled on day one. Sign a local payment with a different reading."
      }
      stage={{
        label: "Verified",
        meta: "Local vault",
        visual: <Visual complete />,
        caption: "Same signer · Different day",
        note: shorten(signer),
      }}
      footer={
        <>
          {returning ? (
            <Button variant="ghost" icon="lock-keyhole-minimalistic" disabled={busy} onClick={lock}>
              Lock vault
            </Button>
          ) : (
            tour
          )}
          {consoleButton}
        </>
      }
    >
      {warning}
      <div className="id-options">
        <button type="button" disabled={busy} onClick={() => go("send")}>
          <Point
            icon="plain-3"
            title="Sign a local payment"
            detail="Review an instruction in simulated XLM"
          />
          <Icon name="alt-arrow-right" />
        </button>
        {vault.testnet && (
          <button type="button" disabled={busy} onClick={() => go("testnet")}>
            <Point
              icon="global"
              title="Open Stellar testnet"
              detail="Review a smart account and a payment of up to 1 test XLM"
            />
            <Icon name="alt-arrow-right" />
          </button>
        )}
        {lastProof?.kind === "unlock" && lastProof.commitment === signer && (
          <a
            className="id-receipt"
            onClick={downloadReceipt}
            href={receiptUrl(lastProof.id)}
            download
          >
            <Point
              icon="document-text"
              title="Download the unlock receipt"
              detail="Check the signature against your signer"
            />
            <Icon name="download-minimalistic" />
          </a>
        )}
      </div>
      <HeartbeatPulse />
    </Flow>
  );
}

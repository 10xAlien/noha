import type { Account, EnrollmentQuality, VaultSnapshot } from "@noha/protocol";
import { useState } from "react";
import { CrossDayPanel, RecordingFields, readingName, Signer } from "@/components/CrossDay";
import { AddPasskey } from "@/components/LocalPasskey";
import { Button, Chip, HeartbeatPulse, Icon } from "@/components/ui";
import { formatAmount } from "@/lib/amount";
import { shorten, useApp } from "@/lib/app";
import { receiptUrl, vaultApi } from "@/lib/vault";
import { useAction } from "./hooks";
import { date } from "./kit";
import { Detail, Flow, Notice, Point, ProgressLine, Visual } from "./layout";
import { HeadMap, RecordingSensors } from "./sensors";
import "./replay-onboarding.css";

const steps = ["Source", "Signal", "Enroll", "Backup", "Unlock", "Account"];

export function ReplayOnboarding() {
  const { vault, go } = useApp();
  return vault ? (
    <div className="id-replay">
      <Setup vault={vault} />
    </div>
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
  const { local, defaultPerson, account, revision, persistent, lastProof, passkey } = vault;
  const { run, busy, error, setError } = useAction();
  const [step, setStep] = useState(0);
  const [person, choose] = useState(defaultPerson);
  const [minute, read] = useState(vault.minutes.includes(4) ? 4 : vault.minutes[0]);
  const [check, report] = useState<EnrollmentQuality>();
  const [signer, pin] = useState<string>();
  const [adding, showPasskey] = useState(false);
  const source = local ? "Local EEG" : `Participant ${person}`;
  const duration = persistent ? "On this Mac" : "This session";
  const close = () => go("console");
  const shared = { step, steps, busy, error };

  function move(next: number) {
    setError("");
    setStep(next);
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
          : vaultApi.unlock(revision, person, minute),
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
      move(action === "unlock" ? 6 : 4);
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
    <Button variant="primary" onClick={close}>
      Open the console
    </Button>
  );

  // A direct visit with a previous enrollment always opens the existing vault.
  // Never let setup replace a signer created in another tab.
  if ((account && signer !== account.credentialId && !busy) || (step >= 4 && !account))
    return <CrossDayPanel close={close} />;

  if (step === 0)
    return (
      <Flow
        {...shared}
        display
        eyebrow="Welcome"
        title="Your mind is the key."
        body={
          local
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
            {tour}
            <Button variant="ghost" onClick={close}>
              Go to console
            </Button>
            <Button variant="primary" icon="alt-arrow-right" onClick={() => move(1)}>
              Get started
            </Button>
          </>
        }
      >
        <div className="id-features">
          <Point
            icon="soundwave"
            title="Enroll on day one"
            detail="Two recordings seal a signing key on this device."
          />
          <Point
            icon="lock-keyhole-minimalistic-unlocked"
            title="Unlock on a later visit"
            detail="A return reading must recover the same key."
          />
          <Point
            icon="shield-keyhole"
            title="Approve with your mind"
            detail="Another reading signs the exact payment with ML-DSA."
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
          local
            ? "Noha reads the two visits configured on this computer. Only the first visit is used for enrollment."
            : "Choose a public recording for day one. Try the selected example first, then explore another participant with a new vault."
        }
        stage={{
          label: "Recording layout",
          meta: "4 channels",
          visual: <HeadMap />,
          caption: source,
          note: local ? "Configured local files" : "OpenNeuro · ds004148",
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
            choose={(id) => {
              choose(id);
              setError("");
            }}
          />
        </fieldset>
        <div className="id-features">
          <Point
            icon="eye"
            title="Two first-day readings"
            detail={
              local
                ? "Each pairs open and closed rest from your FCz-referenced cap. Noha checks both recordings."
                : "Each pairs 120 s eyes open with 120 s eyes closed. Eight minutes total."
            }
          />
          <Point
            icon="database"
            title={local ? "Local recordings" : "Public lab recordings"}
            detail={
              local
                ? "No raw samples enter the browser."
                : "First download ≈ 60 MB. Noha verifies the files before use."
            }
          />
        </div>
        {busy && (
          <p className="day-progress" role="status">
            Reading day one and checking all four channels…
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
        body={`Both readings need ${check.required} of ${check.total} clean intervals across all channels with eyes open and closed. Each row shows the lower count.`}
        stage={{
          label: "Signal check",
          meta: source,
          visual: <HeadMap check={check} />,
          caption: good ? "Both readings passed" : "Too few clean intervals",
          note: "Day one · usable intervals",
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
        <Notice error={!good}>
          Reading 1 · {check.first}/{check.total} clean. Reading 2 · {check.second}/{check.total}{" "}
          clean.
          {!good &&
            (local
              ? " Restart the engine with a new pair of visits."
              : " Choose another participant.")}
        </Notice>
      </Flow>
    );
  }

  if (step === 3 && check)
    return (
      <Flow
        {...shared}
        title="Enroll your vault"
        body="Noha learns from both first-day readings and seals a new key with your EEG and a device key. The return visit stays separate."
        stage={{
          label: "Enrollment",
          meta: source,
          visual: <Visual paused={!!error} />,
          caption: busy ? "Learning your signal" : error ? "Enrollment stopped" : "Ready to enroll",
          note: "Day one · ML-DSA-44",
        }}
        footer={
          <>
            {back}
            <Button variant="primary" disabled={busy} onClick={enroll}>
              {busy ? "Enrolling…" : "Enroll vault"}
            </Button>
          </>
        }
      >
        <div className="id-lines">
          <ProgressLine
            done
            title="First reading"
            detail="Eyes open and closed"
            value={`${check.first}/${check.total} clean`}
          />
          <ProgressLine
            done
            title="Second reading"
            detail="Separate first-day recording"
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
        {busy && <p role="status">Encoding day one and creating an encrypted backup…</p>}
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
        title={expired ? "Unlock the vault again" : "Unlock with a later recording"}
        body={
          expired
            ? "The signing window closed. Verify a return reading to continue."
            : "The engine checks a fresh challenge against the day-one signer. A successful check opens a 90-second signing window."
        }
        stage={{
          label: local ? "Return visit" : "A month later",
          meta: source,
          visual: <AccountCard account={account} />,
          caption: busy ? "Verifying the return reading" : "Vault locked",
          note: "Use a separate reading to sign a payment",
        }}
        footer={
          <>
            <Button variant="ghost" disabled={busy} onClick={() => move(4)}>
              Back
            </Button>
            <Button
              variant="primary"
              icon="lock-keyhole-minimalistic-unlocked"
              disabled={busy}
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
            person={person}
            minute={minute}
            read={(n) => {
              read(n);
              setError("");
            }}
          />
        </fieldset>
        <Notice>
          {local
            ? "Each return reading pairs distinct eyes-open and eyes-closed recordings."
            : "Each reading pairs 60 s eyes open with 60 s eyes closed. First download ≈ 15 MB. If a reading fails, try another minute."}
        </Notice>
        <div>
          <Button variant="ghost" disabled={busy} onClick={close}>
            Finish later
          </Button>
        </div>
      </Flow>
    );
  }

  if (step === 6)
    return (
      <>
        <Flow
          {...shared}
          title="Your vault is unlocked"
          body="Review your local wallet. You can add a passkey now or later in Security. The passkey applies to local payments over 100 XLM."
          stage={{
            label: "Your account",
            meta: "Local wallet",
            visual: <AccountCard account={account} />,
            caption: "Signer verified",
            note: `${source} · ${readingName(local, vault.unlockMinute)}`,
          }}
          footer={
            <>
              {!passkey && (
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
            <ProgressLine done title="Day-one signer" detail={shorten(signer)} />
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
          <HeartbeatPulse />
        </Flow>
        {adding && <AddPasskey close={() => showPasskey(false)} />}
      </>
    );

  return (
    <Flow
      {...shared}
      display
      eyebrow="All set"
      title="You’re in."
      body="Your return recording unlocked the signer you enrolled on day one. Open the console to sign with a different reading."
      stage={{
        label: "Verified",
        meta: "Local vault",
        visual: <Visual complete />,
        caption: "Same signer · Different day",
        note: shorten(signer),
      }}
      footer={
        <>
          {tour}
          {consoleButton}
        </>
      }
    >
      <div className="id-options">
        {vault.testnet && (
          <button type="button" onClick={() => go("testnet")}>
            <Point
              icon="global"
              title="Open Stellar testnet"
              detail="Review a smart account and a one-XLM test payment"
            />
            <Icon name="alt-arrow-right" />
          </button>
        )}
        <button type="button" onClick={() => go("send")}>
          <Point
            icon="plain-3"
            title="Sign a local payment"
            detail="Review an instruction in simulated XLM"
          />
          <Icon name="alt-arrow-right" />
        </button>
        {lastProof?.kind === "unlock" && lastProof.commitment === signer && (
          <a className="id-receipt" href={receiptUrl(lastProof.id)} download>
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

import type { Account, VaultSnapshot } from "@noha/protocol";
import { useEffect, useState } from "react";
import { CrossDayPanel, readingName } from "@/components/CrossDay";
import { AddPasskey } from "@/components/LocalPasskey";
import { Button, Dialog, GlassPanel, Heading, Icon } from "@/components/ui";
import { MissingAccount, ReceiptLink } from "@/components/wallet/shared";
import { stroops } from "@/lib/amount";
import { shorten, useApp } from "@/lib/app";
import { mock } from "@/lib/engine";
import { museSource } from "@/lib/muse";
import { vaultApi } from "@/lib/vault";
import { useAction, useChallenge } from "./hooks";
import { date, SaveKit } from "./kit";
import { Detail, Notice, Path, Point, Visual } from "./layout";
import { Portable } from "./Portable";

type Screen = "confirm" | "learn" | "save" | "backup";
function Reissue({
  screen,
  set,
  account,
  close,
}: {
  screen: Screen;
  set: (s: Screen) => void;
  account: Account;
  close: () => void;
}) {
  const { refresh, toast } = useApp();
  const { run, error, busy } = useAction();
  const check = useChallenge();
  const [progress, record] = useState(0);
  const [savedId, setSavedId] = useState<string>();
  const saved = savedId === account.credentialId;
  const [issued, update] = useState<string>();
  const saving = screen === "save" || screen === "backup";
  const learning = screen === "learn";
  const current = !issued || issued === account.credentialId;
  const title = saving
    ? issued
      ? "Save a new recovery kit"
      : "Save recovery kit"
    : learning
      ? "Reissue credential"
      : "Reissue credential?";
  const details = saving
    ? "Download a mock kit to practice recovery. Your mock signer stays the same."
    : learning
      ? "Confirm a fresh sample and verify presence before reissuing."
      : "Learn your signal again to make a fresh credential on this device. Your mock signer stays the same.";
  function complete() {
    toast(issued ? "Credential reissued · new mock kit saved" : "Mock recovery kit saved");
    close();
  }
  async function begin() {
    const result = await mock.start();
    record(result.progress);
    set("learn");
  }
  async function finish() {
    if (progress < 1) {
      const result = await mock.finish();
      if (result.state !== "enrolled") throw Error("Complete enrollment to continue.");
      record(result.progress);
    }
    await check.start();
  }
  async function commit() {
    const result = await mock.reissue();
    update(result.credentialId);
    refresh();
    set("save");
  }
  return (
    <Dialog label={title} onClose={close} locked={busy} className="id-dialog">
      <div className="id-intro">
        <p>Security · MOCK</p>
        <h2>{title}</h2>
        <p>{details}</p>
      </div>
      {screen !== "backup" && <Path names="reissue" current={saving ? 2 : learning ? 1 : 0} />}
      {saving ? (
        current ? (
          <SaveKit
            account={account}
            checked={saved}
            confirm={(ok) => setSavedId(ok ? account.credentialId : undefined)}
          />
        ) : (
          <Button onClick={refresh}>Reload credential</Button>
        )
      ) : (
        <>
          <Visual progress={learning ? progress : undefined} />
          {!learning && (
            <Notice>
              Old mock kits still work with a matching signal. Save the new one after.
            </Notice>
          )}
        </>
      )}
      {error && <Notice error>{error}</Notice>}
      {check.failed && !saving && (
        <Notice error>Signal check failed. Choose the owner’s signal in setup.</Notice>
      )}
      <div className="id-actions">
        {!saving && <p>{learning ? "Keep still, eyes open" : "Simulated enrollment"}</p>}
        <Button disabled={busy} onClick={close}>
          {saving ? "Close" : "Cancel"}
        </Button>
        {saving ? (
          <Button disabled={!saved || !current} variant="primary" onClick={complete}>
            Done
          </Button>
        ) : !learning ? (
          <Button variant="primary" disabled={busy} onClick={() => run(begin)}>
            Start
          </Button>
        ) : check.verified ? (
          <Button variant="primary" disabled={busy} onClick={() => run(commit)}>
            Confirm reissue
          </Button>
        ) : (
          <Button
            variant="primary"
            disabled={busy || (!!check.prompt && !check.failed)}
            onClick={() => run(finish)}
          >
            {check.failed ? "Try again" : check.prompt ? "Checking…" : "Finish learning"}
          </Button>
        )}
      </div>
    </Dialog>
  );
}

function DailyCap({ account }: { account: Account }) {
  const cap = stroops(account.dailyCap);
  const portion = cap ? Number((stroops(account.spentToday) * 100n) / cap) : 0;
  return (
    <div className="id-cap">
      <Detail label="Daily cap">
        {account.spentToday} of {account.dailyCap} XLM
      </Detail>
      <progress max={100} value={portion} aria-label="Daily cap used" />
    </div>
  );
}

const proofNames = {
  unlock: "Vault unlock",
  transfer: "Payment",
  agent: "Agent approval",
  reissue: "Credential reissue",
};

function SpendingLock({ vault }: { vault: VaultSnapshot }) {
  const { present, setVault, unlock, refresh, toast } = useApp();
  const { busy, error, run } = useAction();
  const frozen = vault.account?.rules.includes("frozen");
  const change = () => {
    if (frozen && !present) return unlock();
    void run(async () => {
      try {
        const state = await (frozen ? vaultApi.resume : vaultApi.freeze)(vault.revision);
        setVault(state);
        toast(frozen ? "Local spending resumed" : "Spending frozen · Vault locked");
      } catch (e) {
        refresh();
        throw e;
      }
    });
  };
  return (
    <>
      <Detail label="Local spending">{frozen ? "Frozen" : "Active"}</Detail>
      <p className="sub">
        {frozen
          ? "Unlock with a fresh EEG reading, then resume spending here."
          : "Freeze locks this vault and cancels the pending agent request."}
      </p>
      {error && <Notice error>{error}</Notice>}
      <Button disabled={busy} onClick={change}>
        {frozen ? (present ? "Resume spending" : "Unlock to resume") : "Freeze spending"}
      </Button>
    </>
  );
}

function VaultSecurity({ account, vault }: { account: Account; vault: VaultSnapshot }) {
  const { present, unlock, go } = useApp();
  const [action, setAction] = useState<"restore" | "reissue" | "unlock-passkey" | "passkey">();
  useEffect(() => {
    if (action === "unlock-passkey" && present) setAction("passkey");
  }, [action, present]);
  const proof = vault.lastProof;
  const source = museSource(vault.museProfile);
  return (
    <div className="id-security">
      <GlassPanel data-focus="credential">
        <Heading eyebrow="Local vault" title="Neural credential" />
        <div className="id-signers">
          <Point
            icon="fingerprint"
            title="EEG match"
            detail={
              vault.local
                ? "Local recording pair"
                : `${vault.muse ? source.label : "OpenNeuro"} · Participant ${vault.owner}`
            }
          >
            <Icon name={present ? "check-circle" : "lock-keyhole-minimalistic"} size="sm" />
            {present ? "Unlocked" : "Locked"}
          </Point>
          <Point icon="key-minimalistic" title="ML-DSA-44" detail="Signer commitment">
            Enrolled
          </Point>
          {vault.muse ? (
            <Point
              icon="repeat"
              title="Recording"
              detail={
                source.field ? "Public EEG · First lab visit" : "Public EEG · First home visit"
              }
            >
              {source.first}
            </Point>
          ) : (
            <Point icon="shield-keyhole" title="Passkey" detail="Second factor above 100 XLM">
              {vault.passkey ? "Active" : "Optional"}
            </Point>
          )}
        </div>
        <code className="mono-note" style={{ overflowWrap: "anywhere", userSelect: "all" }}>
          {account.credentialId}
        </code>
        <Notice>Each payment requires a separate reading from the return visit.</Notice>
        <div className="id-buttons">
          <Button variant="primary" icon="shield-keyhole" onClick={unlock}>
            {present ? "Manage vault" : "Unlock with EEG"}
          </Button>
          <Button icon="restart" onClick={() => setAction("reissue")}>
            Reissue credential
          </Button>
          {!vault.passkey && (!vault.muse || vault.guarded) && (
            <Button
              icon="key-minimalistic"
              onClick={() => setAction(present ? "passkey" : "unlock-passkey")}
            >
              {present ? "Add passkey" : "Unlock to add a passkey"}
            </Button>
          )}
        </div>
      </GlassPanel>
      <GlassPanel>
        <Heading eyebrow="Local wallet" title="Rules" />
        <div className="id-rules">
          <DailyCap account={account} />
          <Detail label="Unlock window">90 s</Detail>
          {vault.passkey && (
            <Detail label="Passkey">Over 100 XLM{vault.guarded && " per day"}</Detail>
          )}
          <Detail label="Asset">Simulated XLM</Detail>
          <Detail label="Network">No submission</Detail>
          {vault.headset && !present && (
            <a className="ui-button secondary" href="/live?wallet=1">
              Use a live headset
            </a>
          )}
          {vault.guarded && vault.headset && <SpendingLock vault={vault} />}
        </div>
      </GlassPanel>
      <GlassPanel>
        <Heading eyebrow="Verification" title="Latest local signature" />
        {proof ? (
          <>
            <div className="id-rules">
              <Detail label="Verified">{proofNames[proof.kind]}</Detail>
              {proof.passkey && <Detail label="Second factor">Passkey verified</Detail>}
              <Detail label="Return recording">{readingName(vault, proof.minute)}</Detail>
              <Detail label="Signed at">{new Date(proof.at).toLocaleString()}</Detail>
              <Detail label="Digest">
                <code>{shorten(proof.digest)}</code>
              </Detail>
            </div>
            <div className="id-buttons">
              <ReceiptLink id={proof.id} />
              <Button icon="history" onClick={() => go("history")}>
                Local activity
              </Button>
              {vault.testnet && (
                <Button icon="global" onClick={() => go("testnet")}>
                  Testnet activity
                </Button>
              )}
            </div>
          </>
        ) : (
          <p>Use a later recording to unlock the vault and verify the first signature.</p>
        )}
      </GlassPanel>
      <GlassPanel>
        <Heading eyebrow="Recovery" title="Local backup" />
        <div className="id-rules">
          <Detail label="Storage">{vault.persistent ? "On this device" : "This session"}</Detail>
          <Detail label="Issued">{date(account.issuedAt)}</Detail>
          <Detail label="Last restore">{vault.restoredAt ? date(vault.restoredAt) : "None"}</Detail>
        </div>
        <p>
          Restore from the ML-KEM backup or reissue the credential while keeping the same signer.
        </p>
        <Button variant="ghost" icon="restart" onClick={() => setAction("restore")}>
          Restore backup
        </Button>
        <Portable />
      </GlassPanel>
      {action === "passkey" ? (
        <AddPasskey close={() => setAction(undefined)} />
      ) : action ? (
        <CrossDayPanel
          initial={action === "unlock-passkey" ? undefined : action}
          close={() => setAction(undefined)}
        />
      ) : null}
    </div>
  );
}

export function Security() {
  const { mode, account, vault, present, go, unlock, latest } = useApp();
  const [screen, set] = useState<Screen>();
  if (mode === "replay")
    return vault && account ? (
      <VaultSecurity account={account} vault={vault} />
    ) : (
      <div className="id-rules">
        <MissingAccount />
        <Portable />
      </div>
    );
  const beat = latest["chain.heartbeat"];
  const enabled = mode === "mock" && !!account;
  const active = account?.signers.length;
  return (
    <div className="id-security">
      <GlassPanel>
        <Heading eyebrow="Signers" title="Who can sign" />
        <div className="id-signers">
          <Point
            icon="face-scan-circle"
            title="Your mind"
            detail={account?.signers.join(", ") ?? "No connected signer"}
          >
            <Icon name="check-circle" size="sm" />
            {active ? "Active" : "Unavailable"}
          </Point>
          <Point
            icon="key-minimalistic"
            title="Passkey"
            detail="Additional approval · local V2 contract"
          >
            <Icon name="history" size="sm" />
            Local only
          </Point>
          <Point
            icon="shield-check"
            title="Guardian"
            detail="Restricted recovery · local V2 contract"
          >
            <Icon name="history" size="sm" />
            Local only
          </Point>
        </div>
        <Notice>Mock credential changes stay on this device.</Notice>
      </GlassPanel>
      <GlassPanel>
        <Heading eyebrow={enabled ? "Mock account" : "Account"} title="Rules" />
        <div className="id-rules">
          {account ? (
            <DailyCap account={account} />
          ) : (
            <Detail label="Daily cap">Unavailable</Detail>
          )}
          <Detail label="Presence window">
            {beat ? `${beat.windowSeconds} s` : "Unavailable"}
          </Detail>
          <Detail label="Asset">{enabled ? "XLM only" : "Unavailable"}</Detail>
          <Detail label="Recipients">{enabled ? "Stellar addresses" : "Unavailable"}</Detail>
        </div>
      </GlassPanel>
      <GlassPanel data-focus="credential">
        <Heading eyebrow="Credential" title="Neural credential" />
        <div className="id-rules">
          <Detail label="Credential">{account?.credentialId}</Detail>
          <Detail label="Issued">{account && date(account.issuedAt)}</Detail>
          <Detail label="Recovery kit">
            {enabled ? "Mock kit · public metadata" : "Unavailable"}
          </Detail>
        </div>
        <div className="id-buttons">
          <Button
            disabled={!enabled}
            icon="restart"
            onClick={() => (present ? set("confirm") : unlock())}
          >
            {present || !enabled ? "Reissue credential" : "Unlock to reissue"}
          </Button>
          <Button icon="download-minimalistic" disabled={!enabled} onClick={() => set("backup")}>
            Save recovery kit
          </Button>
        </div>
        <Notice>
          {enabled
            ? "Reissue keeps the same signer. Old kits still work with a matching signal."
            : "Run make dev to practice credential changes."}
        </Notice>
      </GlassPanel>
      <GlassPanel>
        <Heading eyebrow="Recovery" title="Lost this device?" />
        <p>Use a saved mock kit and the public demo code to practice recovery.</p>
        <Button variant="ghost" icon="restart" disabled={!enabled} onClick={() => go("restore")}>
          Restore account
        </Button>
      </GlassPanel>
      {screen && enabled && (
        <Reissue account={account} screen={screen} set={set} close={() => set(undefined)} />
      )}
    </div>
  );
}

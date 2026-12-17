import type { Account } from "@noha/protocol";
import { useState } from "react";
import { Button, Dialog, GlassPanel, Heading, Icon } from "@/components/ui";
import { stroops } from "@/lib/amount";
import { useApp } from "@/lib/app";
import { mock } from "@/lib/engine";
import { useAction, useChallenge } from "./hooks";
import { date, SaveKit } from "./kit";
import { Detail, Notice, Path, Point, Visual } from "./layout";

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

export function Security() {
  const { mode, account, present, go, unlock, latest } = useApp();
  const [screen, set] = useState<Screen>();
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
            detail={account?.signers.join(", ") ?? "ML-DSA-44 · Stellar testnet account"}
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
        <Notice>The testnet account keeps its original signer.</Notice>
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

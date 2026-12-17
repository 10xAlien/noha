"use client";

import { useRef, useState } from "react";
import { shorten, useApp } from "@/lib/app";
import { createPasskey, localhostSecurity, passkeyOrigin, passkeySupport } from "@/lib/passkey";
import { vaultApi } from "@/lib/vault";
import { Detail, Notice, Point } from "./identity/layout";
import { Button, Dialog, Icon, Mindprint } from "./ui";
import "./identity/identity.css";
import "@/styles/passkey.css";

export function AddPasskey({ close }: { close: () => void }) {
  const { mode, vault, present, setVault, refresh, toast } = useApp();
  const signer = useRef(vault?.account?.credentialId);
  const inflight = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  if (mode !== "replay" || !vault?.account) return null;
  const { account, revision, passkey } = vault;
  const ready = present && signer.current === account.credentialId;
  const unsupported = passkeySupport();
  async function register() {
    if (!ready || inflight.current || passkey || unsupported) return;
    inflight.current = true;
    setBusy(true);
    setError("");
    try {
      const options = await vaultApi.registration(revision);
      const credential = await createPasskey(options);
      const saved = await vaultApi.register(revision, credential);
      if (!saved.passkey || saved.account?.credentialId !== signer.current)
        throw Error("Check the current vault before trying again.");
      setVault(saved);
      close();
      toast("Passkey added · Required above 100 XLM");
    } catch (cause) {
      refresh();
      setError(cause instanceof Error ? cause.message : "Passkey setup failed. Try again.");
    } finally {
      inflight.current = false;
      setBusy(false);
    }
  }

  return (
    <Dialog label="Add a passkey" className="passkey-enrollment" locked={busy} onClose={close}>
      <aside className="id-stage">
        <div>
          Second factor<span>Over 100 XLM</span>
        </div>
        <div className="id-visual">
          <Mindprint />
          <span className="orb">
            <Icon name="key-minimalistic" size="lg" />
          </span>
        </div>
        <div>
          Two keys for large payments<span>Your mind, plus a passkey above 100 XLM</span>
        </div>
      </aside>
      <div className="id-body">
        <div className="id-intro">
          <p>REPLAYED · Local vault · {shorten(account.credentialId)}</p>
          <h1>Add a passkey</h1>
          <p>
            For payments over 100 XLM, confirm your passkey as well as your EEG reading. The local
            wallet checks both before signing.
          </p>
        </div>
        <div className="passkey-factors">
          <Point icon="soundwave" title="Your mind" detail="Return EEG">
            {ready && <Icon name="check" size="sm" />}
            {ready ? "Verified" : "Locked"}
          </Point>
          <Point
            icon="key-minimalistic"
            title="Passkey"
            detail={vault?.guarded ? "Over 100 XLM per day" : "Over 100 XLM"}
          >
            Required
          </Point>
        </div>
        <div>
          <p className="sub">Your limits</p>
          <Detail label="Daily limit">{account.dailyCap} XLM</Detail>
          <Detail label="Passkey needed">Over 100 XLM</Detail>
          <Detail label="Agent budget">{account.agentBudget} XLM per payment</Detail>
        </div>
        <Notice>
          {vault.persistent
            ? "Adding a passkey is optional. Once added, it stays required for this vault after restore or reissue."
            : "This vault lasts until the engine stops. Your authenticator can keep the passkey after the session ends."}
        </Notice>
        {busy ? (
          <p role="status">Confirm the passkey in your browser…</p>
        ) : passkey ? (
          <p role="status">This vault already has a passkey.</p>
        ) : !ready ? (
          <Notice error>Close this panel and unlock the vault again.</Notice>
        ) : !passkeyOrigin() ? (
          <Notice>Open localhost and select Add passkey in Security to continue.</Notice>
        ) : (
          (unsupported || error) && <Notice error>{unsupported || error}</Notice>
        )}
        <div className="id-actions">
          <Button variant="ghost" disabled={busy} onClick={close}>
            {passkey || !ready ? "Close" : "Skip for now"}
          </Button>
          {!passkey &&
            ready &&
            (!passkeyOrigin() ? (
              <a href={localhostSecurity} className="ui-button primary">
                <Icon name="arrow-right-up" />
                Open on localhost
              </a>
            ) : (
              <Button
                icon="key-minimalistic"
                variant="primary"
                disabled={busy || !!unsupported}
                onClick={() => void register()}
              >
                {busy ? "Adding…" : "Add passkey"}
              </Button>
            ))}
        </div>
      </div>
    </Dialog>
  );
}

import { useState } from "react";
import { Button, Dialog } from "@/components/ui";
import { useApp } from "@/lib/app";
import { type VaultSnapshot, vaultApi } from "@/lib/vault";
import { Notice } from "./layout";

type Operation = "export" | "import" | "erase";
const titles = {
  export: "Export encrypted backup",
  import: "Import encrypted backup",
  erase: "Delete local vault",
};

function download(archive: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([archive], { type: "application/octet-stream" }));
  link.download = "noha-backup.noha";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
}

export function Portable({ onImport }: { onImport?: (vault: VaultSnapshot) => void }) {
  const { vault, present, setVault, toast, refresh } = useApp();
  const [review, choose] = useState<{ view: Operation; revision: string }>();
  const [kit, setKit] = useState<{ archive: string; code: string }>();
  const [input, edit] = useState("");
  const [file, select] = useState<File>();
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  const [ack, check] = useState(false);
  if (!vault) return null;
  const { account, revision } = vault;
  const view = review?.view;
  const changed = view === "import" ? !!account : review?.revision !== revision;
  const fileError = !file
    ? ""
    : !file.size
      ? "This file is empty. Choose the downloaded .noha backup."
      : file.size > 8 * 1024 * 1024
        ? "Choose a recovery file up to 8 MB."
        : "";
  const code = input.trim().toLowerCase();
  const validCode = /^[0-9a-f]{64}$/.test(code);
  const codeHint = /[^0-9a-f]/.test(code)
    ? "Use only digits and the letters A through F."
    : code.length > 64
      ? "The code is too long. Check for extra characters."
      : validCode
        ? "Code format complete"
        : `${code.length} of 64 characters`;
  const ready =
    view === "erase"
      ? input === "DELETE" && present
      : view === "import"
        ? !!file && !fileError && validCode
        : present;
  function close() {
    choose(undefined);
    edit("");
    setKit(undefined);
    select(undefined);
    fail("");
    check(false);
  }
  async function run(op: Operation) {
    if (!ready || changed || busy || op !== view) return;
    setBusy(true);
    fail("");
    try {
      if (op === "export") {
        const result = await vaultApi.exportKit(revision);
        setKit(result);
        download(result.archive);
      } else if (op === "import") {
        if (!file) return;
        const next = await vaultApi.importKit(revision, await file.text(), code);
        if (!next.account || next.owner === null || next.unlockedUntil !== null)
          throw Error("Check the restored vault in the console before continuing.");
        setVault(next);
        close();
        onImport?.(next);
        toast("Backup restored · unlock with EEG");
      } else if (account && input === "DELETE") {
        setVault(await vaultApi.erase(revision, account.credentialId));
        close();
        toast("Local vault deleted");
      }
    } catch (reason) {
      fail(reason instanceof Error ? reason.message : "Check your local engine.");
      refresh();
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      {account ? (
        <div className="id-tools">
          <Button disabled={!present} onClick={() => choose({ view: "export", revision })}>
            {titles.export}
          </Button>
          <Button
            disabled={!present}
            variant="ghost"
            onClick={() => choose({ view: "erase", revision })}
          >
            {titles.erase}
          </Button>
          {!present && <p>Unlock to export or delete this vault.</p>}
        </div>
      ) : (
        <Button onClick={() => choose({ view: "import", revision })}>
          {onImport ? "Restore account" : titles.import}
        </Button>
      )}
      {view && (
        <Dialog label={titles[view]} className="id-dialog" onClose={close} locked={busy}>
          <div className="id-intro">
            <p>Security · REPLAYED</p>
            <h2>{titles[view]}</h2>
            {view === "export" ? (
              <p>
                Keep the recovery code separate from the file. Together they restore your signer and
                local history. You’ll still need a matching recording.
              </p>
            ) : view === "erase" ? (
              <p>
                Removes this local credential, backup and wallet history. Your recordings,
                downloaded files, transaction logs and testnet accounts remain. Type DELETE to
                confirm.
              </p>
            ) : (
              <p>
                Use a file you exported and the separate 64-character code. Open the same recording
                source first. The recovered wallet starts locked.
              </p>
            )}
          </div>
          {kit ? (
            <div className="portable-fields">
              <div>
                Recovery code<code>{kit.code}</code>
              </div>
              <p className="sub">
                Closing this window hides the code. Keep it separate from noha-backup.noha.
              </p>
              <label className="id-buttons">
                <input type="checkbox" checked={ack} onChange={(e) => check(e.target.checked)} />I
                saved the code separately
              </label>
            </div>
          ) : (
            view !== "export" && (
              <div className="portable-fields">
                {view === "import" && (
                  <label>
                    Backup file
                    <input
                      type="file"
                      accept=".noha"
                      disabled={busy}
                      aria-invalid={!!fileError}
                      onChange={(e) => {
                        select(e.target.files?.[0]);
                        fail("");
                      }}
                    />
                  </label>
                )}
                <label>
                  {view === "erase" ? "Confirmation" : "Recovery code"}
                  <input
                    type={view === "erase" ? "text" : "password"}
                    autoComplete="off"
                    disabled={busy}
                    aria-describedby={view === "import" ? "code-hint" : undefined}
                    aria-invalid={view === "import" && !!code && !validCode}
                    value={input}
                    onChange={(e) => {
                      edit(e.target.value);
                      fail("");
                    }}
                  />
                </label>
                {view === "import" && (
                  <p className="sub" id="code-hint" role="status">
                    {codeHint}
                  </p>
                )}
              </div>
            )
          )}
          {fileError && <Notice error>{fileError}</Notice>}
          {!kit && changed ? (
            <Notice error>The vault changed. Cancel and review the current vault.</Notice>
          ) : !kit && !present && view !== "import" ? (
            <Notice error>The signing window closed. Unlock the vault again.</Notice>
          ) : error ? (
            <Notice error>{error}</Notice>
          ) : null}
          <div className="id-actions">
            {kit ? (
              <>
                <Button icon="download-minimalistic" onClick={() => download(kit.archive)}>
                  Download again
                </Button>
                <Button variant="primary" disabled={!ack} onClick={close}>
                  Done
                </Button>
              </>
            ) : (
              <>
                <Button disabled={busy} onClick={close}>
                  Cancel
                </Button>
                <Button
                  disabled={busy || !ready || changed}
                  variant={view === "erase" ? "danger" : "primary"}
                  onClick={() => void run(view)}
                >
                  {view === "export"
                    ? "Download backup"
                    : view === "erase"
                      ? "Delete vault"
                      : "Restore from file"}
                </Button>
              </>
            )}
          </div>
        </Dialog>
      )}
    </>
  );
}

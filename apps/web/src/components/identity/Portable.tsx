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

export function Portable({ onImport }: { onImport?: (vault: VaultSnapshot) => void }) {
  const { vault, present, setVault, toast, refresh } = useApp();
  const [view, choose] = useState<Operation>();
  const [kit, setKit] = useState<{ archive: string; code: string }>();
  const [input, edit] = useState("");
  const [file, select] = useState<File>();
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  const [ack, check] = useState(false);
  if (!vault) return null;
  const { account, revision } = vault;
  function close() {
    choose(undefined);
    edit("");
    setKit(undefined);
    select(undefined);
    fail("");
    check(false);
  }
  async function run(op: Operation) {
    setBusy(true);
    fail("");
    try {
      if (op === "export") {
        const result = await vaultApi.exportKit(revision);
        setKit(result);
        const link = document.createElement("a");
        link.href = URL.createObjectURL(
          new Blob([result.archive], { type: "application/octet-stream" }),
        );
        link.download = "noha-backup.noha";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 10000);
      } else if (op === "import") {
        if (!file || file.size > 8 * 1024 * 1024)
          throw Error("Select a Noha recovery file up to 8 MB.");
        const next = await vaultApi.importKit(
          revision,
          await file.text(),
          input.trim().toLowerCase(),
        );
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
  const ready =
    view === "erase"
      ? input === "DELETE" && present
      : view === "import"
        ? !!file && /^[0-9a-f]{64}$/i.test(input.trim())
        : present;
  return (
    <>
      {account ? (
        <div className="id-tools">
          <Button disabled={!present} onClick={() => choose("export")}>
            {titles.export}
          </Button>
          <Button disabled={!present} variant="ghost" onClick={() => choose("erase")}>
            {titles.erase}
          </Button>
          {!present && <p>Unlock to export or delete this vault.</p>}
        </div>
      ) : (
        <Button onClick={() => choose("import")}>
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
                      onChange={(e) => select(e.target.files?.[0])}
                    />
                  </label>
                )}
                <label>
                  {view === "erase" ? "Confirmation" : "Recovery code"}
                  <input
                    type={view === "erase" ? "text" : "password"}
                    autoComplete="off"
                    maxLength={64}
                    value={input}
                    onChange={(e) => edit(e.target.value)}
                  />
                </label>
              </div>
            )
          )}
          {error && <Notice error>{error}</Notice>}
          <div className="id-actions">
            {kit ? (
              <Button variant="primary" disabled={!ack} onClick={close}>
                Done
              </Button>
            ) : (
              <>
                <Button disabled={busy} onClick={close}>
                  Cancel
                </Button>
                <Button
                  disabled={busy || !ready}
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

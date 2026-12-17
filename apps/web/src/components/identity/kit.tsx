import type { Account } from "@noha/protocol";
import { useState } from "react";
import { Button, Icon } from "@/components/ui";
import { Detail, Notice, Point } from "./layout";

// This fixture contains public mock identifiers only. Real recovery stays in the vault.
const kind = "noha.mock.v1";
export const filename = "noha-mock-kit.json";
export const code = "NOHA";
export function kitFor({ credentialId, issuedAt }: Account) {
  return { kind, credentialId, issuedAt };
}
type Kit = ReturnType<typeof kitFor>;
export function date(ms: number) {
  return new Date(ms).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export async function readKit(file: File): Promise<Kit> {
  if (file.size <= 512) {
    try {
      const kit = JSON.parse(await file.text());
      if (
        kit.kind === kind &&
        typeof kit.credentialId === "string" &&
        /^mock-credential(-[0-9]+)?$/.test(kit.credentialId) &&
        Number.isSafeInteger(kit.issuedAt) &&
        kit.issuedAt > 0 &&
        kit.issuedAt <= 8.64e15 &&
        Object.keys(kit).length === 3
      )
        return { kind, credentialId: kit.credentialId, issuedAt: kit.issuedAt };
    } catch {
      // The file picker can return an unreadable file or invalid JSON.
    }
  }
  throw Error("Choose a Noha mock kit downloaded from Security or setup.");
}

export function KitPreview({ kit }: { kit?: Kit }) {
  return (
    <div className="id-kit" data-loaded={!!kit}>
      <Point icon="shield-keyhole" title={filename} detail="Mock kit · public metadata" />
      <pre>{kit ? JSON.stringify(kit, null, 2) : "Choose a demo kit to preview it here."}</pre>
      <Detail label="Credential">{kit?.credentialId}</Detail>
      <Detail label="Signal template">Not included</Detail>
      <Detail label="Issued">{kit && date(kit.issuedAt)}</Detail>
    </div>
  );
}

export function SaveKit({
  account,
  checked,
  confirm,
}: {
  account: Account;
  checked: boolean;
  confirm: (checked: boolean) => void;
}) {
  const [downloaded, setDownloaded] = useState<string>();
  const ready = downloaded === account.credentialId;
  function download() {
    const a = document.createElement("a");
    const blob = new Blob([JSON.stringify(kitFor(account))], { type: "application/json" });
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    setDownloaded(account.credentialId);
  }
  return (
    <div className="id-save">
      <Point icon="shield-keyhole" title={filename} detail="Mock kit · public metadata">
        <Button icon="download-minimalistic" onClick={download}>
          Download
        </Button>
      </Point>
      <label>
        <input
          type="checkbox"
          disabled={!ready}
          checked={checked && ready}
          onChange={(e) => confirm(e.target.checked)}
        />
        I saved my mock kit
      </label>
      <Notice>Use the public code {code} to practice restoring this kit.</Notice>
    </div>
  );
}

export function KitInput({ load }: { load: (file: File) => void }) {
  return (
    <label
      className="id-drop"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        const file = e.dataTransfer.files[0];
        if (file) load(file);
      }}
    >
      <span className="id-medallion">
        <Icon name="inbox" />
      </span>
      Drop your mock kit
      <small>{filename}</small>
      <span>Choose file</span>
      <input
        type="file"
        accept=".json"
        aria-label="Choose file"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file) load(file);
        }}
      />
    </label>
  );
}

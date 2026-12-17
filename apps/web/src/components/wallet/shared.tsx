import type { Account } from "@noha/protocol";
import type { ReactNode } from "react";
import { Button, GlassPanel, Icon } from "@/components/ui";
import { decimal, stroops } from "@/lib/amount";
import { useApp } from "@/lib/app";
import { downloadReceipt, receiptUrl } from "@/lib/vault";
import s from "./wallet.module.css";

export const numeric = (value: string) => decimal(stroops(value)).replace(/\.0+$/, "");

export function available(account: Account) {
  const today = stroops(account.dailyCap) - stroops(account.spentToday);
  const balance = stroops(account.balances.XLM ?? "0");
  if (today < balance) return today;
  return balance;
}

export function ratio(part: bigint, total: bigint) {
  if (total <= 0n || part <= 0n) return "0%";
  return part >= total ? "100%" : `${Number((part * 10000n) / total) / 100}%`;
}

export const timeOfDay = (ts: number) =>
  new Date(ts).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });

export function ReceiptLink({ id }: { id: string }) {
  return (
    <a
      className={`ui-button secondary ${s.receipt}`}
      onClick={downloadReceipt}
      href={receiptUrl(id)}
      download
    >
      <Icon name="download-minimalistic" />
      Download receipt
    </a>
  );
}

export function EmptyState({
  title,
  children,
  action,
}: {
  title: string;
  children: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className={s.empty}>
      <span className="orb">
        <Icon name="inbox" />
      </span>
      <h3>{title}</h3>
      <p>{children}</p>
      {action}
    </div>
  );
}

export function MissingAccount() {
  const { mode, vault, refresh, go } = useApp();
  if (mode === "replay" && vault) {
    return (
      <GlassPanel>
        <EmptyState
          title="Create your local vault"
          action={
            <Button variant="primary" icon="fingerprint" onClick={() => go("authentication")}>
              Enroll with EEG
            </Button>
          }
        >
          {vault.museProfile === "v6" || vault.museProfile === "v7"
            ? "Enroll with a Muse S recording from Lab 1. On a later date, use Field A to unlock and Field B to sign locally."
            : vault.muse
              ? "Enroll with Muse 2 EEG from Visit 2, then use separate recordings from a later visit to unlock and sign locally."
              : "Enroll from the first visit, then use a later recording to unlock your vault and sign a local payment."}
        </EmptyState>
      </GlassPanel>
    );
  }
  const canRetry = mode === "mock" || mode === "replay";
  return (
    <GlassPanel>
      <EmptyState
        title={canRetry ? "Waiting for your account" : "Wallet unavailable"}
        action={
          canRetry && (
            <Button icon="restart" onClick={refresh}>
              Retry
            </Button>
          )
        }
      >
        {mode === "replay"
          ? "Start make demo to enable cross-day signing, then retry."
          : canRetry
            ? "Check the local engine connection."
            : "No connected account."}
      </EmptyState>
    </GlassPanel>
  );
}

export function Avatar({ name }: { name: string }) {
  return (
    <span aria-hidden className={s.avatar}>
      {name.slice(0, 1).toUpperCase()}
    </span>
  );
}
export function TokenAvatar({ asset }: { asset: "XLM" | "USDC" }) {
  return (
    <span className={s.token} data-asset={asset}>
      <Icon name={asset.toLowerCase()} size="lg" />
    </span>
  );
}

import type { Account } from "@noha/protocol";
import type { ReactNode } from "react";
import { Button, GlassPanel, Icon } from "@/components/ui";
import { decimal, stroops } from "@/lib/amount";
import { useApp } from "@/lib/app";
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
  const { mode, refresh } = useApp();
  const canRetry = mode === "mock";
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
          ? "Replay shows EEG measurements. Start make dev to try mock payments."
          : canRetry
            ? "Check the mock engine connection."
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

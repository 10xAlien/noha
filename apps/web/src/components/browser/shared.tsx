import type { Attack } from "@noha/protocol";
import { type ReactNode, useEffect, useRef, useState } from "react";
import { Button, Icon } from "@/components/ui";
import { type AccountPlan, type Receipt, Testnet } from "@/lib/browser/chain";
import { explorer, type HistoryEntry, readHistory } from "@/lib/browser/history";
import { Failure, Vanished } from "@/lib/browser/network";
import type { Session } from "@/lib/browser/vault";

export type Scenario = Attack["scenario"];
export type Account = {
  plan: AccountPlan;
  deployed: boolean;
  receipts: Receipt[];
  attempts: Partial<Record<Scenario, { hash: string; detail: string }>>;
};
export type Active = Session<Account>;
export type Run = (label: string, action: () => Promise<void>) => void;
export const views = {
  wallet: ["Wallet", "wallet"],
  receive: ["Receive", "arrow-down"],
  send: ["Send", "plain-3"],
  history: ["History", "history"],
  security: ["Security", "shield-check"],
  agents: ["Agent guardrails", "cpu"],
  attacks: ["Attack Lab", "test-tube"],
  transparency: ["Transparency", "chart-2"],
};
export type View = keyof typeof views;
export const short = (value: string) => `${value.slice(0, 7)}…${value.slice(-6)}`;
export const time = (seconds: number) =>
  new Date(seconds * 1000).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
export type Problem = { message: string; code?: string; retry?: boolean };
export function explain(error: unknown): Problem {
  if (error instanceof Failure) return error;
  // Our own checks throw plain errors with a readable sentence. Anything else is unexpected.
  if (error instanceof Error && error.name === "Error") return { message: error.message };
  return {
    message: "Could not complete this step. Refresh the ledger before retrying.",
    code: String(error).slice(0, 160),
  };
}

export function Copy({ value, label = "Copy address" }: { value: string; label?: string }) {
  const [result, show] = useState("");
  useEffect(() => {
    if (!result) return;
    const timer = setTimeout(() => show(""), 3000);
    return () => clearTimeout(timer);
  }, [result]);
  return (
    <Button
      icon={result === "Copied" ? "check" : "copy"}
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(value);
          show("Copied");
        } catch {
          show("Select and copy manually");
        }
      }}
    >
      {result || label}
    </Button>
  );
}

export function Tx({ hash, children }: { hash: string; children?: ReactNode }) {
  return (
    <a href={explorer(hash)} title={hash} target="_blank" rel="noreferrer">
      {children ?? short(hash)} <Icon name="arrow-right-up" size="sm" />
    </a>
  );
}

export function Activity({ entries }: { entries: HistoryEntry[] }) {
  return entries.length ? (
    <ul className="activity">
      {entries.map((row) => (
        <li key={row.id} data-hash={row.hash}>
          <span className="activity-icon">
            <Icon
              name={
                row.status === "FAILED"
                  ? "shield-keyhole"
                  : row.amount
                    ? row.amount.startsWith("-")
                      ? "arrow-up"
                      : "arrow-down"
                    : "check-circle"
              }
            />
          </span>
          <div>
            <strong>{row.label}</strong>
            <small>
              {time(row.createdAt)} · Ledger {row.ledger}
            </small>
            {row.counterparty && <code title={row.counterparty}>{short(row.counterparty)}</code>}
          </div>
          <div>
            {row.amount ? (
              <strong className={row.amount.startsWith("-") ? "" : "good"}>{row.amount} XLM</strong>
            ) : (
              <small>{row.status}</small>
            )}
            <Tx hash={row.hash} />
          </div>
        </li>
      ))}
    </ul>
  ) : (
    <p>Confirmed activity will appear here after the next ledger closes.</p>
  );
}

export function Modal({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current;
    el?.showModal();
    return () => el?.close();
  }, []);
  return (
    <dialog aria-label={title} ref={ref} onCancel={close}>
      <div className="between">
        <h2>{title}</h2>
        <Button variant="ghost" icon="close" aria-label="Close" onClick={close} />
      </div>
      {children}
    </dialog>
  );
}

export function useLedger(session: Active, refresh: number) {
  const [history, update] = useState<Awaited<ReturnType<typeof readHistory>>>();
  const [guard, policy] = useState<Awaited<ReturnType<Testnet["state"]>>>();
  const [warning, warn] = useState("");
  const [gone, lose] = useState(false);
  const ready = session.data?.deployed;
  // Re-read after each operation, on manual refresh and while the wallet is open.
  // biome-ignore lint/correctness/useExhaustiveDependencies: manual refresh and confirmations restart polling
  useEffect(() => {
    if (!ready) return;
    let active = true;
    let failures = 0;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      const account = session.data;
      if (!account || !active) return;
      const { plan, receipts } = account;
      const net = new Testnet(plan, session, async () => {});
      const [h, g] = await Promise.allSettled([
        readHistory(plan.wallet, receipts, plan.payer),
        net.state(),
      ]);
      if (!active) return;
      if (h.status === "fulfilled") update(h.value);
      if (g.status === "fulfilled") policy(g.value);
      const reset = g.status === "rejected" && g.reason instanceof Vanished;
      const failed = [h, g].some((x) => x.status === "rejected");
      failures = failed ? failures + 1 : 0;
      lose(reset);
      warn(
        reset
          ? g.reason.message
          : failed
            ? "Stellar data may be delayed. Retrying automatically."
            : "",
      );
      const catchingUp = h.status === "fulfilled" && h.value.catchingUp;
      timer = setTimeout(poll, catchingUp ? 2000 : Math.min(10_000 * 2 ** failures, 60_000));
    }
    poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [ready, session, refresh]);
  return { history, guard, warning, gone };
}

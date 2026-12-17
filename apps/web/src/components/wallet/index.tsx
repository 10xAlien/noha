"use client";
import type { Account, Activity } from "@noha/protocol";
import { useState } from "react";
import {
  Button,
  Chip,
  DetailRow,
  Dialog,
  GlassPanel,
  Heading,
  HeartbeatPulse,
  Icon,
  useClock,
} from "@/components/ui";
import { formatAmount, stroops } from "@/lib/amount";
import { shorten, useApp } from "@/lib/app";
import {
  EmptyState,
  MissingAccount,
  numeric,
  ReceiptLink,
  ratio,
  TokenAvatar,
  timeOfDay,
} from "./shared";
import s from "./wallet.module.css";

function Limits({ account }: { account: Account }) {
  const { latest, vault } = useApp();
  const beat = latest["chain.heartbeat"];
  const lastPayment = account.history.find((item) => item.kind === "agent");
  return (
    <div className={s.limits}>
      <div className="spread">
        Spent today{" "}
        <b>
          {numeric(account.spentToday)} of {numeric(account.dailyCap)} XLM
        </b>
      </div>
      <div className="meter">
        <i style={{ width: ratio(stroops(account.spentToday), stroops(account.dailyCap)) }} />
      </div>
      <div className="spread">
        Agent budget{" "}
        <b>
          {lastPayment ? numeric(lastPayment.amount) : "0"} of {numeric(account.agentBudget)} XLM
        </b>
      </div>
      <div
        className="meter tone-info"
        title="Last agent payment relative to the per-payment budget"
      >
        <i
          style={{
            width: ratio(stroops(lastPayment?.amount ?? "0"), stroops(account.agentBudget)),
          }}
        />
      </div>
      {lastPayment && stroops(lastPayment.amount) > stroops(account.agentBudget) && (
        <p className="sub">Approved above the agent budget</p>
      )}
      {vault?.guarded && (
        <div className="spread">
          Stellar contract <b>Guarded V2 · Local</b>
        </div>
      )}
      {account.mode === "replay" && vault?.passkey && (
        <div className="spread">
          Passkey required <b>Above 100 XLM{vault?.guarded && " per day"}</b>
        </div>
      )}
      <div className="spread">
        {account.mode === "replay" ? "Vault window" : "Heartbeat window"}
        <b>
          {account.mode === "replay" ? "90 s" : beat ? `${beat.windowSeconds} s` : "Unavailable"}
        </b>
      </div>
    </div>
  );
}

function Receive({ onClose }: { onClose: () => void }) {
  return (
    <Dialog label="Receive" onClose={onClose}>
      <div className={s.title}>
        <p className="sub">Receive · MOCK</p>
        <h1>Receive to your account</h1>
        <p>Stellar testnet</p>
      </div>
      <EmptyState title="Deposit address unavailable">
        This mock wallet uses a local balance. It cannot receive network transfers.
      </EmptyState>
      <div className={s.footer}>
        <Button variant="primary" onClick={onClose}>
          Done
        </Button>
      </div>
    </Dialog>
  );
}

const verbs = {
  sent: "Sent to",
  received: "Received from",
  refused: "Spend refused",
  agent: "Agent paid",
};
function TxRow({ entry, compact = false }: { entry: Activity; compact?: boolean }) {
  const [open, setOpen] = useState(false);
  const { account } = useApp();
  const { kind, asset, party, amount, at, detail, id } = entry;
  const received = kind === "received",
    refused = kind === "refused";
  const replay = account?.mode === "replay";
  const signed = replay && (kind === "sent" || kind === "agent");
  const status = refused ? "Refused" : signed ? "Signed" : "Simulated";
  const contact = account?.contacts.find((c) => c.name === party || c.address === party);
  const recipient = contact?.name ?? shorten(party);
  return (
    <>
      <button type="button" className={s.tx} data-compact={compact} onClick={() => setOpen(true)}>
        <span className="orb">
          <Icon name={received ? "arrow-down" : "plain-3"} />
        </span>
        <span className={s.lines}>
          <span>
            {signed ? (kind === "agent" ? "Agent approval for" : "Signed for") : verbs[kind]}{" "}
            {!refused && recipient}
          </span>
          <span className={refused ? s.error : "sub"}>
            {refused ? (
              detail
            ) : (
              <>
                <span className="mono-note">{shorten(id)}</span> · {timeOfDay(at)}
              </>
            )}
          </span>
        </span>
        <span className={s.price}>
          {received ? "+" : refused ? "" : "−"}
          {formatAmount(amount)} {asset}
        </span>
        {!compact && (
          <span className={s.details}>
            <Chip tone={refused ? "locked" : "present"} icon={refused ? "close" : "check"}>
              {status}
            </Chip>
            <Icon name="alt-arrow-right" />
          </span>
        )}
      </button>
      {open && (
        <Dialog label="Activity details" onClose={() => setOpen(false)} className={s.detail}>
          <div className={s.title}>
            <p className="sub">
              {kind[0].toUpperCase() + kind.slice(1)} ·{" "}
              {new Date(at).toLocaleDateString("en-GB", { dateStyle: "medium" })}, {timeOfDay(at)}
            </p>
            <h1>
              {formatAmount(amount)} {asset} {received ? "from" : "to"} {recipient}
            </h1>
            <div>
              <Chip
                icon={signed ? "shield-check" : "test-tube"}
                tone={refused ? "locked" : "present"}
              >
                {signed
                  ? "ML-DSA-44 verified"
                  : replay
                    ? `Local · ${status}`
                    : refused
                      ? "Mock refusal"
                      : "Mock activity"}
              </Chip>
            </div>
          </div>
          <div>
            <DetailRow label={received ? "From" : "To"}>{party}</DetailRow>
            {contact && (
              <DetailRow label="Contact">
                <code>{shorten(contact.address)}</code>
              </DetailRow>
            )}
            <DetailRow label="Account">{replay ? "Local wallet" : "Mock wallet"}</DetailRow>
            {signed && account && (
              <DetailRow label="Signer">
                <code>{shorten(account.credentialId)}</code>
              </DetailRow>
            )}
            <DetailRow label={signed ? "Receipt ID" : "Activity ID"}>
              <code>{id}</code>
            </DetailRow>
            <DetailRow label="Result">{detail}</DetailRow>
            <DetailRow label="Network">No submission</DetailRow>
          </div>
          <div className={s.footer}>
            {signed && <ReceiptLink id={id} />}
            <Button variant="primary" onClick={() => setOpen(false)}>
              Done
            </Button>
          </div>
        </Dialog>
      )}
    </>
  );
}

function RoundAction({
  icon,
  label,
  onClick,
}: {
  icon: string;
  label: string;
  onClick: () => void;
}) {
  return (
    <button className={s.round} type="button" onClick={onClick}>
      <span>
        <Icon name={icon} size="lg" />
      </span>
      {label}
    </button>
  );
}

function MobilePresence() {
  const { present, latest, unlock, mode, vault, go } = useApp();
  const now = useClock();
  const beat = latest["chain.heartbeat"];
  const replay = mode === "replay";
  const until = replay ? vault?.unlockedUntil : beat && beat.lastAt + beat.windowSeconds * 1000;
  const left = until && Math.min(90, Math.max(0, Math.ceil((until - now) / 1000)));
  const alert = latest["alertness.state"]?.state;
  if (replay && vault?.account?.rules.includes("frozen")) {
    return (
      <button className={s.pill} type="button" onClick={() => go("security")} data-present={false}>
        <Icon name="lock-keyhole-minimalistic" size="sm" />
        <span>Spending frozen</span>
        <span>Security</span>
        <Icon name="shield-keyhole" size="sm" />
      </button>
    );
  }
  return (
    <button className={s.pill} type="button" onClick={unlock} data-present={present}>
      <Icon name={present ? "check-circle" : "lock-keyhole-minimalistic"} size="sm" />
      <span aria-live="polite">
        {replay
          ? present
            ? "Vault unlocked"
            : "Vault locked"
          : present
            ? "Present · spending unlocked"
            : alert && alert !== "awake"
              ? `${alert} · spending locked`
              : "Spending locked"}
      </span>
      <span>{present ? (left ? `${left} s` : "Manage") : "Unlock"}</span>
      <Icon name="heart-pulse" size="sm" />
    </button>
  );
}

export function Wallet() {
  const { account, present, go, unlock, vault } = useApp();
  const [modal, setModal] = useState<"receive" | "limits">();
  const [tab, setTab] = useState<"Assets" | "Activity">("Assets");
  if (!account) return <MissingAccount />;
  const replay = account.mode === "replay";
  const { balances, history } = account;
  const frozen = replay && account.rules.includes("frozen");
  const close = () => setModal(undefined);
  const amount = formatAmount(balances.XLM ?? "0");
  return (
    <div className={s.wallet}>
      <div className={s.top}>
        <div className={s.hero}>
          <div className={`flex-line ${s.intro}`}>
            {replay ? "Local vault" : "Mock account"}{" "}
            <Chip icon="wallet">{shorten(account.credentialId)}</Chip>
            <span className="tag quantum">
              <Icon name="atom" size="sm" />
              {replay ? "ML-DSA-44" : "ML-DSA simulation"}
            </span>
          </div>
          <div className={s.balance}>
            <span data-long={amount.length > 8}>{amount}</span> XLM
          </div>
          <p className={s.note}>{replay ? "Local" : "Testnet"} · simulated balance</p>
          {vault?.testnet && (
            <Button className="network-mobile" icon="global" onClick={() => go("testnet")}>
              Open Stellar testnet
            </Button>
          )}
          <div className={s.actions}>
            <RoundAction icon="plain-3" label="Send" onClick={() => go("send")} />
            {replay ? (
              <RoundAction icon="lock-keyhole-minimalistic" label="Vault" onClick={unlock} />
            ) : (
              <RoundAction icon="arrow-down" label="Receive" onClick={() => setModal("receive")} />
            )}
            <RoundAction icon="cpu-bolt" label="Agent" onClick={() => go("agents")} />
            <RoundAction icon="history" label="History" onClick={() => go("history")} />
            <RoundAction icon="shield-keyhole" label="Limits" onClick={() => setModal("limits")} />
          </div>
        </div>
        <GlassPanel className={s.presence}>
          <Heading
            eyebrow={replay ? "Local signing" : "Presence"}
            title={frozen ? "Spending frozen" : present ? "Spending unlocked" : "Spending locked"}
          />
          {frozen ? (
            <Button icon="shield-keyhole" onClick={() => go("security")}>
              Manage in Security
            </Button>
          ) : replay && !present ? (
            <Button icon="fingerprint" onClick={unlock}>
              Unlock with EEG
            </Button>
          ) : (
            <HeartbeatPulse />
          )}
        </GlassPanel>
        <MobilePresence />
      </div>
      <div className={s.sheet} data-tab={tab}>
        <div className={s.tabs}>
          {(["Assets", "Activity"] as const).map((value) => (
            <button
              key={value}
              type="button"
              aria-pressed={value === tab}
              onClick={() => setTab(value)}
            >
              {value}
            </button>
          ))}
        </div>
        <GlassPanel className={s.assets}>
          <Heading eyebrow="Holdings" title="Assets" />
          {Object.keys(balances).length ? (
            (["XLM", "USDC"] as const).map(
              (asset) =>
                balances[asset] && (
                  <div className={s.asset} key={asset}>
                    <TokenAvatar asset={asset} />
                    <div className={s.lines}>
                      <h3>{asset === "XLM" ? "Stellar Lumens" : "USD Coin"}</h3>
                      <span className="sub">
                        {asset} · {replay ? "simulated" : asset === "XLM" ? "native" : "Circle"}
                      </span>
                    </div>
                    <h3>
                      {formatAmount(balances[asset])} <span>{asset}</span>
                    </h3>
                  </div>
                ),
            )
          ) : replay ? (
            <EmptyState title="No assets yet">Local balances appear here.</EmptyState>
          ) : (
            <EmptyState
              title="No assets yet"
              action={
                <Button variant="ghost" icon="arrow-down" onClick={() => setModal("receive")}>
                  Receive XLM
                </Button>
              }
            >
              This mock wallet is empty.
            </EmptyState>
          )}
        </GlassPanel>
        <GlassPanel className={s.activity}>
          <Heading eyebrow={replay ? "Local wallet" : "Mock wallet"} title="Recent activity" />
          <div className={s.stack}>
            {history.length ? (
              history.slice(0, 3).map((entry) => <TxRow key={entry.id} entry={entry} compact />)
            ) : (
              <EmptyState title="No activity yet">Your payments will appear here.</EmptyState>
            )}
          </div>
          <Button className={s.more} onClick={() => go("history")}>
            View history
          </Button>
        </GlassPanel>
        <GlassPanel className={s.guardrails}>
          <Heading eyebrow="Guardrails" title="Limits" />
          <Limits account={account} />
          {vault?.testnet && (
            <Button icon="global" onClick={() => go("testnet")}>
              Open Stellar testnet
            </Button>
          )}
        </GlassPanel>
      </div>
      {modal === "receive" && <Receive onClose={close} />}
      {modal === "limits" && (
        <Dialog label="Limits" onClose={close}>
          <h2>Limits</h2>
          <Limits account={account} />
          <Button onClick={close}>Done</Button>
        </Dialog>
      )}
    </div>
  );
}

const filters = ["all", "sent", "received", "agent", "refused"] as const;
export function ActivityHistory() {
  const { account, go, vault } = useApp();
  const [filter, setFilter] = useState<(typeof filters)[number]>("all");
  if (!account) return <MissingAccount />;
  const entries = account.history.filter((item) => filter === "all" || item.kind === filter);
  const byDay = new Map<string, Activity[]>();
  for (const item of entries) {
    const key = new Date(item.at).toDateString();
    const items = byDay.get(key) ?? [];
    items.push(item);
    byDay.set(key, items);
  }
  return (
    <div className={s.history}>
      {vault?.testnet && (
        <Button icon="global" onClick={() => go("testnet")}>
          Testnet activity
        </Button>
      )}
      <div className={s.filters}>
        {filters.map((label) => (
          <button
            key={label}
            type="button"
            aria-pressed={filter === label}
            onClick={() => setFilter(label)}
          >
            {label[0].toUpperCase() + label.slice(1)}
          </button>
        ))}
      </div>
      <GlassPanel>
        {entries.length ? (
          Array.from(byDay, ([date, items]) => (
            <section key={date} className={s.day}>
              <h2 className="sub">{date === new Date().toDateString() ? "Today" : date}</h2>
              {items.map((entry) => (
                <TxRow key={entry.id} entry={entry} />
              ))}
            </section>
          ))
        ) : (
          <EmptyState title="No activity yet">No payments in this group.</EmptyState>
        )}
      </GlassPanel>
      <div>
        <Button icon="arrow-left" variant="ghost" onClick={() => go("wallet")}>
          Wallet
        </Button>
      </div>
    </div>
  );
}
export { Agents } from "./Agents";
export { Send } from "./Send";

"use client";
import { useEffect, useRef, useState } from "react";
import { pitchDeck } from "@/app/site/links";
import { Button, Chip, GlassPanel, Icon, Logo, useClock } from "@/components/ui";
import { decimal } from "@/lib/amount";
import { type AccountPlan, planAccount, type Receipt, Testnet } from "@/lib/browser/chain";
import { clearAllHistory, clearHistory } from "@/lib/browser/history";
import { mirror } from "@/lib/browser/mirror";
import { openVault, type Vault } from "@/lib/browser/vault";
import { Access } from "./Access";
import { Agents, Backup, Evidence, Lab, Transparency } from "./Controls";
import {
  type Account,
  type Active,
  Activity,
  Copy,
  explain,
  Modal,
  type Problem,
  type Run,
  short,
  Tx,
  useLedger,
  type View,
  views,
} from "./shared";
import { Create, Receive, Send } from "./Transfers";
import "./wallet.css";

const tour = [
  [
    "Enrollment",
    "Select a HEROIC participant. Visit 2 creates an encrypted enrollment and a random ML-DSA signer in this browser.",
  ],
  [
    "Return visit",
    "Unlock with a later recording of the same participant. Noha checks a second reading before signing.",
  ],
  [
    "Create and fund",
    "Create one Guarded account. Friendbot funds its fee payer, which deposits 10 test XLM into the new C address.",
  ],
  [
    "Receive",
    "Scan the QR code or copy the contract address. Testnet transfers from other wallets appear automatically.",
  ],
  [
    "Send",
    "Choose a different G or C address and review the amount. A confirmed heartbeat opens a 90-second window for the signed payment.",
  ],
  [
    "History",
    "Follow the transaction links to Stellar Expert. Compare the account balance with the native XLM contract.",
  ],
  [
    "Security",
    "Export an encrypted backup and save its recovery code separately. Sign out and unlock again to return to the same account.",
  ],
  [
    "Agent guardrails",
    "Try a delegated payment within the on-chain limit. Revoke the agent to disable its authority permanently.",
  ],
  [
    "Attack Lab",
    "Run a control. A FAILED transaction with a ledger number shows that Stellar refused the authorization.",
  ],
  [
    "Transparency",
    "Inspect the public features, wake source, verifier and signer commitment. Public replay does not establish physical presence.",
  ],
  [
    "Your testnet wallet",
    "This guide does not send transactions. Continue in the wallet to try each step with your own testnet receipts.",
  ],
];

function Judge({ close, session }: { close: () => void; session?: Active }) {
  const [step, show] = useState(0);
  const account = session?.data;
  return (
    <Modal title="Judge Mode" close={close}>
      <small>
        Step {step + 1} of {tour.length} · Replayed EEG
      </small>
      <h2>{tour[step][0]}</h2>
      <p>{tour[step][1]}</p>
      {account?.deployed && (
        <p>
          Account {short(account.plan.wallet)} · {account.receipts.length} local receipts ·{" "}
          {Object.keys(account.attempts).length}/10 controls
        </p>
      )}
      <div className="actions">
        {step > 0 && <Button onClick={() => show(step - 1)}>Back</Button>}
        <Button
          variant="primary"
          onClick={() => (step + 1 === tour.length ? close() : show(step + 1))}
        >
          {step + 1 === tour.length ? "Finish tour" : "Next"}
        </Button>
      </div>
    </Modal>
  );
}

type DashboardProps = {
  session: Active;
  run: Run;
  progress: (s: string) => void;
  reset: () => void;
  announce: (r: Receipt) => void;
  clear: () => void;
};
function Dashboard({ session, run, progress, reset, announce, clear }: DashboardProps) {
  const [refresh, reload] = useState(0);
  const [view, set] = useState<View>(() => {
    const target = new URLSearchParams(location.search).get("view");
    return session.data?.deployed && target && Object.hasOwn(views, target)
      ? (target as View)
      : "wallet";
  });
  const { history, guard, warning, gone } = useLedger(session, refresh);
  const now = useClock();
  const account = session.data;
  const plan = account?.plan;
  function go(next: View) {
    set(next);
    clear();
    window.scrollTo(0, 0);
  }
  function network(plan: AccountPlan) {
    return new Testnet(
      plan,
      session,
      async (receipt) => {
        const current = session.data;
        if (!current) throw Error("Unlock to view the confirmed transaction.");
        await session.save({ ...current, plan, receipts: [...current.receipts, receipt] });
        announce(receipt);
        reload((n) => n + 1);
      },
      progress,
    );
  }
  async function create(amount: bigint) {
    if (!session.data)
      await session.save({
        plan: planAccount(session, amount),
        receipts: [],
        deployed: false,
        attempts: {},
      });
    const saved = session.data;
    if (!saved) throw Error("Unable to save the account plan.");
    const net = network(saved.plan);
    if (saved.deployed && !(await net.present())) {
      // A testnet reset erased the ledger that these receipts and this history describe.
      await clearHistory(saved.plan.wallet);
      await session.save({ ...saved, deployed: false, receipts: [], attempts: {} });
    }
    await net.create();
    if (!session.data) throw Error("Unlock to finish setup.");
    await session.save({ ...session.data, plan: saved.plan, deployed: true });
    set("wallet");
    await net.fund();
  }
  const net = plan && network(plan);
  const ready = plan && net && account?.deployed && !gone;
  const shown = ready || view === "security" ? view : "wallet";
  const balance = history?.balance;
  const seconds = guard?.heartbeat ? Math.max(0, Math.ceil(guard.heartbeat + 90 - now / 1000)) : 0;
  function screen() {
    if (view === "security")
      return (
        <div className="columns security">
          <Evidence session={session} plan={plan} />
          <Backup session={session} run={run} reset={reset} />
        </div>
      );
    if (!plan || !net || !ready) return <Create session={session} run={run} create={create} />;
    switch (view) {
      case "receive":
        return (
          <Receive
            wallet={plan.wallet}
            fund={() =>
              run("Checking the helper balance", async () => {
                await net.fund();
              })
            }
          />
        );
      case "send":
        return <Send session={session} run={run} net={net} balance={balance} go={go} />;
      case "agents":
        return <Agents plan={plan} net={net} run={run} guard={guard} />;
      case "attacks":
        return <Lab session={session} net={net} run={run} />;
      case "transparency":
        return <Transparency session={session} plan={plan} />;
      case "history":
        return (
          <GlassPanel className="history">
            <h2>Account activity</h2>
            {history ? <Activity entries={history.entries} /> : <p>Reading Stellar events…</p>}
          </GlassPanel>
        );
      case "wallet":
        return (
          <>
            <div className="columns hero-row">
              <GlassPanel className="balance">
                <h2>Available balance</h2>
                <div className="amount">
                  <span data-testid="balance">
                    {balance === undefined ? "…" : decimal(balance)}
                  </span>{" "}
                  <small>XLM</small>
                </div>
                <a
                  target="_blank"
                  rel="noreferrer"
                  href={`https://stellar.expert/explorer/testnet/contract/${plan.wallet}`}
                >
                  <code data-testid="wallet-address">{plan.wallet}</code>
                </a>
                <div className="actions">
                  <Button variant="primary" icon="plain-3" onClick={() => go("send")}>
                    Send
                  </Button>
                  <Button icon="arrow-down" onClick={() => go("receive")}>
                    Receive
                  </Button>
                  <Copy value={plan.wallet} />
                </div>
              </GlassPanel>
              <GlassPanel className="presence">
                <div className="between">
                  <h2>Presence</h2>
                  <Chip icon="heart-pulse" tone="present">
                    Awake · Replay
                  </Chip>
                </div>
                <h3>
                  Participant {session.person} · Visit {session.visit}
                </h3>
                <p>
                  {session.wakeSource}. Each payment rechecks your recording and renews the on-chain
                  heartbeat.
                </p>
                <small>
                  {!guard
                    ? "Checking ledger…"
                    : seconds
                      ? `Heartbeat · ${seconds}s left`
                      : "No active heartbeat"}
                </small>
                <Button
                  icon="pulse"
                  onClick={() =>
                    run("Renewing presence", async () => {
                      await net.heartbeat();
                    })
                  }
                >
                  Renew heartbeat
                </Button>
              </GlassPanel>
            </div>
            <GlassPanel className="recent">
              <div className="between">
                <h2>Recent activity</h2>
                <Button variant="ghost" onClick={() => go("history")}>
                  See all
                </Button>
              </div>
              {history ? (
                <Activity entries={history.entries.slice(0, 5)} />
              ) : (
                <p>Loading transactions…</p>
              )}
            </GlassPanel>
          </>
        );
    }
  }
  return (
    <section className="dashboard">
      <nav aria-label="Account">
        {(Object.keys(views) as View[])
          .filter((k) => ready || k === "security" || k === "wallet")
          .map((k) => (
            <button
              type="button"
              key={k}
              aria-current={shown === k ? "page" : undefined}
              onClick={() => go(k)}
            >
              <Icon name={views[k][1]} />
              {views[k][0]}
            </button>
          ))}
      </nav>
      <div className="screen">
        <div className="between">
          <h1>{views[shown][0]}</h1>
          {ready && (
            <div className="actions">
              <small>
                {history?.catchingUp
                  ? "Loading older history…"
                  : history
                    ? `Ledger ${history.ledger}`
                    : "Connecting…"}
              </small>
              <Button
                variant="ghost"
                icon="restart"
                aria-label="Refresh ledger"
                onClick={() => reload((n) => n + 1)}
              />
            </div>
          )}
        </div>
        {warning && <p role="alert">{warning}</p>}
        {screen()}
      </div>
    </section>
  );
}

export default function BrowserWallet() {
  const [vault, load] = useState<Vault<Account>>();
  const [session, active] = useState<Active>();
  const [modal, show] = useState<"reset" | "judge" | "video">();
  const [error, fail] = useState<Omit<Problem, "retry"> & { again?: () => void }>();
  const [busy, progress] = useState("");
  const [receipt, announce] = useState<Receipt>();
  const running = useRef(false);
  const [fatal, halt] = useState("");
  useEffect(() => {
    let current = true;
    if (location.hash === "#demo-video") show("video");
    const network = new URLSearchParams(location.search).get("network");
    if (network && network !== "testnet") {
      halt("Only Stellar testnet is supported. Remove the network override to continue.");
      return;
    }
    openVault<Account>(mirror)
      .then((v) => {
        if (current) load(v);
      })
      .catch((e) => halt(explain(e).message));
    return () => {
      current = false;
    };
  }, []);
  useEffect(() => {
    const exit = () => {
      session?.lock();
      active(undefined);
    };
    window.addEventListener("pagehide", exit);
    return () => window.removeEventListener("pagehide", exit);
  }, [session]);
  function clear() {
    fail(undefined);
    announce(undefined);
  }
  function signOut() {
    session?.lock();
    active(undefined);
    clear();
  }
  const run: Run = (label, action) => {
    if (running.current) return;
    running.current = true;
    progress(label);
    clear();
    Promise.resolve()
      .then(action)
      .catch((e) => {
        const { message, code, retry } = explain(e);
        fail({ message, code, again: retry ? () => run(label, action) : undefined });
      })
      .finally(() => {
        running.current = false;
        progress("");
      });
  };
  const reset = () => show("reset");
  return (
    <div className="browser-wallet">
      <div className="frame">
        <header className="mast">
          <Logo />
          <div className="source">
            <Chip tone="info" icon="global">
              Stellar testnet
            </Chip>
            <span>Replayed EEG · public dataset</span>
          </div>
          <div className="actions">
            <Button icon="play" onClick={() => show("judge")}>
              Judge Mode
            </Button>
            {session && (
              <Button variant="ghost" disabled={!!busy} onClick={signOut}>
                Sign out
              </Button>
            )}
          </div>
        </header>
        <main>
          <div className="notices" aria-live="polite">
            {busy ? (
              <p role="status">
                <Icon name="stopwatch" />
                {busy}
              </p>
            ) : error ? (
              <p role="alert">
                <span>
                  {error.message}
                  {error.code && <small data-testid="error-code">{error.code}</small>}
                </span>
                {error.again && <Button onClick={error.again}>Try again</Button>}
                <Button variant="ghost" aria-label="Dismiss" icon="close" onClick={clear} />
              </p>
            ) : receipt ? (
              <p role="status" data-testid="last-receipt">
                {receipt.label} · {receipt.status} <Tx hash={receipt.hash} />
                <Button variant="ghost" aria-label="Dismiss" icon="close" onClick={clear} />
              </p>
            ) : null}
          </div>
          <fieldset disabled={!!busy}>
            {fatal ? (
              <GlassPanel>
                <p role="alert">{fatal}</p>
                <a href="/?view=wallet">Open testnet</a>
              </GlassPanel>
            ) : !vault ? (
              <p role="status">Opening local vault…</p>
            ) : session ? (
              <Dashboard
                session={session}
                run={run}
                progress={progress}
                reset={reset}
                clear={() => fail(undefined)}
                announce={announce}
              />
            ) : (
              <Access vault={vault} onUnlock={active} reset={reset} run={run} />
            )}
          </fieldset>
        </main>
        <footer>
          <span>Test funds only · Unaudited</span>
          <a href={pitchDeck} target="_blank" rel="noreferrer">
            Pitch deck ↗
          </a>
          <a href="/site/about#credits">Credits</a>
          <a href="/site">About Noha</a>
        </footer>
      </div>
      {modal === "judge" && <Judge close={() => show(undefined)} session={session} />}
      {modal === "video" && (
        <Modal title="Demo video" close={() => show(undefined)}>
          <p id="demo-video">Coming soon</p>
        </Modal>
      )}
      {modal === "reset" && vault && (
        <Modal title="Reset demo data?" close={() => show(undefined)}>
          <p>
            This erases the vault, device key, cached history and local mirror. The public account
            stays on testnet. Without a backup and recovery code, you lose access.
          </p>
          <div className="actions">
            <Button onClick={() => show(undefined)}>Cancel</Button>
            <Button
              variant="danger"
              onClick={() => {
                show(undefined);
                run("Resetting local data", async () => {
                  signOut();
                  await vault.reset();
                  await clearAllHistory();
                  location.reload();
                });
              }}
            >
              Erase local data
            </Button>
          </div>
        </Modal>
      )}
    </div>
  );
}

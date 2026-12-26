/**
 * The browser wallet as one store: the encrypted vault, the smart account and Stellar testnet.
 * The landing page loads this file too, so signing code and the Stellar SDK load inside the methods.
 */
import {
  type Activity,
  closed,
  type NohaWallet,
  type Recording,
  type Scenario,
  type WalletState,
} from "../../noha/wallet";
import { stroops } from "../amount";
import type { AccountPlan, Receipt, Testnet } from "./chain";
import type { HistoryEntry } from "./history";
import { Failure, sleep, Vanished } from "./network";
import manifest from "./replay-manifest.json";
import type { Session, Vault } from "./vault";

export type Account = {
  plan: AccountPlan;
  deployed: boolean;
  receipts: Receipt[];
  attempts: WalletState["attempts"];
};
type Active = Session<Account>;
type Guard = Awaited<ReturnType<Testnet["state"]>>;
type Hooks = {
  matched?: () => void;
  /** testnet confirmed the heartbeat */
  alive?: () => void;
  progress?: (step: string) => void;
};

const recordings: Record<number, number[]> = manifest.visits;

export function explain(error: unknown): Failure {
  if (error instanceof Failure) return error;
  // Our own checks throw plain errors with a readable sentence. Anything else is unexpected.
  if (error instanceof Error && error.name === "Error")
    return new Failure(error.message, undefined, false);
  // Offline, or a newer release has replaced the files that this page was built with.
  if (error instanceof Error && error.name === "ChunkLoadError")
    return new Failure(
      "Part of this page did not load. Check your connection, then reload the page.",
      "CHUNK_LOAD_ERROR",
      false,
    );
  return new Failure(
    "Could not complete this step. Refresh the ledger before retrying.",
    String(error).slice(0, 160),
    false,
  );
}

/** What a transaction is called once it has happened, and when testnet refused it. */
const names: Record<string, [string, string] | undefined> = {
  "Create smart account": ["Account created", "Account setup"],
  "Friendbot deposit": ["Received", "Deposit"],
  "Send XLM": ["Sent", "Payment"],
};

function row({ id, hash, label, counterparty, createdAt, ledger, amount, status }: HistoryEntry) {
  const out = amount?.startsWith("-");
  const refused = status === "FAILED";
  return {
    id,
    hash,
    kind:
      names[label]?.[refused ? 1 : 0] ??
      label.replace(/^Attack Lab · /, "Attack: ").replaceAll("_", " "),
    counterparty,
    at: createdAt * 1000,
    ledger,
    amount: amount ? (out ? -stroops(amount.slice(1)) : stroops(amount)) : null,
    refused,
  } satisfies Activity;
}

function download(json: string) {
  const file = URL.createObjectURL(new Blob([json], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = file;
  link.download = "noha-testnet-backup.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(file), 30_000);
}

export class BrowserWallet implements NohaWallet {
  readonly participants = manifest.participants;
  readonly enrollVisit = 2;
  readonly replay = manifest.sha256;
  readonly mirrored = process.env.NEXT_PUBLIC_NOHA_DOCKER === "1";
  private state = closed;
  private listeners = new Set<() => void>();
  private opening?: Promise<void>;
  private vault?: Vault<Account>;
  private session?: Active;
  /** The step that runs. Closing the vault lets go of it: it can sign and save nothing more. */
  private step?: symbol;
  /** The newest poll. An older one that answers late is dropped. */
  private turn = 0;
  private failures = 0;
  private timer?: ReturnType<typeof setTimeout>;

  visits = (participant: number) => recordings[participant] ?? [];
  getState = () => this.state;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  private set(patch: Partial<WalletState>) {
    this.state = { ...this.state, ...patch };
    for (const listener of this.listeners) listener();
  }

  open() {
    this.opening ??= Promise.all([import("./vault"), import("./mirror")])
      .then(async ([{ openVault }, { mirror }]) => {
        this.vault = await openVault<Account>(mirror);
        this.set({ ready: true, enrolled: this.vault.person });
      })
      .catch((error) => this.set({ fatal: explain(error).message }));
    return this.opening;
  }

  /** One step at a time: two would compete for the helper's sequence number and the vault record. */
  private async run<T>(work: () => Promise<T>): Promise<T> {
    if (this.step)
      throw new Failure("Another step is still running. Wait for it to finish.", undefined, false);
    const step = Symbol();
    this.step = step;
    try {
      return await work();
    } catch (error) {
      throw explain(error);
    } finally {
      if (this.step === step) {
        this.step = undefined;
        this.set({ progress: "" });
      }
    }
  }

  private unsealed() {
    if (!this.vault) throw Error("The local vault is still opening. Try again.");
    return this.vault;
  }

  private active() {
    if (!this.session) throw Error("Unlock the wallet first.");
    return this.session;
  }

  /** Show what the open vault holds. Testnet's side of the account arrives with the next poll. */
  private show(patch: Partial<WalletState> = {}) {
    const { session } = this;
    if (!session) return;
    const { data } = session;
    const plan = data?.plan;
    const { agent } = this.state;
    this.set({
      enrolled: session.person,
      unlocked: true,
      visit: session.visit,
      day: session.day,
      commitment: session.commitment,
      planned: plan?.wallet ?? "",
      account: plan && data.deployed ? plan.wallet : null,
      verifier: plan?.verifier ?? "",
      payer: plan?.payer ?? "",
      attempts: data?.attempts ?? {},
      agent: plan
        ? {
            limit: BigInt(plan.agentLimit),
            until: plan.agentUntil * 1000,
            merchant: plan.merchant,
            spent: agent?.spent ?? null,
            revoked: agent?.revoked ?? false,
          }
        : null,
      ...patch,
    });
  }

  private rules(session: Active, guard: Guard) {
    const { agent, heartbeatUntil } = this.state;
    const until = guard.heartbeat ? (guard.heartbeat + 90) * 1000 : 0;
    return {
      // One RPC node can trail the receipt that already revoked the agent or renewed the heartbeat.
      agent: agent && {
        ...agent,
        spent: BigInt(guard.agentSpent),
        revoked: agent.revoked || guard.revoked,
      },
      heartbeatUntil: Math.max(until, heartbeatUntil ?? 0) || null,
      account: session.data?.plan.wallet ?? null,
      notice: "",
    };
  }

  private async network(session: Active, plan: AccountPlan, hooks: Hooks = {}) {
    const { Testnet } = await import("./chain");
    return new Testnet(
      plan,
      {
        seed: session.seed,
        publicKey: session.publicKey,
        sign: (digest) => {
          const signature = session.sign(digest);
          hooks.matched?.();
          return signature;
        },
      },
      async (receipt) => {
        const current = session.data;
        if (!current) throw Error("Unlock to view the confirmed transaction.");
        await session.save({ ...current, plan, receipts: [...current.receipts, receipt] });
        if (receipt.status !== "SUCCESS") return;
        // The receipt proves this much by itself, even while no read succeeds.
        const { agent } = this.state;
        if (receipt.label === "Revoke agent" && agent)
          this.set({ agent: { ...agent, revoked: true } });
        if (receipt.label !== "Heartbeat") return;
        this.set({ heartbeatUntil: (receipt.createdAt + 90) * 1000 });
        hooks.alive?.();
      },
      (step) => {
        // The vault has closed since. Nothing new leaves this browser.
        if (this.session !== session) throw Error("Unlock the wallet first.");
        this.set({ progress: step });
        hooks.progress?.(step);
      },
    );
  }

  /** The open session's own network, for steps that need a created account. */
  private async account(hooks?: Hooks) {
    const session = this.active();
    if (!session.data) throw Error("Create your account first.");
    return { session, net: await this.network(session, session.data.plan, hooks) };
  }

  /** Read the ledger now, and again while the vault stays open. */
  private async poll() {
    clearTimeout(this.timer);
    const turn = ++this.turn;
    const { session } = this;
    if (!session?.data?.deployed) return;
    const { plan, receipts } = session.data;
    const current = () => turn === this.turn && !!session.data;
    const [history, guard] = await Promise.allSettled([
      import("./history").then(({ readHistory }) =>
        // Erased while this loaded: a read now would bring its history back.
        current() ? readHistory(plan.wallet, receipts, plan.payer) : Promise.reject(),
      ),
      import("./chain").then(({ Testnet }) => new Testnet(plan, session, () => {}).state()),
    ]);
    if (!current()) return;
    const reset = guard.status === "rejected" && guard.reason instanceof Vanished;
    const failed = history.status === "rejected" || guard.status === "rejected";
    this.failures = failed ? this.failures + 1 : 0;
    this.set({
      delayed: failed && !reset,
      ...(history.status === "fulfilled" && {
        balance: history.value.balance,
        ledger: history.value.ledger,
        activity: history.value.entries.map(row),
        catchingUp: history.value.catchingUp,
      }),
      ...(guard.status === "fulfilled" && this.rules(session, guard.value)),
      ...(reset && { account: null, notice: guard.reason.message }),
    });
    const more = history.status === "fulfilled" && history.value.catchingUp;
    const pause = more && !failed ? 2000 : Math.min(10_000 * 2 ** this.failures, 60_000);
    this.timer = setTimeout(() => this.poll(), pause);
  }

  /**
   * The transaction is final. Its numbers get a few seconds to arrive, so that they land with the signal.
   * A slow read never holds up a settled step: old numbers are marked as such, and polling goes on.
   */
  private async settled({ ledger }: { ledger: number }) {
    const { session } = this;
    const late = AbortSignal.timeout(5000);
    const over = new Promise<void>((done) => late.addEventListener("abort", () => done()));
    do {
      await Promise.race([this.poll(), over]);
      if (this.session !== session || (this.state.ledger ?? 0) >= ledger) return;
      await Promise.race([sleep(900), over]);
    } while (!late.aborted);
    this.set({ delayed: true });
  }

  enroll = ({ participant }: Recording) =>
    this.run(async () => {
      const vault = this.unsealed();
      await vault.enroll(participant);
      this.set({ enrolled: vault.person });
    });

  unlock = ({ participant, visit }: Recording) =>
    this.run(async () => {
      const vault = this.unsealed();
      const { Mismatch } = await import("./replay");
      try {
        this.session = await vault.unlock(participant, visit);
      } catch (error) {
        if (error instanceof Mismatch) return "refused" as const;
        throw error;
      }
      this.show();
      void this.poll();
      return "opened" as const;
    });

  create = (limit: bigint, reached: (stage: "created") => void) =>
    this.run(async () => {
      const session = this.active();
      const { planAccount } = await import("./chain");
      if (!session.data) {
        await session.save({
          plan: planAccount(session, limit),
          receipts: [],
          deployed: false,
          attempts: {},
        });
        this.show();
      }
      const saved = session.data;
      if (!saved) throw Error("Unable to save the account plan.");
      const net = await this.network(session, saved.plan);
      if (saved.deployed && !(await net.present())) {
        // A testnet reset erased the ledger that these receipts and this history describe.
        const { clearHistory } = await import("./history");
        await clearHistory(saved.plan.wallet);
        await session.save({ ...saved, deployed: false, receipts: [], attempts: {} });
      }
      const made = await net.create();
      if (!session.data) throw Error("Unlock to finish setup.");
      await session.save({ ...session.data, plan: saved.plan, deployed: true });
      // After a testnet reset, nothing that was known about the account before still holds.
      this.set({ agent: null });
      this.show({ notice: "", balance: null, ledger: null, activity: [], heartbeatUntil: null });
      await this.settled(made ?? { ledger: 0 });
      reached("created");
      await this.settled(await net.fund());
    });

  send = (
    { to, amount }: { to: string; amount: bigint },
    reached: (stage: "matched" | "alive" | "signed") => void,
  ) =>
    this.run(async () => {
      const { net } = await this.account({
        matched: () => reached("matched"),
        alive: () => reached("alive"),
        progress: (step) => step === "Send XLM · waiting for a ledger" && reached("signed"),
      });
      const receipt = await net.send(to, amount);
      await this.settled(receipt);
      return receipt;
    });

  renewHeartbeat = (reached: (stage: "matched") => void) =>
    this.run(async () => {
      const { net } = await this.account({ matched: () => reached("matched") });
      const receipt = await net.heartbeat();
      void this.settled(receipt);
      return receipt;
    });

  payAsAgent = (amount: bigint, reached: (stage: "signed") => void) =>
    this.run(async () => {
      const { net } = await this.account({
        progress: (step) => step === "Agent payment · waiting for a ledger" && reached("signed"),
      });
      const receipt = await net.agentPay(amount);
      const { agent } = this.state;
      if (agent && agent.spent !== null)
        this.set({ agent: { ...agent, spent: agent.spent + amount } });
      await this.settled(receipt);
      return receipt;
    });

  revokeAgent = () =>
    this.run(async () => {
      const { net } = await this.account();
      const receipt = await net.revoke();
      await this.settled(receipt);
      return receipt;
    });

  fund = () =>
    this.run(async () => {
      const { net } = await this.account();
      const receipt = await net.fund();
      await this.settled(receipt);
      return receipt;
    });

  attack = (scenario: Scenario) =>
    this.run(async () => {
      const { session, net } = await this.account();
      const detail = await session.testAttack(scenario);
      const receipt = await net.attack(scenario);
      const saved = session.data;
      if (!saved || receipt.status !== "FAILED")
        throw Error("Check the transaction result in History.");
      await session.save({
        ...saved,
        attempts: { ...saved.attempts, [scenario]: { hash: receipt.hash, detail } },
      });
      this.show();
      void this.poll();
    });

  refresh = () => this.poll();

  exportBackup = () =>
    this.run(async () => {
      const { json, code } = await this.active().backup();
      download(json);
      return code;
    });

  restore = (file: File, code: string) =>
    this.run(async () => {
      const vault = this.unsealed();
      if (file.size > 2_000_000) throw Error("Choose your encrypted Noha JSON file.");
      await vault.restore(await file.text(), code.replace(/\s/g, ""));
      this.set({ enrolled: vault.person });
    });

  reset = () => {
    this.lock();
    return this.run(async () => {
      const vault = this.unsealed();
      const { clearAllHistory } = await import("./history-cache");
      await clearAllHistory();
      // Last: if anything before it fails, the vault is still there and this can run again.
      await vault.reset();
      this.set({ enrolled: null });
    });
  };

  lock = () => {
    clearTimeout(this.timer);
    this.turn++;
    this.failures = 0;
    if (!this.session) return;
    this.session.lock();
    this.session = undefined;
    this.step = undefined;
    this.set({ ...closed, ready: true, enrolled: this.vault?.person ?? null });
  };
}

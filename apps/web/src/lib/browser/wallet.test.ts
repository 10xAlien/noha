import "fake-indexeddb/auto";
import { readFileSync } from "node:fs";
import { Keypair } from "@stellar/stellar-sdk";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { FakeTestnet } from "../../../../../tests/fake-testnet";
import { stroops } from "../amount";
import { clearAllHistory } from "./history-cache";
import { openVault } from "./vault";
import { BrowserWallet } from "./wallet";

const replay = readFileSync(new URL("../../../public/evidence/replay-v1.json", import.meta.url));
const friend = Keypair.random().publicKey();
const limit = stroops("2.00");
let chain: FakeTestnet;
let saved: { json: string; name: string }[];
let opened: BrowserWallet[];
/** How long the wallet meant to wait before each poll that never runs here. */
let pauses: number[];
/** No time limit runs out by itself here. Aborting this ends every request that still hangs. */
let limits: AbortController;
/** Real milliseconds that a settled step gives its numbers, when a test wants that time to pass. */
let patience: number | undefined;

beforeEach(() => {
  chain = new FakeTestnet();
  chain.accounts.set(friend, 1n);
  saved = [];
  opened = [];
  pauses = [];
  limits = new AbortController();
  patience = undefined;
  // Never restored, so a poll that outlives its test cannot reach the real testnet.
  globalThis.fetch = async (input, init) =>
    String(input).endsWith("replay-v1.json") ? new Response(replay) : chain.fetch(input, init);
  // Skip real waiting. The pauses between background polls are longer, and those never fire here.
  // Retries add up to half of their pause at random, which would push the last one past that line.
  vi.spyOn(Math, "random").mockReturnValue(0);
  const wait = globalThis.setTimeout;
  vi.stubGlobal("setTimeout", (done: () => void, ms = 0) => {
    if (ms < 9000) return wait(done, 0);
    pauses.push(ms);
  });
  const timeout = AbortSignal.timeout.bind(AbortSignal);
  vi.spyOn(AbortSignal, "timeout").mockImplementation((ms) =>
    ms === 5000 && patience ? timeout(patience) : limits.signal,
  );
  const blobs: Blob[] = [];
  vi.spyOn(URL, "createObjectURL").mockImplementation((blob) => `blob:${blobs.push(blob as Blob)}`);
  vi.stubGlobal("document", {
    createElement: () => ({
      href: "",
      download: "",
      async click() {
        saved.push({
          json: await blobs[Number(this.href.slice(5)) - 1].text(),
          name: this.download,
        });
      },
    }),
  });
});
afterEach(async () => {
  for (const wallet of opened) wallet.lock();
  // A read that hangs would keep the history lock, and with it every later test.
  limits.abort();
  await (await openVault()).reset();
  await clearAllHistory();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function open() {
  const wallet = new BrowserWallet();
  opened.push(wallet);
  await wallet.open();
  return wallet;
}
async function enrolled() {
  const wallet = await open();
  await wallet.enroll({ participant: 5, visit: 2 });
  return wallet;
}
async function funded() {
  const wallet = await enrolled();
  await wallet.unlock({ participant: 5, visit: 4 });
  await wallet.create(limit, () => {});
  return wallet;
}

test("opens only for a later visit of the enrolled participant", async () => {
  expect(new BrowserWallet().getState()).toMatchObject({ ready: false, enrolled: null });
  const wallet = await open();
  expect(wallet.getState()).toMatchObject({ ready: true, enrolled: null, unlocked: false });
  await wallet.enroll({ participant: 5, visit: 2 });
  expect(wallet.getState()).toMatchObject({ enrolled: 5, unlocked: false });
  expect(await wallet.unlock({ participant: 2, visit: 4 })).toBe("refused");
  expect(wallet.getState().unlocked).toBe(false);
  expect(await wallet.unlock({ participant: 5, visit: 4 })).toBe("opened");
  expect(wallet.getState()).toMatchObject({ unlocked: true, visit: 4, account: null });
  expect(wallet.getState().commitment).toMatch(/^[0-9a-f]{64}$/);
  wallet.lock();
  expect(wallet.getState()).toMatchObject({ enrolled: 5, unlocked: false, commitment: "" });
  await expect(wallet.exportBackup()).rejects.toThrow("Unlock the wallet first.");
  for (const participant of wallet.participants)
    expect(wallet.visits(participant).length).toBeGreaterThan(0);
});

test("creates the account first and shows the deposit when it lands", async () => {
  const wallet = await enrolled();
  await wallet.unlock({ participant: 5, visit: 4 });
  let created: unknown;
  await wallet.create(limit, () => {
    const { account, balance, activity } = wallet.getState();
    created = { account, balance, kinds: activity.map(({ kind }) => kind) };
  });
  const { account, balance, activity, agent, planned, ledger } = wallet.getState();
  expect(created).toEqual({ account, balance: 0n, kinds: ["Account created"] });
  expect(account).toMatch(/^C[A-Z2-7]{55}$/);
  expect({ balance, planned, ledger }).toEqual({
    balance: stroops("10"),
    planned: account,
    ledger: chain.ledger,
  });
  expect(agent).toMatchObject({ limit, spent: 0n, revoked: false });
  expect(activity).toMatchObject([
    { kind: "Received", amount: stroops("10"), counterparty: agent?.merchant, refused: false },
    { kind: "Account created", amount: null },
  ]);
});

test("a payment reports each stage when it is true and settles before it resolves", async () => {
  const wallet = await funded();
  const stages: [string, boolean][] = [];
  const receipt = await wallet.send({ to: friend, amount: stroops("0.25") }, (stage) =>
    stages.push([stage, (wallet.getState().heartbeatUntil ?? 0) > 0]),
  );
  expect(stages.filter(([name], i) => stages.findIndex(([n]) => n === name) === i)).toEqual([
    ["matched", false],
    ["alive", true],
    ["signed", true],
  ]);
  const { balance, activity, progress } = wallet.getState();
  expect({ balance, progress }).toEqual({ balance: stroops("9.75"), progress: "" });
  expect(activity[0]).toMatchObject({
    kind: "Sent",
    hash: receipt.hash,
    amount: -stroops("0.25"),
    counterparty: friend,
  });
  expect(activity[1].kind).toBe("Heartbeat");
  await expect(wallet.send({ to: friend, amount: stroops("50") }, () => {})).rejects.toThrow(
    "Testnet simulation failed",
  );
  expect(wallet.getState().balance).toBe(stroops("9.75"));
});

test("a heartbeat that testnet refused is not one", async () => {
  const wallet = await funded();
  const contract = chain.contracts.get(wallet.getState().account as string);
  // The contract changes its mind between the simulation and the ledger.
  chain.intercept = (method) => {
    if (method === "getTransaction" && contract) contract.config = undefined;
    return undefined;
  };
  const stages: string[] = [];
  const payment = wallet.send({ to: friend, amount: 1n }, (stage) => stages.push(stage));
  await expect(payment).rejects.toMatchObject({
    code: "Heartbeat · INVOKE_HOST_FUNCTION_TRAPPED",
    retry: false,
  });
  expect(new Set(stages)).toEqual(new Set(["matched"]));
  expect(wallet.getState().heartbeatUntil).toBeNull();
});

test("a confirmed step does not wait for reads that hang", async () => {
  const wallet = await funded();
  const { balance } = wallet.getState();
  const last = chain.ledger;
  patience = 100;
  // Once the ledger has closed, testnet answers nothing but the confirmation itself.
  chain.intercept = (method) =>
    chain.ledger > last && method !== "getTransaction" ? "hang" : undefined;
  expect(await wallet.revokeAgent()).toMatchObject({ ledger: last + 1, status: "SUCCESS" });
  expect(wallet.getState()).toMatchObject({ delayed: true, balance, agent: { revoked: true } });

  chain.intercept = undefined;
  chain.deposit(friend, wallet.getState().account as string, stroops("1"));
  limits.abort();
  limits = new AbortController();
  await wallet.refresh();
  expect(wallet.getState()).toMatchObject({ delayed: false, balance: stroops("11") });
});

test("waits longer after each failure, also while older history is loading", async () => {
  const wallet = await funded();
  chain.ledger += 20_000;
  chain.intercept = () =>
    wallet.getState().catchingUp ? new Response("slow down", { status: 429 }) : undefined;
  await wallet.refresh();
  expect(wallet.getState().catchingUp).toBe(true);
  pauses = [];
  await vi.waitFor(() => expect(pauses).toEqual([20_000]), 10_000);
  await wallet.refresh();
  expect(pauses).toEqual([20_000, 40_000]);
});

test("closing the vault lets go of a running attack, which then sends nothing more", async () => {
  const wallet = await funded();
  let sent = 0;
  wallet.subscribe(() => {
    if (!wallet.getState().progress.startsWith("Waiting for presence")) return;
    sent = chain.sent.length;
    wallet.lock();
  });
  await expect(wallet.attack("stale_heartbeat")).rejects.toThrow();
  expect(sent).toBeGreaterThan(0);
  expect(wallet.getState()).toMatchObject({ unlocked: false, enrolled: 5, progress: "" });

  // The next session does not have to wait for an attack that is still on its way out.
  await wallet.unlock({ participant: 5, visit: 4 });
  const abandoned = expect(wallet.attack("impostor")).rejects.toThrow();
  wallet.lock();
  expect(await wallet.unlock({ participant: 5, visit: 5 })).toBe("opened");
  await abandoned;
  expect(chain.sent).toHaveLength(sent);
  expect(wallet.getState()).toMatchObject({ unlocked: true, visit: 5, attempts: {} });
  await wallet.send({ to: friend, amount: stroops("1") }, () => {});
  expect(wallet.getState().balance).toBe(stroops("9"));
});

test("a reset that fails leaves the vault where it was", async () => {
  const stale = await funded();
  const other = await open();
  await other.unlock({ participant: 5, visit: 4 });
  await other.attack("fee_payer");
  await expect(stale.reset()).rejects.toThrow("Wallet changed in another tab.");
  expect(stale.getState()).toMatchObject({ unlocked: false, enrolled: 5 });

  const access = indexedDB.open.bind(indexedDB);
  vi.spyOn(indexedDB, "open").mockImplementation((name, version) => {
    if (name.includes("history")) throw Error("The history is blocked.");
    return access(name, version);
  });
  await expect(other.reset()).rejects.toThrow("The history is blocked.");
  vi.mocked(indexedDB.open).mockRestore();
  expect(await other.unlock({ participant: 5, visit: 5 })).toBe("opened");
  await other.reset();
  expect(other.getState()).toMatchObject({ ready: true, enrolled: null });
});

test("renews the heartbeat for 90 seconds of ledger time", async () => {
  const wallet = await funded();
  await wallet.renewHeartbeat(() => {});
  const heartbeat = chain.contracts.get(wallet.getState().account as string)?.heartbeat as number;
  expect(wallet.getState().heartbeatUntil).toBe((heartbeat + 90) * 1000);
});

test("the agent pays only its merchant, inside its limit and until it is revoked", async () => {
  const wallet = await funded();
  const signed = vi.fn();
  await wallet.payAsAgent(stroops("0.5"), signed);
  expect(signed).toHaveBeenCalled();
  expect(wallet.getState()).toMatchObject({
    balance: stroops("9.5"),
    agent: { spent: stroops("0.5") },
  });
  await expect(wallet.payAsAgent(stroops("1.6"), signed)).rejects.toThrow("daily allowance");
  await wallet.revokeAgent();
  expect(wallet.getState().agent?.revoked).toBe(true);
  await expect(wallet.payAsAgent(1n, signed)).rejects.toThrow("no longer active");
});

test("testnet refuses all ten attacks, and none of them moves money", async () => {
  const wallet = await funded();
  const scenarios = [
    "impostor",
    "replay",
    "synthetic",
    "edited",
    "stolen_device",
    "helper_leak",
    "forged_signature",
    "signature_replay",
    "stale_heartbeat",
    "fee_payer",
  ] as const;
  for (const scenario of scenarios) await wallet.attack(scenario);
  await wallet.refresh();
  const { attempts, balance, activity } = wallet.getState();
  expect(Object.keys(attempts)).toEqual([...scenarios]);
  expect(balance).toBe(stroops("10"));
  for (const scenario of scenarios) {
    const row = activity.find(({ hash }) => hash === attempts[scenario]?.hash);
    expect(row).toMatchObject({ refused: true, amount: null });
    expect(row?.kind).toBe(`Attack: ${scenario.replaceAll("_", " ")}`);
  }
}, 20_000);

test("a refused transaction is not called what it would have been", async () => {
  const wallet = await funded();
  const contract = chain.contracts.get(wallet.getState().account as string);
  const config = contract?.config;
  // The heartbeat lands. The payment behind it does not.
  chain.intercept = (method) => {
    if (method === "getTransaction" && contract?.heartbeat) contract.config = undefined;
    return undefined;
  };
  await expect(wallet.send({ to: friend, amount: 1n }, () => {})).rejects.toThrow("refused");
  chain.intercept = undefined;
  if (contract) contract.config = config;
  await wallet.refresh();
  const [payment] = wallet.getState().activity;
  expect(payment).toMatchObject({ kind: "Payment", refused: true, amount: null });
});

test("a backup and its code bring the same account back after a reset", async () => {
  const wallet = await funded();
  const { account, commitment } = wallet.getState();
  const code = await wallet.exportBackup();
  await vi.waitFor(() => expect(saved).toHaveLength(1));
  const [{ json, name }] = saved;
  expect(name).toBe("noha-testnet-backup.json");
  expect(code).toMatch(/^[0-9a-f]{64}$/);
  expect(json).not.toContain(code);
  await wallet.reset();
  expect(wallet.getState()).toMatchObject({ ready: true, enrolled: null, account: null });
  const file = new File([json], name);
  await expect(wallet.restore(file, "0".repeat(64))).rejects.toThrow("Check the encrypted Noha");
  await expect(wallet.restore(new File(["x".repeat(2_000_001)], name), code)).rejects.toThrow(
    "Choose your encrypted Noha JSON file.",
  );
  await wallet.restore(file, code.replace(/(.{4})/g, "$1 ").toUpperCase());
  expect(wallet.getState().enrolled).toBe(5);
  await wallet.unlock({ participant: 5, visit: 5 });
  await wallet.refresh();
  expect(wallet.getState()).toMatchObject({ account, commitment, balance: stroops("10") });
});

test("runs one step at a time", async () => {
  const wallet = await funded();
  const first = wallet.fund();
  await expect(wallet.fund()).rejects.toMatchObject({
    message: "Another step is still running. Wait for it to finish.",
    retry: false,
  });
  await first;
  expect(wallet.getState().balance).toBe(stroops("20"));
});

test("a failed step keeps its message, code and whether to try again", async () => {
  const wallet = await enrolled();
  await wallet.unlock({ participant: 5, visit: 4 });
  chain.friendbot = false;
  await expect(wallet.create(limit, () => {})).rejects.toMatchObject({
    message: expect.stringContaining("Your account plan is saved."),
    code: "Friendbot · HTTP 503",
    retry: true,
  });
  expect(wallet.getState()).toMatchObject({
    planned: expect.stringMatching(/^C/),
    account: null,
    progress: "",
  });
  chain.friendbot = true;
  await wallet.create(limit, () => {});
  expect(wallet.getState().balance).toBe(stroops("10"));
});

test("an unanswered read keeps the last numbers and says that they may be old", async () => {
  const wallet = await funded();
  chain.intercept = (method) =>
    method.startsWith("/") ? undefined : new Response("upstream", { status: 503 });
  await wallet.refresh();
  expect(wallet.getState()).toMatchObject({ delayed: true, balance: stroops("10") });
  chain.intercept = undefined;
  chain.deposit(friend, wallet.getState().account as string, stroops("1"));
  await wallet.refresh();
  expect(wallet.getState()).toMatchObject({ delayed: false, balance: stroops("11") });
  expect(wallet.getState().activity[0]).toMatchObject({ kind: "Received", counterparty: friend });
});

test("a testnet reset closes the account, and setup resumes at the same address", async () => {
  const wallet = await funded();
  const { account } = wallet.getState();
  chain.reset();
  await wallet.refresh();
  expect(wallet.getState()).toMatchObject({
    account: null,
    planned: account,
    delayed: false,
    notice: expect.stringContaining("Stellar reset its testnet"),
  });
  await wallet.create(limit, () => {});
  expect(wallet.getState()).toMatchObject({ account, notice: "", balance: stroops("10") });
  expect(wallet.getState().activity.map(({ kind }) => kind)).toEqual([
    "Received",
    "Account created",
    "Upload noha guarded",
    "Deploy verifier",
    "Upload mldsa verifier",
  ]);
});

test("says why when this browser's vault cannot be read", async () => {
  vi.spyOn(indexedDB, "open").mockImplementation(() => {
    throw Error("Storage is blocked.");
  });
  const wallet = new BrowserWallet();
  await wallet.open();
  expect(wallet.getState()).toMatchObject({ ready: false, fatal: "Storage is blocked." });
  vi.mocked(indexedDB.open).mockRestore();
});

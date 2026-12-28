import { ml_dsa44 } from "@noble/post-quantum/ml-dsa.js";
import { xdr } from "@stellar/stellar-sdk";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { FakeTestnet, reply, restores } from "../../../../../tests/fake-testnet";
import { type Keys, planAccount, type Receipt, Testnet } from "./chain";

const pair = ml_dsa44.keygen(new Uint8Array(32).fill(7));
const keys: Keys = {
  seed: new Uint8Array(32).fill(9),
  publicKey: pair.publicKey,
  sign: (digest) =>
    ml_dsa44.sign(digest, pair.secretKey, { context: new TextEncoder().encode("noha:auth:v1") }),
};

function open(chain: FakeTestnet, plan = planAccount(keys)) {
  vi.stubGlobal("fetch", chain.fetch);
  const receipts: Receipt[] = [];
  const net = new Testnet(plan, keys, (receipt) => {
    receipts.push(receipt);
  });
  return { net, plan, receipts };
}

const now = () => Math.floor(Date.now() / 1000);
/** Fail every JSON-RPC method for its first `times` calls. Friendbot and files still answer. */
function fail(chain: FakeTestnet, fault: () => Response | Error | "hang", times = Infinity) {
  chain.intercept = (method, nth) => (method.startsWith("/") || nth > times ? undefined : fault());
}
const faults: [string, () => Response | Error | "hang"][] = [
  ["HTTP 429", () => new Response("slow down", { status: 429 })],
  ["HTTP 503", () => new Response("upstream", { status: 503 })],
  ["TIMEOUT", () => "hang"],
  ["UNREACHABLE", () => TypeError("fetch failed")],
  ["INVALID_RESPONSE", () => new Response("<html>gateway</html>")],
];

beforeEach(() => {
  // Skip real waiting. Retries and confirmation polls still run in order.
  const wait = globalThis.setTimeout;
  vi.stubGlobal("setTimeout", (done: () => void) => wait(done, 0));
  // Only a request that the fake testnet leaves hanging looks at its deadline.
  const expired = AbortSignal.abort(new DOMException("Timed out", "TimeoutError"));
  vi.spyOn(AbortSignal, "timeout").mockReturnValue(expired);
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

test("a new wallet restores archived contract code and pays the higher fee", async () => {
  // Testnet archived the verifier and both Wasm entries a week after deployment.
  const chain = new FakeTestnet({ archived: true });
  const { net, receipts } = open(chain);
  await net.create();
  await net.fund();
  expect(receipts.map(({ label, status }) => [label, status])).toEqual([
    ["Create smart account", "SUCCESS"],
    ["Friendbot deposit", "SUCCESS"],
  ]);
  const [create, deposit] = chain.sent;
  expect(restores(create).archived).toEqual([1]);
  expect(BigInt(create.fee)).toBeGreaterThan(chain.fees.archived);
  expect(restores(deposit).archived).toEqual([]);
  expect(BigInt(deposit.fee)).toBeLessThan(200_000n);
});

test.each([
  ["a changed resource price", xdr.TransactionResultResult.txSorobanInvalid()],
  ["a busy ledger", xdr.TransactionResultResult.txInsufficientFee()],
  ["a stale sequence number", xdr.TransactionResultResult.txBadSeq()],
  ["a device that slept past the deadline", xdr.TransactionResultResult.txTooLate()],
])("simulates again and retries once after %s", async (_, result) => {
  const chain = new FakeTestnet();
  const { net, receipts } = open(chain);
  chain.refuse = (nth) => (nth === 1 ? result : undefined);
  await net.create();
  expect(receipts).toHaveLength(1);
  expect(chain.count("sendTransaction")).toBe(2);
});

test("a refusal that persists stops after one retry and names the code", async () => {
  const chain = new FakeTestnet();
  const { net, receipts } = open(chain);
  chain.refuse = () => xdr.TransactionResultResult.txInsufficientFee();
  await expect(net.create()).rejects.toMatchObject({
    message: expect.stringContaining("No funds left your wallet."),
    code: "Create smart account · txINSUFFICIENT_FEE",
    retry: true,
  });
  expect(chain.count("sendTransaction")).toBe(2);
  expect(receipts).toEqual([]);
});

test("an absurd fee estimate is never signed", async () => {
  const chain = new FakeTestnet();
  chain.fees.live = 1_000_000_000n;
  const { net } = open(chain);
  await expect(net.create()).rejects.toThrow(/unusually high fee/);
  expect(chain.count("sendTransaction")).toBe(0);
});

test.each(faults)("waits out a passing %s from the RPC", async (_, fault) => {
  const chain = new FakeTestnet();
  const { net, receipts } = open(chain);
  fail(chain, fault, 2);
  await net.create();
  await net.fund();
  expect(receipts).toHaveLength(2);
  expect(chain.sent).toHaveLength(2);
});

test.each(faults)("explains a lasting %s and works once it ends", async (code, fault) => {
  const chain = new FakeTestnet();
  const { net, receipts } = open(chain);
  fail(chain, fault);
  await expect(net.create()).rejects.toMatchObject({
    message: expect.stringMatching(/^Stellar testnet is .+ No funds left your wallet\.$/),
    code: `Stellar RPC · ${code}`,
    retry: true,
  });
  expect(chain.count("sendTransaction")).toBe(0);
  chain.intercept = undefined;
  await net.create();
  expect(receipts).toHaveLength(1);
});

test("names Friendbot when it is down and resumes once it answers", async () => {
  const chain = new FakeTestnet();
  const { net, receipts } = open(chain);
  chain.friendbot = false;
  await expect(net.create()).rejects.toMatchObject({
    message: expect.stringContaining("Your account plan is saved."),
    code: "Friendbot · HTTP 503",
    retry: true,
  });
  chain.friendbot = true;
  await net.create();
  expect(receipts).toHaveLength(1);
});

test("signs nothing when the RPC serves another network", async () => {
  const chain = new FakeTestnet();
  const { net } = open(chain);
  chain.passphrase = "Public Global Stellar Network ; September 2015";
  await expect(net.create()).rejects.toMatchObject({
    code: `PASSPHRASE_MISMATCH · ${chain.passphrase}`,
  });
  expect(chain.count("/friendbot")).toBe(0);
  expect(chain.count("sendTransaction")).toBe(0);
});

test("waits for an RPC node that has not seen the helper account yet", async () => {
  const chain = new FakeTestnet();
  const { net } = open(chain);
  await net.create();
  const [[payer, sequence]] = chain.accounts;
  chain.accounts.delete(payer);
  const before = chain.count("getLedgerEntries");
  chain.intercept = (method, nth) => {
    if (method === "getLedgerEntries" && nth === before + 5) chain.accounts.set(payer, sequence);
    return undefined;
  };
  expect((await net.state()).revoked).toBe(false);
  chain.accounts.delete(payer);
  chain.intercept = undefined;
  await expect(net.state()).rejects.toMatchObject({ code: "Stellar RPC · ACCOUNT_NOT_FOUND" });
});

test.each([
  [
    "never arrived",
    (chain: FakeTestnet) => {
      chain.intercept = (method, nth) =>
        method === "sendTransaction" && nth === 1 ? TypeError("fetch failed") : undefined;
    },
  ],
  [
    "arrived without a reply",
    (chain: FakeTestnet) => {
      chain.lose = (nth) => nth === 1;
    },
  ],
])("a submission that %s is repeated as the same transaction", async (_, interfere) => {
  const chain = new FakeTestnet();
  const { net, receipts } = open(chain);
  interfere(chain);
  await net.create();
  expect(chain.count("sendTransaction")).toBe(2);
  expect(chain.sent).toHaveLength(1);
  expect(receipts).toHaveLength(1);
});

test("reports a full queue instead of waiting for a ledger", async () => {
  const chain = new FakeTestnet();
  const { net } = open(chain);
  chain.intercept = (method) =>
    method === "sendTransaction" ? reply({ status: "TRY_AGAIN_LATER" }) : undefined;
  await expect(net.create()).rejects.toMatchObject({
    code: "Create smart account · TRY_AGAIN_LATER",
    retry: true,
  });
  expect(chain.count("getTransaction")).toBe(0);
});

test("an unconfirmed transaction points to History and offers no blind retry", async () => {
  const chain = new FakeTestnet();
  const { net } = open(chain);
  chain.intercept = (method) =>
    method === "getTransaction" ? new Response("upstream", { status: 503 }) : undefined;
  await expect(net.create()).rejects.toMatchObject({
    message: expect.stringContaining("check History"),
    code: expect.stringMatching(/^PENDING · [0-9a-f]{64}$/),
    retry: false,
  });
});

test("two tabs take turns with one helper", async () => {
  const chain = new FakeTestnet();
  const { net, plan } = open(chain);
  await net.create();
  // Both tabs read the saved plan. A new one could name a later second for the agent's expiry.
  await Promise.all([net.fund(), open(chain, plan).net.fund()]);
  expect(chain.sent).toHaveLength(3);
  expect(chain.count("sendTransaction")).toBe(3);
});

test("a testnet reset is named, then setup rebuilds the same wallet", async () => {
  const chain = new FakeTestnet();
  const { net, plan, receipts } = open(chain);
  await net.create();
  chain.reset();
  const vanished = { code: "CONTRACT_NOT_FOUND", retry: false };
  await expect(net.state()).rejects.toMatchObject(vanished);
  await expect(net.heartbeat()).rejects.toMatchObject(vanished);
  expect(await net.present()).toBe(false);
  await net.create();
  expect(receipts.slice(1).map(({ label }) => label)).toEqual([
    "Upload mldsa_verifier",
    "Deploy verifier",
    "Upload noha_guarded",
    "Create smart account",
  ]);
  expect(chain.contracts.has(plan.wallet)).toBe(true);
  expect((await net.state()).revoked).toBe(false);
});

test("a plan that sat unused for a month gets a new agent expiry", async () => {
  const chain = new FakeTestnet();
  const { net } = open(chain, { ...planAccount(keys), agentUntil: now() - 60 });
  await net.create();
  expect((await net.state()).agentUntil).toBeGreaterThan(now() + 29 * 86400);
});

test("follows the ledger when a lost confirmation left an older plan", async () => {
  const chain = new FakeTestnet();
  const first = open(chain);
  await first.net.create();
  const { net, receipts } = open(chain, { ...first.plan, agentUntil: now() - 60 });
  await net.create();
  expect(receipts).toEqual([]);
  expect((await net.state()).agentUntil).toBe(first.plan.agentUntil);
});

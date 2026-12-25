import { ml_dsa44 } from "@noble/post-quantum/ml-dsa.js";
import { xdr } from "@stellar/stellar-sdk";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { FakeTestnet, restores } from "../../../../../tests/fake-testnet";
import { type Keys, planAccount, type Receipt, Testnet } from "./chain";

const pair = ml_dsa44.keygen(new Uint8Array(32).fill(7));
const keys: Keys = {
  seed: new Uint8Array(32).fill(9),
  publicKey: pair.publicKey,
  sign: (digest) =>
    ml_dsa44.sign(digest, pair.secretKey, { context: new TextEncoder().encode("noha:auth:v1") }),
};

function open(chain: FakeTestnet) {
  vi.stubGlobal("fetch", chain.fetch);
  const receipts: Receipt[] = [];
  const net = new Testnet(planAccount(keys), keys, (receipt) => {
    receipts.push(receipt);
  });
  return { net, receipts };
}

beforeEach(() => {
  // Skip real waiting. Retries and confirmation polls still run in order.
  const wait = globalThis.setTimeout;
  vi.stubGlobal("setTimeout", (done: () => void) => wait(done, 0));
});
afterEach(() => vi.unstubAllGlobals());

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
  await expect(net.create()).rejects.toThrow(/txINSUFFICIENT_FEE/);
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

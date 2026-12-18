import "fake-indexeddb/auto";
import { Address, Asset, Contract, Networks, nativeToScVal, rpc, xdr } from "@stellar/stellar-sdk";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import guarded from "../../../../../deployments/guarded.json";
import { clearAllHistory, clearHistory, explorer, readBalance, readHistory } from "./history";

const { wallet, payer } = guarded;
const token = new Contract(Asset.native().contractId(Networks.TESTNET));
const rpcServer = rpc.Server.prototype;
const other = guarded.keys.guardian;
const hash = "a".repeat(64);
const address = (id: string) => Address.fromString(id).toScVal();
const symbol = (name: string) => nativeToScVal(name, { type: "symbol" });
const receipt = {
  hash,
  ledger: 100,
  createdAt: 1234,
  label: "Payment",
  status: "SUCCESS" as const,
};

function event(id: string, from: string, to: string): rpc.Api.EventResponse {
  return {
    id,
    txHash: hash,
    ledger: 100,
    type: "contract",
    ledgerClosedAt: "2026-12-18T00:00:00Z",
    transactionIndex: 1,
    operationIndex: 0,
    contractId: token,
    topic: [symbol("transfer"), address(from), address(to)],
    value: nativeToScVal(1n, { type: "i128" }),
  };
}

function page(events: rpc.Api.EventResponse[], latestLedger = 101): rpc.Api.GetEventsResponse {
  return {
    events,
    latestLedger,
    oldestLedger: 1,
    latestLedgerCloseTime: "1234",
    oldestLedgerCloseTime: "1",
    cursor: "opaque-next-page",
  };
}

function mockLedger(latestLedger: number, oldestLedger = 1) {
  vi.spyOn(rpcServer, "getHealth").mockResolvedValue({
    latestLedger,
    oldestLedger,
    status: "healthy",
    ledgerRetentionWindow: latestLedger - oldestLedger + 1,
  });
  vi.spyOn(rpcServer, "getSACBalance").mockResolvedValue({
    latestLedger,
    balanceEntry: { amount: "9007199254740993", authorized: true, clawback: false },
  });
}

beforeEach(() => {
  vi.spyOn(rpcServer, "getNetwork").mockResolvedValue({
    passphrase: Networks.TESTNET,
    protocolVersion: "30",
  });
  mockLedger(101);
});

afterEach(async () => {
  vi.restoreAllMocks();
  await clearAllHistory();
});

test("incoming transfers use the XLM contract and account topics, not a sender filter", async () => {
  const read = vi
    .spyOn(rpcServer, "getEvents")
    .mockResolvedValue(
      page([
        event("00", other, wallet),
        { ...event("01", other, wallet), contractId: new Contract(wallet) },
        event("02", wallet, other),
        event("03", other, payer),
        { ...event("04", other, wallet), inSuccessfulContractCall: false },
      ]),
    );
  const { entries, balance } = await readHistory(wallet, [receipt], payer);
  const first = read.mock.calls[0][0].filters[0];
  expect(first.contractIds).toEqual([token.contractId()]);
  expect(first.topics).toContainEqual([
    symbol("transfer").toXdr("base64"),
    "*",
    address(wallet).toXdr("base64"),
    "**",
  ]);
  expect(balance).toEqual(9007199254740993n);
  expect(entries).toMatchObject([
    { id: "02", label: "Sent", amount: "-0.0000001", counterparty: other },
    { id: "00", label: "Received", amount: "0.0000001", counterparty: other },
  ]);
  expect(explorer(entries[0].hash)).toBe(`https://stellar.expert/explorer/testnet/tx/${hash}`);
  expect(() => explorer("../bad")).toThrow();
});

test("paginates without duplicating events, preserves cached payments past retention, then resets", async () => {
  const incoming = event("one", other, wallet);
  const read = vi
    .spyOn(rpcServer, "getEvents")
    .mockResolvedValueOnce(page(Array(250).fill(incoming)))
    .mockResolvedValueOnce(page([event("two", other, wallet)]));
  expect((await readHistory(wallet)).entries).toHaveLength(2);
  const next = read.mock.calls[1][0];
  expect(next.cursor).toBe("opaque-next-page");
  expect(next.startLedger).toBeUndefined();
  mockLedger(300, 200);
  read.mockResolvedValue(page([], 300));
  const result = await readHistory(wallet, [receipt]);
  expect(result.entries).toHaveLength(2);
  expect(read.mock.calls[2][0].startLedger).toBe(200);
  await clearHistory(wallet);
  expect((await readHistory(wallet)).entries).toHaveLength(0);
});

test("imports old history incrementally while polling the latest ledger first", async () => {
  mockLedger(10500);
  const read = vi.spyOn(rpcServer, "getEvents").mockResolvedValue(page([], 10501));
  expect((await readHistory(wallet)).catchingUp).toBe(true);
  mockLedger(10501);
  expect((await readHistory(wallet)).catchingUp).toBe(true);
  expect((await readHistory(wallet)).catchingUp).toBe(false);
  expect(read.mock.calls.map(([request]) => [request.startLedger, request.endLedger])).toEqual([
    [5501, 10501],
    [10501, 10502],
    [501, 5501],
    [1, 501],
  ]);
});

test("discovers missing payer transactions and labels failed attempts without debiting XLM", async () => {
  const tx = guarded.receipts.heartbeat;
  const fee = {
    ...event("fee", other, wallet),
    txHash: tx.hash,
    topic: [symbol("fee"), address(payer)],
  };
  vi.spyOn(rpcServer, "getEvents").mockResolvedValue(page([fee, { ...fee, id: "refund" }]));
  const get = vi.spyOn(rpcServer, "getTransaction");
  vi.mocked(rpcServer.getTransaction, { partial: true }).mockResolvedValue({
    ...tx,
    status: rpc.Api.GetTransactionStatus.SUCCESS,
    envelopeXdr: xdr.TransactionEnvelope.fromXdr(tx.envelope, "base64"),
  });
  const failed = { ...receipt, label: "Signature replay", status: "FAILED" as const };
  const result = await readHistory(wallet, [failed], payer);
  expect(get).toHaveBeenCalledOnce();
  expect(result.entries).toMatchObject([
    { label: "Heartbeat", hash: tx.hash, status: "SUCCESS" },
    { label: "Signature replay", hash, status: "FAILED" },
  ]);
  expect(result.entries.every((row) => row.amount === undefined)).toBe(true);
});

test("never substitutes a mainnet balance and rejects classic wallet identifiers", async () => {
  vi.spyOn(rpcServer, "getNetwork").mockResolvedValue({
    passphrase: Networks.PUBLIC,
    protocolVersion: "30",
  });
  await expect(readBalance(wallet)).rejects.toThrow("Only Stellar testnet");
  await expect(readBalance(payer)).rejects.toThrow("smart account");
});

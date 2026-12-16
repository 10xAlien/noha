import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { Account, Networks, Operation, type rpc, TransactionBuilder } from "@stellar/stellar-sdk";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { testnetJournal } from "./journal.mjs";

const payer = "GABAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEAQCAIBAEJXA";
const hash = "a9".repeat(32);
const sensitive = "fixture-private-value";
let dir: string;
let path: string;
const read = () => readFileSync(path, "utf8");

beforeEach(() => {
  dir = mkdtempSync(join(tmpdir(), "noha-journal-"));
  path = join(dir, "transactions.local.md");
});

afterEach(() => rmSync(dir, { recursive: true, force: true }));

function receipt(status: "SUCCESS" | "FAILED", txHash = hash) {
  return {
    status,
    txHash,
    ledger: 123,
    resultXdr: { feeCharged: 456n },
    extra: sensitive,
  } as unknown as rpc.Api.GetTransactionResponse;
}

test("an interrupted submission leaves its calculated hash and public payer on disk", () => {
  testnetJournal("replay", payer, path).prepared("heartbeat", hash);
  const first = read();
  expect(first).toContain(`| replay | heartbeat | ${payer} | PREPARED |`);
  expect(first).toContain(`[${hash}](https://stellar.expert/explorer/testnet/tx/${hash})`);
  expect(first).toMatch(/\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z/);
  expect(first).not.toContain("| SUCCESS |");

  const second = testnetJournal("deploy", payer, path);
  second.prepared("Upload verifier", hash);
  second.submitted("Upload verifier", hash, { hash, status: "PENDING" });
  second.confirmed("Upload verifier", hash, receipt("SUCCESS"));
  expect(read().startsWith(first)).toBe(true);
  expect(read().match(/# Stellar testnet transactions/g)).toHaveLength(1);
  expect(read()).toContain("| deploy | Upload verifier |");
  expect(read()).toContain("| PENDING |");
  expect(read()).toContain("| SUCCESS |");
  expect(read()).toContain("| 123 | 456 |");
  expect(read()).not.toContain(sensitive);
});

test("failed controls and unknown outcomes retain distinct public statuses", () => {
  const log = testnetJournal("synthetic", payer, path);
  log.confirmed("invalidSignature", hash, receipt("FAILED"));
  log.submitted("payment", hash, { hash, status: sensitive });
  expect(read()).toContain("| FAILED |");
  expect(read()).toContain("| UNCONFIRMED |");
  expect(read()).not.toContain(sensitive);
  const before = read();
  expect(() => log.prepared(sensitive, hash)).toThrow();
  expect(() => log.prepared("payment", sensitive)).toThrow();
  expect(() => testnetJournal("deploy", sensitive, path)).toThrow();
  expect(() => log.confirmed("payment", hash, receipt("SUCCESS", "b0".repeat(32)))).toThrow();
  expect(read()).toBe(before);
});

test("Friendbot request and hash survive interruption before confirmation", async () => {
  const log = testnetJournal("deploy", payer, path);
  await log.friendbot(
    async () => {
      expect(read()).toContain("| REQUESTED |");
      return Response.json({ hash, ledger: 123, fee_charged: "456", detail: sensitive });
    },
    async (id) => {
      expect(id).toBe(hash);
      expect(read()).toContain(`| HTTP 200 | [${hash}]`);
      return receipt("SUCCESS");
    },
  );
  expect(read()).toContain("| SUCCESS |");
  expect(read().match(/\| 123 \| 456 \|/g)).toHaveLength(2);
  expect(read()).not.toContain(sensitive);
});

test("Friendbot envelope fallback derives the testnet hash offline", async () => {
  const transaction = new TransactionBuilder(new Account(payer, "0"), {
    fee: "100",
    networkPassphrase: Networks.TESTNET,
  })
    .addOperation(Operation.manageData({ name: "fixture", value: "test" }))
    .setTimeout(30)
    .build();
  const expected = Buffer.from(transaction.hash()).toString("hex");
  const log = testnetJournal("synthetic", payer, path);
  await log.friendbot(
    async () => Response.json({ envelope_xdr: transaction.toEnvelope().toXdr("base64") }),
    async () => {
      throw Error(sensitive);
    },
  );
  expect(read()).toContain(expected);
  expect(read()).toContain("| UNCONFIRMED |");
  expect(read()).not.toContain(sensitive);
});

test("Friendbot missing fields and network failures expose no raw messages", async () => {
  const log = testnetJournal("replay", payer, path);
  const lookup = vi.fn();
  await log.friendbot(
    async () =>
      Response.json(
        { hash: sensitive, fee_charged: sensitive, ledger: sensitive },
        { status: 400 },
      ),
    lookup,
  );
  await log.friendbot(async () => new Response(sensitive), lookup);
  await expect(
    log.friendbot(async () => {
      throw Error(sensitive);
    }, lookup),
  ).rejects.toThrow("Friendbot request failed");
  expect(lookup).not.toHaveBeenCalled();
  expect(read()).toContain("| HTTP 400 | unavailable | unavailable | unavailable |");
  expect(read()).toContain("| HTTP 200 | unavailable |");
  expect(read()).toContain("| UNCONFIRMED |");
  expect(read()).not.toContain(sensitive);
});

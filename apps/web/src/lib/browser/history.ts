import {
  Address,
  Asset,
  Networks,
  nativeToScVal,
  rpc,
  StrKey,
  scValToNative,
  Transaction,
} from "@stellar/stellar-sdk";
import { decimal } from "../amount";
import type { Receipt } from "./chain";
import { cache, exclusive } from "./history-cache";
import { read } from "./network";

export { clearAllHistory, clearHistory } from "./history-cache";

export interface HistoryEntry extends Receipt {
  id: string;
  /** Signed decimal XLM. Absent for failed attempts and non-payment transactions. */
  amount?: string;
  counterparty?: string;
}

const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 12000 });
const token = Asset.native().contractId(Networks.TESTNET);
const txHash = /^[a-f0-9]{64}$/;
// The wallet asks again within seconds and holds a lock meanwhile, so one quick retry is enough.
const retry = <T>(fn: () => Promise<T>) => read(fn, 500);

export function explorer(hash: string) {
  if (!txHash.test(hash)) throw Error("Invalid transaction hash.");
  return `https://stellar.expert/explorer/testnet/tx/${hash}`;
}

async function balanceOf(wallet: string) {
  if (!StrKey.isValidContract(wallet)) throw Error("Expected a smart account.");
  const [network, result] = await Promise.all([
    retry(() => server.getNetwork()),
    retry(() => server.getSACBalance(wallet, Asset.native(), Networks.TESTNET)),
  ]);
  if (network.passphrase !== Networks.TESTNET) throw Error("Only Stellar testnet is supported.");
  return { balance: BigInt(result.balanceEntry?.amount ?? "0"), ledger: result.latestLedger };
}

export async function readBalance(wallet: string) {
  return (await balanceOf(wallet)).balance;
}

const symbol = (name: string) => nativeToScVal(name, { type: "symbol" }).toXdr("base64");
const address = (id: string) => Address.fromString(id).toScVal().toXdr("base64");

function filters(wallet: string, payer?: string): rpc.Api.EventFilter[] {
  const transfer = symbol("transfer");
  const id = address(wallet);
  const topics = [
    [transfer, id, "**"],
    [transfer, "*", id, "**"],
  ];
  // Every wallet has a dedicated fee payer. Its fee events discover transactions
  // that emit no transfer, including heartbeats and rejected authorizations.
  if (payer) topics.push([symbol("fee"), address(payer)]);
  return [{ type: "contract", contractIds: [token], topics }];
}

async function scan(filters: rpc.Api.EventFilter[], startLedger: number, last: number) {
  const limit = 250;
  const events: rpc.Api.EventResponse[] = [];
  if (startLedger > last) return events;
  let request: rpc.Api.GetEventsRequest = { filters, startLedger, endLedger: last + 1, limit };
  for (;;) {
    const page = await retry(() => server.getEvents(request));
    if (page.latestLedger < last) throw Error("Stellar RPC is catching up. Refresh again shortly.");
    for (const event of page.events) {
      if (event.ledger > last) return events;
      if (event.contractId?.contractId() === token && event.inSuccessfulContractCall !== false)
        events.push(event);
    }
    if (page.events.length < limit) return events;
    if (!page.cursor || page.cursor === request.cursor) throw Error("Invalid history cursor.");
    request = { filters, cursor: page.cursor, limit };
  }
}

function transfer(wallet: string, event: rpc.Api.EventResponse): HistoryEntry | undefined {
  const [name, from, to] = event.topic.map((topic) => scValToNative(topic));
  if (name !== "transfer" || (wallet !== from && wallet !== to) || from === to) return;
  const value = scValToNative(event.value);
  const amount = typeof value === "bigint" ? value : value?.amount;
  if (typeof amount !== "bigint" || amount <= 0n) return;
  const incoming = wallet === to;
  return {
    id: event.id,
    hash: event.txHash,
    ledger: event.ledger,
    createdAt: Date.parse(event.ledgerClosedAt) / 1000,
    status: "SUCCESS",
    amount: decimal(incoming ? amount : -amount),
    counterparty: incoming ? from : to,
    label: incoming ? "Received" : "Sent",
  };
}

// Reconstruct operations missing from the local journal after a lost response or
// an older backup restore. Never count a fee charged to the helper as wallet XLM.
async function transaction(wallet: string, hash: string): Promise<HistoryEntry | undefined> {
  const result = await retry(() => server.getTransaction(hash));
  if (result.status === "NOT_FOUND") throw Error("Waiting for transaction history.");
  const tx = new Transaction(result.envelopeXdr, Networks.TESTNET);
  const [op] = tx.operations;
  if (op?.type !== "invokeHostFunction") return;
  const receipt = {
    id: hash,
    hash,
    ledger: result.ledger,
    createdAt: Number(result.createdAt),
    status: result.status,
  };
  if (
    op.func.type === "hostFunctionTypeCreateContractV2" &&
    result.status === "SUCCESS" &&
    result.returnValue &&
    scValToNative(result.returnValue) === wallet
  )
    return { ...receipt, label: "Create smart account" };
  if (op.func.type !== "hostFunctionTypeInvokeContract") return;
  const call = op.func.invokeContract;
  const target = Address.fromScAddress(call.contractAddress).toString();
  const name = call.functionName.toString();
  if (target === wallet) {
    const label = name === "heartbeat" ? "Heartbeat" : name === "revoke" ? "Revoke agent" : name;
    return { ...receipt, label };
  }
  if (
    target === token &&
    name === "transfer" &&
    result.status === "FAILED" &&
    call.args.some((arg) => scValToNative(arg) === wallet)
  )
    return { ...receipt, label: "Transfer attempt" };
}

async function merge(
  wallet: string,
  cached: HistoryEntry[],
  receipts: readonly Receipt[],
  events: rpc.Api.EventResponse[],
) {
  // Index payments by event ID, not transaction hash. One contract call can
  // transfer XLM to the same account more than once.
  const entries = new Map(cached.map((row) => [row.id, row]));
  const payments = new Set(cached.filter((row) => row.amount).map((row) => row.hash));
  const fees = new Set<string>();
  for (const event of events) {
    if (!txHash.test(event.txHash)) continue;
    const row = transfer(wallet, event);
    if (row) {
      payments.add(row.hash);
      entries.delete(row.hash);
      entries.set(row.id, row);
    } else if (event.topic[0] && scValToNative(event.topic[0]) === "fee") fees.add(event.txHash);
  }
  for (const receipt of receipts) {
    if (txHash.test(receipt.hash) && !payments.has(receipt.hash))
      entries.set(receipt.hash, { ...receipt, id: receipt.hash });
  }
  const missing = [...fees].filter((hash) => !entries.has(hash) && !payments.has(hash));
  for (let i = 0; i < missing.length; i += 4) {
    const rows = await Promise.all(
      missing.slice(i, i + 4).map((hash) => transaction(wallet, hash)),
    );
    for (const row of rows) if (row) entries.set(row.id, row);
  }
  return [...entries.values()].sort((a, b) => b.ledger - a.ledger || b.id.localeCompare(a.id));
}

export function readHistory(wallet: string, receipts: readonly Receipt[] = [], payer?: string) {
  return exclusive(async () => {
    const [{ balance, ledger }, health, { snapshot, save }] = await Promise.all([
      balanceOf(wallet),
      retry(() => server.getHealth()),
      cache(wallet),
    ]);
    const last = Math.min(ledger, health.latestLedger);
    if (snapshot && snapshot.last > last) throw Error("Stellar RPC returned an earlier ledger.");
    const deployed = (row: Receipt) =>
      row.label === "Create smart account" && row.status === "SUCCESS";
    const creation = receipts.find(deployed) ?? snapshot?.entries.find(deployed);
    const oldest = Math.max(health.oldestLedger, creation?.ledger ?? 0);
    // A sparse getEvents page can stop after scanning 10,000 ledgers even
    // without hitting its event limit. Prioritize recent payments and import
    // one bounded older interval per refresh after a long absence.
    const chunk = 5000;
    const start = Math.max(oldest, (snapshot?.last ?? 0) + 1, last - chunk + 1);
    const contiguous = snapshot && start <= snapshot.last + 1;
    const previous = contiguous ? snapshot.first : start;
    const first = contiguous ? Math.max(oldest, previous - chunk) : start;
    const filter = filters(wallet, payer);
    const [recent, older] = await Promise.all([
      scan(filter, start, last),
      scan(filter, first, previous - 1),
    ]);
    const entries = await merge(wallet, snapshot?.entries ?? [], receipts, [...recent, ...older]);
    await save({ first, last, entries });
    return { balance, ledger, entries, catchingUp: first > oldest };
  });
}

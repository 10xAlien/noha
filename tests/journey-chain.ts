/** Independent ledger assertions for the browser journey. No application code or keys. */
import assert from "node:assert/strict";
import { setTimeout as sleep } from "node:timers/promises";
import {
  Address,
  Asset,
  Keypair,
  Networks,
  nativeToScVal,
  Operation,
  rpc,
  StrKey,
  scValToNative,
  TransactionBuilder,
} from "@stellar/stellar-sdk";

const network = Networks.TESTNET;
const token = Asset.native().contractId(network);
const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 15_000 });
const value = (id: string) => Address.fromString(id).toScVal();
const hex = (bytes: Uint8Array) => Buffer.from(bytes).toString("hex");

async function retry<T>(read: () => Promise<T>, attempts = 5): Promise<T> {
  for (let i = 1; i < attempts; i++) {
    try {
      return await read();
    } catch {
      await sleep(Math.min(750 * 2 ** (i - 1), 5000));
    }
  }
  return read();
}

async function testnet(wallet: string) {
  assert(StrKey.isValidContract(wallet), "Expected a contract wallet");
  const info = await retry(() => server.getNetwork());
  assert.equal(info.passphrase, network, "Refusing any network except Stellar testnet");
}

export async function checkBalance(wallet: string, expected: bigint): Promise<void> {
  await testnet(wallet);
  await retry(async () => {
    const result = await server.getSACBalance(wallet, Asset.native(), network);
    assert.equal(
      BigInt(result.balanceEntry?.amount ?? "0"),
      expected,
      `Balance at ledger ${result.latestLedger}`,
    );
  });
}

type Transfer = { from: string; to: string; stroops: bigint };

export async function verifyTx(
  hash: string,
  status: "SUCCESS" | "FAILED",
  wallet: string,
  expected?: Transfer,
): Promise<void> {
  assert.match(hash, /^[0-9a-f]{64}$/);
  await testnet(wallet);
  const result = await retry(async () => {
    const receipt = await server.getTransaction(hash);
    if (receipt.status === "NOT_FOUND") throw Error(`Transaction not yet indexed: ${hash}`);
    return receipt;
  }, 12);
  assert.equal(result.status, status, `Unexpected status for ${hash}`);
  assert.equal(result.txHash, hash);
  assert(result.ledger > 0);
  const envelope = TransactionBuilder.fromXDR(result.envelopeXdr, network);
  assert.equal(hex(envelope.hash()), hash, "Wrong transaction envelope");
  const tx = "innerTransaction" in envelope ? envelope.innerTransaction : envelope;
  assert.equal(tx.operations.length, 1);
  const [op] = tx.operations;
  assert(op?.type === "invokeHostFunction");
  if (op.func.type === "hostFunctionTypeCreateContractV2") {
    assert(!expected && result.status === "SUCCESS" && result.returnValue);
    assert.equal(scValToNative(result.returnValue), wallet, "Different contract was created");
    return;
  }
  assert(op.func.type === "hostFunctionTypeInvokeContract");
  const call = op.func.invokeContract;
  const target = Address.fromScAddress(call.contractAddress).toString();
  if (target === wallet && !expected) return;
  assert.equal(target, token, "Expected native XLM");
  assert.equal(call.functionName.toString(), "transfer");
  const [from, to, stroops] = call.args.map((arg) => scValToNative(arg));
  assert(from === wallet || to === wallet, `Unrelated payment: ${hash}`);
  if (expected) assert.deepEqual({ from, to, stroops }, expected);
}

export async function externalDeposit(wallet: string): Promise<{ hash: string; address: string }> {
  await testnet(wallet);
  const key = Keypair.random();
  const address = key.publicKey();
  const stroops = 12_500_000n;
  const account = await retry(async () => {
    // An interrupted Friendbot response can still fund the new helper. Check
    // its ledger entry before retrying, always with the same public address.
    await fetch(`https://friendbot.stellar.org/?addr=${address}`, {
      redirect: "error",
      signal: AbortSignal.timeout(25000),
    }).catch(() => null);
    return retry(() => server.getAccount(address), 3);
  }, 3);
  const payment = Operation.invokeContractFunction({
    contract: token,
    function: "transfer",
    args: [value(address), value(wallet), nativeToScVal(stroops, { type: "i128" })],
  });
  const draft = new TransactionBuilder(account, { fee: "1000", networkPassphrase: network })
    .addOperation(payment)
    .setTimeout(180)
    .build();
  const tx = await retry(() => server.prepareTransaction(draft));
  tx.sign(key);
  const hash = hex(tx.hash());
  // Never rebuild on an ambiguous response. Resubmitting this exact envelope
  // keeps the sequence number and hash unchanged, preventing a second deposit.
  const sent = await retry(async () => {
    const response = await server.sendTransaction(tx);
    if (response.status === "TRY_AGAIN_LATER") throw Error("Testnet is busy");
    return response;
  });
  assert.equal(sent.hash, hash);
  await verifyTx(hash, "SUCCESS", wallet, { from: address, to: wallet, stroops });
  return { hash, address };
}

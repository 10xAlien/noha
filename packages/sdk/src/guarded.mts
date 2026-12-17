/** Explicit disposable Stellar testnet exercise. Only --submit-testnet contacts Friendbot or writes to Stellar. */
import { randomBytes } from "node:crypto";
import { lstatSync, readFileSync, writeFileSync } from "node:fs";
import {
  Address,
  hash,
  Keypair,
  Operation,
  rpc,
  scValToNative,
  Transaction,
  TransactionBuilder,
  xdr,
} from "@stellar/stellar-sdk";
import {
  address,
  authorize,
  call,
  checkOperation,
  config,
  deploy,
  ensure,
  network,
  type Plan,
  type Step,
  steps,
  token,
  verifier,
  verifierHash,
  walletId,
} from "./guarded-plan.ts";
import { disposableFactors, hex } from "./guarded-proof.ts";
import { testnetJournal } from "./journal.mjs";

const wasmFile = "contracts/target/wasm32v1-none/release/noha_guarded.wasm";
const fixture =
  "Synthetic ML-DSA-44, software WebAuthn ES256 owner (http://localhost:3000), disposable Ed25519 agent and guardian. No EEG or headset.";
const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 30000 });
const invoke = Operation.invokeContractFunction;
let stage = "checking command";

interface Receipt {
  hash: string;
  envelope: string;
  ledger: number;
  createdAt: number;
  feeStroops: string;
  status: "SUCCESS";
}
interface Report extends Plan {
  network: "testnet";
  fixture: string;
  token: string;
  verifier: string;
  verifierHash: string;
  receipts: Partial<Record<Step, Receipt>>;
  revocationProbe?: {
    beforeLedger: number;
    afterLedger: number;
    operationHash: string;
    before: "allowed";
    after: "refused";
  };
}

async function instance(id: string, expected: string) {
  const { executable } = await server.getContractInstance(id);
  ensure(executable.type === "contractExecutableWasm" && hex(executable.value.value) === expected);
}

async function pinned() {
  stage = "checking network and pinned verifier";
  const info = await server.getNetwork();
  ensure(info.passphrase === network && Number(info.protocolVersion) >= 30);
  await instance(verifier, verifierHash);
}

async function verifyReport(report: Report, online: boolean) {
  stage = "checking public configuration";
  ensure(
    report.network === "testnet" &&
      report.verifier === verifier &&
      report.verifierHash === verifierHash &&
      report.token === token &&
      report.fixture === fixture &&
      /^[0-9a-f]{64}$/.test(report.wasmHash) &&
      /^[0-9a-f]{64}$/.test(report.salt) &&
      report.wallet === walletId(report) &&
      Object.keys(report.receipts).length === steps.length,
  );
  if (online) {
    await pinned();
    await instance(report.wallet, report.wasmHash);
  }
  const payer = Keypair.fromPublicKey(report.payer);
  let ledger = 0;
  let time = 0;
  let heartbeat = 0;
  let sequence: bigint | undefined;
  for (const step of steps) {
    stage = `checking ${step} receipt`;
    const receipt = report.receipts[step];
    ensure(
      receipt &&
        receipt.status === "SUCCESS" &&
        Number.isSafeInteger(receipt.ledger) &&
        receipt.ledger > ledger &&
        Number.isSafeInteger(receipt.createdAt) &&
        receipt.createdAt > time,
    );
    const envelope = xdr.TransactionEnvelope.fromXdr(receipt.envelope, "base64");
    const tx = new Transaction(envelope, network);
    const [signature] = tx.signatures;
    ensure(
      envelope.toXdr("base64") === receipt.envelope &&
        hex(tx.hash()) === receipt.hash &&
        signature &&
        tx.signatures.length === 1 &&
        hex(signature.hint.value) === hex(payer.signatureHint()) &&
        payer.verify(tx.hash(), signature.signature) &&
        (sequence === undefined || BigInt(tx.sequence) === sequence + 1n),
    );
    ledger = receipt.ledger;
    time = receipt.createdAt;
    sequence = BigInt(tx.sequence);
    checkOperation(report, step, tx, ledger);
    if (step === "heartbeat") heartbeat = time;
    if (step === "escalate" || step === "sweep") ensure(time - heartbeat <= 90);
    if (step === "agent" || step === "escalate") ensure(time < report.agentUntil);
    if (online) {
      const result = await server.getTransaction(receipt.hash);
      ensure(
        result.status === "SUCCESS" &&
          result.ledger === ledger &&
          Number(result.createdAt) === time &&
          result.resultXdr.feeCharged.toString() === receipt.feeStroops &&
          result.envelopeXdr.toXdr("base64") === receipt.envelope &&
          (step !== "Deploy guarded" || result.returnValue?.equals(address(report.wallet))),
      );
    }
  }
  console.log(
    "Verified 8 signed Guarded envelopes and all authorization factors",
    online ? "against RPC" : "offline. Inclusion and fees require RPC.",
  );
}

async function submitRun() {
  stage = "reading optimized guarded Wasm including revoke()";
  const wasm = readFileSync(wasmFile);
  const exports = WebAssembly.Module.exports(new WebAssembly.Module(wasm));
  ensure(exports.some((item) => item.name === "revoke" && item.kind === "function"));
  const factors = disposableFactors();
  const signer = Keypair.random();
  const payer = signer.publicKey();
  await pinned();
  const now = Number((await server.getLatestLedger()).closeTime);
  // Crossing midnight would change both spending buckets during this fixed exercise.
  ensure(now % 86400 < 86100);
  const report: Report = {
    network: "testnet",
    fixture,
    verifier,
    verifierHash,
    token,
    payer,
    keys: factors.keys,
    wallet: "",
    wasmHash: hex(hash(wasm)),
    salt: hex(randomBytes(32)),
    agentUntil: now + 1800,
    receipts: {},
  };
  report.wallet = walletId(report);
  const wallet = report.wallet;
  const journal = testnetJournal("guarded", payer);
  const path = `deployments/guarded-${payer}.local.json`;
  console.log(fixture);
  console.log("Testnet payer", payer, "account", wallet);
  console.log("Public receipts", path);
  stage = "Friendbot";
  const funding = await journal.friendbot(
    () =>
      fetch(`https://friendbot.stellar.org/?addr=${payer}`, {
        signal: AbortSignal.timeout(45000),
        redirect: "error",
      }),
    (id) => server.pollTransaction(id, { attempts: 8, sleepStrategy: () => 1500 }),
  );
  ensure(funding.ok);

  async function draft(op: xdr.Operation) {
    return new TransactionBuilder(await server.getAccount(payer), {
      fee: "1000",
      networkPassphrase: network,
    })
      .addOperation(op)
      .setTimeout(180)
      .build();
  }
  async function simulate(op: xdr.Operation, mode: "record" | "enforce" = "record") {
    const tx = await draft(op);
    const sim = await server.simulateTransaction(tx, undefined, mode, true);
    ensure(!rpc.Api.isSimulationError(sim) && sim.result);
    return { tx, sim, result: sim.result };
  }
  async function submit(step: Step, op: xdr.Operation) {
    stage = `${step} simulation`;
    const setup = step === "Upload guarded" || step === "Deploy guarded" || step === "fund";
    const { tx, sim } = await simulate(op, setup ? "record" : "enforce");
    const prepared = rpc.assembleTransaction(tx, sim).build();
    stage = `${step} operation checks`;
    checkOperation(report, step, prepared, sim.latestLedger);
    prepared.sign(signer);
    const id = hex(prepared.hash());
    journal.prepared(step, id);
    stage = `${step} submission`;
    const fallback = () => journal.submitted(step, id, { hash: id, status: "UNCONFIRMED" });
    const sent = await server.sendTransaction(prepared).catch((error: unknown) => {
      fallback();
      throw error;
    });
    journal.submitted(step, id, sent);
    ensure(sent.hash === id && ["PENDING", "DUPLICATE"].includes(sent.status));
    stage = `${step} confirmation`;
    const result = await server
      .pollTransaction(id, { attempts: 25, sleepStrategy: () => 2000 })
      .catch((error: unknown) => {
        fallback();
        throw error;
      });
    journal.confirmed(step, id, result);
    ensure(
      result.status === "SUCCESS" &&
        result.envelopeXdr.toXdr("base64") === prepared.toEnvelope().toXdr("base64"),
    );
    report.receipts[step] = {
      hash: id,
      envelope: result.envelopeXdr.toXdr("base64"),
      status: "SUCCESS",
      ledger: result.ledger,
      createdAt: Number(result.createdAt),
      feeStroops: result.resultXdr.feeCharged.toString(),
    };
    console.log(step, "SUCCESS", id);
    return result.returnValue;
  }
  async function signed(step: "agent" | "heartbeat" | "escalate" | "probe" | "revoke" | "sweep") {
    stage = `${step} authorization`;
    const { sim, result } = await simulate(invoke(call(report, step)));
    const [entry] = result.auth;
    ensure(entry && result.auth.length === 1);
    const expires = sim.latestLedger + (step === "probe" ? 24 : 12);
    return { op: await authorize(report, step, entry, expires, factors), expires };
  }
  async function state(expectedBalance: bigint, spent: bigint, agent: bigint, revoked: boolean) {
    stage = "checking balance and spending counters";
    const balance = await simulate(
      invoke({ contract: token, function: "balance", args: [address(wallet)] }),
    );
    ensure(scValToNative(balance.result.retval) === expectedBalance);
    const current = await simulate(invoke({ contract: wallet, function: "state", args: [] }));
    const data = scValToNative(current.result.retval);
    ensure(data.spent === spent && data.agent_spent === agent && data.revoked === revoked);
    return current.result.retval;
  }
  try {
    await submit("Upload guarded", Operation.uploadContractWasm({ wasm }));
    const deployed = await submit("Deploy guarded", deploy(report));
    stage = "checking deployed account and factors";
    ensure(deployed && Address.fromScVal(deployed).toString() === wallet);
    await instance(wallet, report.wasmHash);
    const installed = await simulate(invoke({ contract: wallet, function: "config", args: [] }));
    ensure(installed.result.retval.equals(config(report)));
    await submit("fund", invoke(call(report, "fund")));
    await state(10_000_000n, 0n, 0n, false);
    await submit("agent", (await signed("agent")).op);
    await state(9_000_000n, 1_000_000n, 1_000_000n, false);
    await submit("heartbeat", (await signed("heartbeat")).op);
    await submit("escalate", (await signed("escalate")).op);
    await state(4_000_000n, 6_000_000n, 6_000_000n, false);
    const probe = await signed("probe");
    stage = "pre-revocation authorization control";
    const before = await simulate(probe.op, "enforce");
    await submit("revoke", (await signed("revoke")).op);
    const revoked = await state(4_000_000n, 6_000_000n, 6_000_000n, true);
    stage = "checking that the same signed escalation now fails";
    const after = await server.simulateTransaction(
      await draft(probe.op),
      undefined,
      "enforce",
      true,
    );
    const latest = await server.getLatestLedger();
    const pulse = report.receipts.heartbeat;
    ensure(
      rpc.Api.isSimulationError(after) &&
        pulse &&
        latest.sequence < probe.expires &&
        Number(latest.closeTime) - pulse.createdAt <= 90 &&
        Number(latest.closeTime) < report.agentUntil,
    );
    report.revocationProbe = {
      beforeLedger: before.sim.latestLedger,
      afterLedger: after.latestLedger,
      operationHash: hex(hash(probe.op.toXdr())),
      before: "allowed",
      after: "refused",
    };
    ensure((await state(4_000_000n, 6_000_000n, 6_000_000n, true)).equals(revoked));
    console.log("Revoked agent refused in simulation. Balance and counters unchanged.");
    await submit("sweep", (await signed("sweep")).op);
    await state(0n, 10_000_000n, 6_000_000n, true);
    await verifyReport(report, false);
  } finally {
    writeFileSync(path, `${JSON.stringify(report, null, 2)}\n`, { flag: "wx", mode: 0o600 });
  }
}

async function main() {
  const args = process.argv.slice(2);
  if (args.length === 1 && args[0] === "--submit-testnet") return submitRun();
  if (args.length === 2 && (args[0] === "--verify" || args[0] === "--verify-rpc") && args[1]) {
    const stat = lstatSync(args[1]);
    ensure(stat.isFile() && stat.size <= 256 * 1024);
    return verifyReport(JSON.parse(readFileSync(args[1], "utf8")), args[0] === "--verify-rpc");
  }
  console.error("Use --submit-testnet, --verify FILE or --verify-rpc FILE");
  process.exitCode = 1;
}

main().catch(() => {
  console.error(
    `Guarded test stopped while ${stage}. Check deployments/transactions.local.md before retrying.`,
  );
  process.exitCode = 1;
});

/** Opt-in, disposable testnet account. Public replay and synthetic trials stay separate. */
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";
import {
  Address,
  Asset,
  Keypair,
  Networks,
  nativeToScVal,
  Operation,
  rpc,
  scValToNative,
  TransactionBuilder,
  xdr,
} from "@stellar/stellar-sdk";
import { ConsoleSession } from "./console.mts";
import { authorizeTestnet, type NeuralSigner } from "./index.ts";
import { testnetJournal } from "./journal.mjs";
import { experiments, labCase, withoutSigner } from "./lab.ts";
import { loadPayer, readTestnet } from "./testnet-payer.mjs";
import { toStroops } from "./transfer.ts";

const network = Networks.TESTNET;
const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 30000 });
const pipe = process.argv.includes("--console") ? new ConsoleSession() : undefined;
const demo = process.env.NOHA_DEMO === "1";
const lab = (() => {
  try {
    return labCase(process.argv.slice(2));
  } catch {
    console.error("Choose exactly one testnet lab scenario.");
    process.exit(1);
  }
})();
const savedPayer = lab || (pipe && demo);
const payer = savedPayer
  ? await loadPayer(server, lab ? "lab" : "wallet").catch(() => {
      pipe?.send({ kind: "failure", stage: "Friendbot funding" });
      console.error("Testnet funding unavailable. Check Friendbot and retry.");
      process.exit(1);
    })
  : Keypair.random();
const sender = payer.publicKey();
const token = Asset.native().contractId(network);
const address = (id: string) => Address.fromString(id).toScVal();
const amount = (n: bigint) => nativeToScVal(n, { type: "i128" });
const unit = 10_000_000n;
const receipts: Record<string, object> = {};
const priorHeartbeats: object[] = [];
let stage = "startup";
let heartbeatTime = 0;
const includeExpiry = process.argv.includes("--expiry");
const eeg = pipe !== undefined || process.argv.includes("--eeg");
const journal = testnetJournal(
  pipe ? "console" : lab ? "lab" : eeg ? "replay" : "synthetic",
  sender,
  undefined,
  pipe ? (row) => pipe.send({ kind: "journal", ...row }) : undefined,
);

function ensure(pass: unknown, reason: string): asserts pass {
  if (!pass) throw new SmokeError(reason);
}
class SmokeError extends Error {}

async function draft(op: xdr.Operation) {
  return new TransactionBuilder(await readTestnet(() => server.getAccount(sender)), {
    fee: "1000",
    networkPassphrase: network,
  })
    .addOperation(op)
    .setTimeout(180)
    .build();
}

async function simulate(op: xdr.Operation, mode: "record" | "enforce") {
  const tx = await draft(op);
  const sim = await readTestnet(() => server.simulateTransaction(tx, undefined, mode, true));
  if (rpc.Api.isSimulationError(sim)) throw new SmokeError("Simulation rejected");
  ensure(sim.result, "Missing simulation result");
  return { tx, sim, invocation: sim.result };
}

async function submit(label: string, op: xdr.Operation, control?: xdr.Operation) {
  stage = `${label} simulation`;
  // For a negative control, obtain the budget and footprint with the valid signature.
  const { tx, sim } = await simulate(
    control ?? op,
    label === "deploy" || label === "fund" ? "record" : "enforce",
  );
  if (label === "signature_replay") {
    // Consume the nonce with an ordinary transfer. Reuse its resource footprint and
    // authorization verbatim, with only a fresh fee-payer sequence number.
    await submit("payment", op);
  }
  const prepared = rpc
    .assembleTransaction(control || label === "signature_replay" ? await draft(op) : tx, sim)
    .build();
  if (label === "expired" || label === "stale_heartbeat") {
    stage = "waiting for presence expiry";
    if (!lab) console.log("Waiting for the 90-second ledger window to expire");
    const deadline = Date.now() + 130_000;
    while (true) {
      const latest = await readTestnet(() => server.getLatestLedger());
      if (Number(latest.closeTime) > heartbeatTime + 90) break;
      ensure(Date.now() < deadline, "Ledger timestamp did not advance");
      await sleep(3000);
    }
    const post = await readTestnet(() =>
      server.simulateTransaction(tx, undefined, "enforce", true),
    );
    ensure(rpc.Api.isSimulationError(post), "Expired heartbeat still passed simulation");
    if (!lab) console.log("Expired simulation rejected");
  }
  prepared.sign(payer);
  const hash = Buffer.from(prepared.hash()).toString("hex");
  stage = `${label} submission`;
  journal.prepared(label, hash);
  if (label === lab) console.log(JSON.stringify({ scenario: lab, hash, status: "SUBMITTING" }));
  const sent = await server.sendTransaction(prepared);
  journal.submitted(label, hash, sent);
  ensure(
    sent.hash === hash && ["PENDING", "DUPLICATE"].includes(sent.status),
    "Submission not accepted by RPC",
  );
  stage = `${label} confirmation`;
  const result = await readTestnet(() =>
    server.pollTransaction(hash, { attempts: 25, sleepStrategy: () => 2000 }),
  );
  journal.confirmed(label, hash, result);
  ensure(result.status !== "NOT_FOUND", "No inclusion confirmed");
  if (!pipe && !lab) console.log(label, result.status, hash);
  if (pipe || lab) {
    ensure(
      result.envelopeXdr.toXdr("base64") === prepared.toEnvelope().toXdr("base64"),
      "Unexpected signed envelope",
    );
    pipe?.capture(hash, result.envelopeXdr.toXdr("base64"));
  }
  ensure(
    label === lab || result.status === (control || label === "expired" ? "FAILED" : "SUCCESS"),
    "Unexpected ledger result",
  );
  if (label === "heartbeat") {
    if (pipe && receipts.heartbeat) priorHeartbeats.push(receipts.heartbeat);
    heartbeatTime = Number(result.createdAt);
  }
  receipts[label] = {
    createdAt: Number(result.createdAt),
    hash,
    status: result.status,
    ledger: result.ledger,
    feeStroops: result.resultXdr.feeCharged.toString(),
    envelopeBytes: prepared.toEnvelope().toXdr().length,
    simulationInstructionBudget: sim.transactionData.build().resources.instructions,
  };
  return result.status === "SUCCESS" ? result.returnValue : undefined;
}

async function main() {
  ensure(!(eeg && includeExpiry), "Replay provides exactly two independent authorizations");
  const bound = await pipe?.start(sender);
  const simulation = pipe
    ? "REPLAYED cross-day EEG, two distinct return readings from the enrolled console vault"
    : eeg
      ? "REPLAYED PhysioNet EEGMMIDB, separate enrollment and verification runs, simulated blink responses, disposable vault"
      : "Disposable vault with synthetic embeddings, no EEG";
  if (!pipe && !lab) console.log(simulation);
  const recipient = bound?.transfer.recipient ?? sender;
  const payment = bound ? toStroops(bound.transfer) : lab ? unit / 100n : unit;
  const initialBalance = eeg || (lab && lab !== "signature_replay") ? payment : 2n * payment;
  const manifest = JSON.parse(
    readFileSync(demo ? ".noha/testnet.json" : "deployments/testnet.json", "utf8"),
  );
  const { presence, spending, verifier, account } = manifest.contracts;
  const info = await readTestnet(() => server.getNetwork());
  ensure(
    info.passphrase === network &&
      Number(info.protocolVersion) >= 30 &&
      manifest.network === "testnet",
    "Expected Stellar testnet",
  );
  for (const record of [presence, spending, verifier]) {
    const { executable } = await readTestnet(() => server.getContractInstance(record.contractId));
    ensure(
      executable.type === "contractExecutableWasm" &&
        Buffer.from(executable.value.value).toString("hex") === record.wasmHash,
      "Unexpected shared Wasm",
    );
  }
  if (recipient !== sender) {
    stage = "recipient lookup";
    await readTestnet(() => server.getAccount(recipient));
  }
  if (!savedPayer) {
    stage = "Friendbot";
    const funding = await journal.friendbot(
      () =>
        fetch(`https://friendbot.stellar.org/?addr=${sender}`, {
          signal: AbortSignal.timeout(45000),
          redirect: "error",
        }),
      (hash) => server.pollTransaction(hash, { attempts: 8, sleepStrategy: () => 1500 }),
    );
    ensure(funding.ok, `Friendbot returned ${funding.status}`);
  }
  stage = "ephemeral signing key";
  const args = eeg ? ["scripts/eeg_signer.py", sender] : ["scripts/testnet_signer.py"];
  const child = pipe
    ? null
    : spawn(".venv/bin/python", args, {
        env: { ...process.env, PYTHONPATH: "services/neuro:.", NUMBA_NUM_THREADS: "1" },
        stdio: ["pipe", "pipe", "inherit"],
      });
  const lines = child ? createInterface({ input: child.stdout })[Symbol.asyncIterator]() : null;
  async function read(bytes: number) {
    ensure(lines, "Missing local signer");
    const line = await lines.next();
    ensure(
      !line.done && line.value.length === bytes * 2 && /^[0-9a-f]+$/.test(line.value),
      "Signer stopped",
    );
    return Buffer.from(line.value, "hex");
  }
  try {
    const commitment = bound?.commitment ?? (await read(32));
    const fields: Record<string, xdr.ScVal> = {
      commitment: xdr.ScVal.scvBytes(commitment),
      limit: amount(5n * unit),
      period_ledgers: xdr.ScVal.scvU32(100),
      presence: address(presence.contractId),
      spending: address(spending.contractId),
      token: address(token),
      verifier: address(verifier.contractId),
    };
    const config = xdr.ScVal.scvMap(
      Object.entries(fields).map(
        ([key, val]) => new xdr.ScMapEntry({ key: xdr.ScVal.scvSymbol(key), val }),
      ),
    );
    const created = await submit(
      "deploy",
      Operation.createCustomContract({
        address: Address.fromString(sender),
        wasmHash: Buffer.from(account.wasmHash, "hex"),
        salt: randomBytes(32),
        constructorArgs: [config],
      }),
    );
    ensure(created, "Missing contract address");
    const wallet = Address.fromScVal(created).toString();
    if (!pipe && !lab) console.log("Wallet", wallet);
    const invoke = Operation.invokeContractFunction;
    const balance = async () =>
      BigInt(
        scValToNative(
          (
            await simulate(
              invoke({ contract: token, function: "balance", args: [address(wallet)] }),
              "record",
            )
          ).invocation.retval,
        ),
      );
    await submit(
      "fund",
      invoke({
        contract: token,
        function: "transfer",
        args: [address(sender), address(wallet), amount(initialBalance)],
      }),
    );
    ensure((await balance()) === initialBalance, "Funding balance mismatch");
    async function authorized(rule: number, label: string, negative = false) {
      stage = `${label} authorization`;
      const call =
        rule === 0
          ? {
              contract: presence.contractId,
              function: "heartbeat",
              args: [address(wallet), xdr.ScVal.scvU32(1)],
            }
          : {
              contract: token,
              function: "transfer",
              args: [address(wallet), address(recipient), amount(payment)],
            };
      const { invocation, sim } = await simulate(invoke(call), "record");
      const [entry] = invocation.auth;
      ensure(entry && invocation.auth.length === 1, "Expected one authorization");
      const expected = new xdr.InvokeContractArgs({
        contractAddress: Address.fromString(call.contract).toScAddress(),
        functionName: call.function,
        args: call.args,
      });
      const fn = entry.rootInvocation.function;
      ensure(
        fn.type === "sorobanAuthorizedFunctionTypeContractFn" &&
          fn.contractFn.toXdr("hex") === expected.toXdr("hex"),
        "Simulation changed the approved call",
      );
      const until =
        sim.latestLedger + (label === "expired" || label === "stale_heartbeat" ? 100 : 12);
      ensure(entry.credentials.type === "sorobanCredentialsAddressV2", "Expected V2 credentials");
      const nonce = entry.credentials.addressV2.nonce.toString();
      if (eeg) {
        const latest = await readTestnet(() => server.getLatestLedger());
        ensure(latest.sequence >= sim.latestLedger && latest.sequence < until, "Stale simulation");
      }
      const signer: NeuralSigner = {
        verifier: verifier.contractId,
        commitment,
        async sign(bytes) {
          const digest = Buffer.from(bytes).toString("hex");
          const request = {
            wallet,
            payer: sender,
            rule,
            nonce,
            ledger: sim.latestLedger,
            expires: until,
            digest,
          };
          let raw: Buffer;
          if (pipe) {
            raw = await pipe.signature(request);
            const latest = await readTestnet(() => server.getLatestLedger());
            ensure(latest.sequence < until - 1, "Authorization expired");
          } else {
            ensure(child, "Missing signer");
            child.stdin.write(`${eeg ? JSON.stringify(request) : digest}\n`);
            raw = await read(1312 + 2420);
          }
          return { publicKey: raw.subarray(0, 1312), signature: raw.subarray(1312) };
        },
      };
      const signed = await authorizeTestnet(entry, wallet, rule, until, signer);
      const good = invoke({ ...call, auth: [signed] });
      if (lab && label === lab && experiments[lab] === "unsigned")
        return submit(label, invoke({ ...call, auth: [withoutSigner(signed)] }), good);
      if (!negative) return submit(label, good);
      // Corrupt a byte of this disposable wallet's signature. Leave every other field intact.
      const broken = await authorizeTestnet(entry, wallet, rule, until, {
        ...signer,
        async sign(digest, ctx) {
          const signed = await signer.sign(digest, ctx);
          signed.signature[0] = (signed.signature[0] ?? 0) ^ 1;
          return signed;
        },
      });
      await submit(label, invoke({ ...call, auth: [broken] }), good);
    }
    if (pipe) {
      while (true) {
        const command = await pipe.review(wallet);
        if (command === "pay") {
          ensure(demo && heartbeatTime > 0, "Missing reviewed heartbeat");
          break;
        }
        ensure(command === "approve" || demo, "Unexpected renewal");
        await authorized(0, "heartbeat");
        if (command === "approve") break;
      }
    } else {
      await authorized(0, "heartbeat");
    }
    if (lab) {
      await authorized(1, lab, experiments[lab] === "altered");
      const result = receipts[lab] as { hash: string; status: "FAILED" | "SUCCESS" };
      // Inclusion and the exact signed envelope have already been verified.
      // A later balance lookup can time out independently of this receipt.
      console.log(JSON.stringify({ scenario: lab, hash: result.hash, status: result.status }));
      return;
    }
    await authorized(1, "payment");
    ensure(
      (await balance()) === initialBalance - payment,
      "Payment did not debit the reviewed amount",
    );
    if (!eeg) {
      await authorized(1, "invalidSignature", true);
      ensure((await balance()) === unit, "Failed payment affected the wallet");
    }
    if (includeExpiry) {
      await authorized(1, "expired");
      ensure((await balance()) === unit, "Expired payment affected the wallet");
      await authorized(0, "renewal");
      await authorized(1, "restored");
      ensure((await balance()) === 0n, "Renewed payment did not clear the test balance");
    }
    const report = {
      network: "testnet",
      wallet,
      payer: sender,
      token,
      transfer: bound?.transfer,
      commitment: commitment.toString("hex"),
      simulation,
      receipts,
      ...(pipe && demo ? { deployment: "local", priorHeartbeats } : {}),
    };
    if (pipe) pipe.finish(report);
    else
      writeFileSync(
        eeg ? "deployments/eeg.local.json" : "deployments/smoke.local.json",
        `${JSON.stringify(report, null, 2)}\n`,
      );
  } finally {
    child?.stdin.end();
  }
}
main()
  .catch((error) => {
    if (pipe) pipe.send({ kind: "failure", stage });
    console.error(stage, error instanceof SmokeError ? error.message : "Testnet run stopped");
    process.exitCode = 1;
  })
  .finally(() => pipe?.close());

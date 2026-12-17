/** Read-only receipt checks. No secrets, transaction submission or private EEG inputs. */
import { spawnSync } from "node:child_process";
import { existsSync, lstatSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import {
  Address,
  Asset,
  buildAuthorizationEntryPreimage,
  hash,
  Keypair,
  Networks,
  nativeToScVal,
  rpc,
  Transaction,
  xdr,
} from "@stellar/stellar-sdk";
import { authDigest, authPayload } from "./index.ts";
import { checkedTransfer, toStroops } from "./transfer.ts";

class VerificationFailure extends Error {}

// This file is a command-line entry point. Never print untrusted JSON, XDR or HTTP bodies.
process.once("uncaughtException", (error) => {
  const reason =
    error instanceof VerificationFailure
      ? error.message
      : "Check the receipt file, deployment manifest and Stellar RPC access.";
  console.error(`Receipt verification failed. ${reason}`);
  process.exit(1);
});

type Receipt = {
  hash: string;
  status: "SUCCESS" | "FAILED";
  ledger: number;
  feeStroops: string;
  envelopeBytes: number;
  createdAt: number;
};
type Report = {
  network: string;
  wallet: string;
  payer: string;
  token: string;
  commitment: string;
  transfer: ReturnType<typeof checkedTransfer>;
  receipts: Record<string, Receipt>;
  priorHeartbeats?: Receipt[];
  deployment?: string;
};

const standard = ["deploy", "fund", "heartbeat", "payment"];
const reports = {
  "first-payment": { funding: 2n, steps: [...standard, "invalidSignature"] },
  intermediate: { funding: 2n, steps: [...standard, "invalidSignature"] },
  expiry: {
    funding: 2n,
    steps: [...standard, "invalidSignature", "expired", "renewal", "restored"],
  },
  eeg: { funding: 1n, steps: standard },
};
const args = process.argv.slice(2);
const browserReceipt =
  args.length === 2 && (args[0] === "--receipt" || args[0] === "--receipt-rpc")
    ? args[1]
    : undefined;
const offline = args[0] === "--offline" || args[0] === "--receipt";
const capture = args[0] === "--capture";
check(
  args.length === 0 ||
    (args.length === 1 && (args[0] === "--offline" || capture)) ||
    browserReceipt,
  "Use --offline, --capture, --receipt FILE or --receipt-rpc FILE",
);
const archivePath = "deployments/wallet-envelopes.json";
const capturePath = "deployments/wallet-envelopes.local.json";
const archivePin = "21d74d413ffebdc4e6e1070bb2fc726aebfaf05c2550a5b1fab10d9cc98d1937";
const reportsPin = "101e2eb90e6c1871628ed0070b7571f1f86a9ece273e9223845d93b9f044fc88";
const maxArchive = 128 * 1024;
// Each 30-minute review can generate a heartbeat every 30 seconds.
const supplied = browserReceipt ? readBounded(browserReceipt, 640 * 1024) : undefined;
const downloaded = supplied ? (JSON.parse(supplied.toString("utf8")) as Report) : undefined;
const priorHeartbeats = downloaded?.priorHeartbeats ?? [];
check(Array.isArray(priorHeartbeats) && priorHeartbeats.length <= 60, "Invalid heartbeat history");
const expectedTransactions = browserReceipt ? 4 + priorHeartbeats.length : 22;
const expectedAuthorizations = browserReceipt ? 2 + priorHeartbeats.length : 14;

function readBounded(path: string, max: number) {
  const stat = lstatSync(path);
  check(stat.isFile() && stat.size <= max, "Expected bounded regular evidence file");
  return readFileSync(path);
}

// A reset changes active IDs. Verify published browser reports using their original rules.
const archived =
  !browserReceipt ||
  ["console", "muse-console", "muse-v4-console", "demo-payment"].some(
    (name) => resolve(browserReceipt) === resolve(`deployments/${name}.json`),
  );
const local =
  !archived &&
  (process.env.NOHA_DEMO === "1" ||
    (downloaded?.deployment === "local" && existsSync(".noha/testnet.json")));
const currentManifest = local ? ".noha/testnet.json" : "deployments/testnet.json";
const manifest = readBounded(
  archived ? "deployments/testnet-archive.json" : currentManifest,
  16384,
);
const snapshots = supplied
  ? [{ file: "console", funding: 1n, steps: standard, raw: supplied }]
  : Object.entries(reports).map(([file, options]) => ({
      file,
      ...options,
      raw: readBounded(`deployments/${file}.json`, 16384),
    }));
const deployment = JSON.parse(manifest.toString("utf8"));
const { account, verifier, spending, presence } = deployment.contracts;
const token = Asset.native().contractId(Networks.TESTNET);
const address = (id: string) => Address.fromString(id).toScVal();
const stroops = (value: bigint) => nativeToScVal(value, { type: "i128" });
const amount = (xlm: bigint) => stroops(xlm * 10_000_000n);
const hex = (value: Uint8Array) => Buffer.from(value).toString("hex");

function check(value: unknown, reason: string): asserts value {
  if (!value) throw new VerificationFailure(reason);
}

function loadArchive(): Record<string, string> {
  const raw = readBounded(archivePath, maxArchive);
  check(hex(hash(raw)) === archivePin, "Wallet archive digest mismatch");
  const archive = JSON.parse(raw.toString("utf8"));
  check(
    archive.network === "testnet" && Object.keys(archive.envelopes).length === expectedTransactions,
    "Unexpected wallet archive",
  );
  return archive.envelopes;
}

function verifyDeployment(report: Report, create: xdr.CreateContractArgsV2) {
  const { contractIdPreimage, executable, constructorArgs } = create;
  check(
    contractIdPreimage.type === "contractIdPreimageFromAddress" &&
      Address.fromScAddress(contractIdPreimage.fromAddress.address).toString() === report.payer &&
      executable.type === "contractExecutableWasm" &&
      hex(executable.wasmHash.value) === account.wasmHash,
    "Wrong deployer or account Wasm",
  );
  const preimage = xdr.HashIdPreimage.envelopeTypeContractId(
    new xdr.HashIdPreimageContractId({
      networkId: hash(Buffer.from(Networks.TESTNET)),
      contractIdPreimage,
    }),
  );
  check(
    Address.contract(hash(preimage.toXdr())).toString() === report.wallet,
    "Wrong derived wallet address",
  );
  const fields: Record<string, xdr.ScVal> = {
    commitment: xdr.ScVal.scvBytes(Buffer.from(report.commitment, "hex")),
    limit: amount(5n),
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
  check(
    constructorArgs.length === 1 && constructorArgs[0]?.equals(config),
    "Wrong wallet configuration or commitment",
  );
}

function field(value: xdr.ScVal, index: number) {
  check(value.type === "scvMap" && value.map?.[index], "Missing signature field");
  return value.map[index].val;
}

function bytes(value: xdr.ScVal) {
  check(value.type === "scvBytes", "Expected opaque signature bytes");
  return value.bytes.value;
}

function verifyAuthorization(
  report: Report,
  step: string,
  entry: xdr.SorobanAuthorizationEntry,
  rule: number,
  ledger: number,
) {
  check(entry.credentials.type === "sorobanCredentialsAddressV2", "Expected V2 credentials");
  const {
    address,
    signature,
    nonce,
    signatureExpirationLedger: expires,
  } = entry.credentials.addressV2;
  check(
    Address.fromScAddress(address).toString() === report.wallet && expires >= ledger,
    "Wrong wallet or expired authorization",
  );
  // Decode the opaque external signature, then require the entire canonical OZ payload.
  const data = xdr.ScVal.fromXdr(bytes(field(field(signature, 1), 0)));
  const publicKey = bytes(field(data, 0));
  const proof = bytes(field(data, 1));
  check(
    publicKey.length === 1312 &&
      proof.length === 2420 &&
      hex(hash(publicKey)) === report.commitment &&
      signature.equals(authPayload(verifier.contractId, { publicKey, signature: proof }, [rule])),
    "Wrong key, verifier, rule or signature encoding",
  );
  const preimage = buildAuthorizationEntryPreimage(entry, expires, Networks.TESTNET);
  return {
    wallet: report.wallet,
    payer: report.payer,
    ...report.transfer,
    step,
    rule,
    nonce: nonce.toString(),
    expires,
    digest: hex(authDigest(report.wallet, hash(preimage.toXdr()), [rule])),
    publicKey: hex(publicKey),
    signature: hex(proof),
  };
}

function verifyOperation(
  report: Report,
  step: string,
  tx: Transaction,
  ledger: number,
  funding: bigint,
) {
  const [op] = tx.operations;
  check(
    tx.operations.length === 1 && op?.type === "invokeHostFunction" && !op.source,
    "Expected one invocation by the transaction source",
  );
  const [entry] = op.auth ?? [];
  check(
    entry && op.auth?.length === 1 && !entry.rootInvocation.subInvocations.length,
    "Expected one direct authorization",
  );
  const fn = entry.rootInvocation.function;
  if (step === "deploy") {
    check(
      op.func.type === "hostFunctionTypeCreateContractV2" &&
        entry.credentials.type === "sorobanCredentialsSourceAccount" &&
        fn.type === "sorobanAuthorizedFunctionTypeCreateContractV2HostFn" &&
        fn.createContractV2HostFn.equals(op.func.createContractV2),
      "Unexpected deployment authorization",
    );
    verifyDeployment(report, op.func.createContractV2);
    return;
  }

  const wallet = address(report.wallet);
  const payer = address(report.payer);
  const debit = stroops(toStroops(report.transfer));
  const heartbeat = step === "heartbeat" || step === "renewal";
  const expected = new xdr.InvokeContractArgs({
    contractAddress: Address.fromString(heartbeat ? presence.contractId : token).toScAddress(),
    functionName: heartbeat ? "heartbeat" : "transfer",
    args: heartbeat
      ? [wallet, xdr.ScVal.scvU32(1)]
      : step === "fund"
        ? [payer, wallet, supplied ? debit : amount(funding)]
        : [wallet, address(report.transfer.recipient), debit],
  });
  check(
    op.func.type === "hostFunctionTypeInvokeContract" &&
      op.func.invokeContract.equals(expected) &&
      fn.type === "sorobanAuthorizedFunctionTypeContractFn" &&
      fn.contractFn.equals(expected),
    `Unexpected ${step} call or authorization`,
  );
  if (step === "fund") {
    check(entry.credentials.type === "sorobanCredentialsSourceAccount", "Wrong funding signer");
    return;
  }
  return verifyAuthorization(report, step, entry, heartbeat ? 0 : 1, ledger);
}

if (!supplied && (offline || capture)) {
  // Only the public manifest and these four exact reports may select archive transactions.
  check(
    hex(hash(Buffer.concat([manifest, ...snapshots.map((item) => item.raw)]))) === reportsPin,
    "Unexpected wallet evidence reports",
  );
}
check(deployment.network === "testnet", "Unexpected deployment network");
const server = offline
  ? undefined
  : new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 30000 });
if (server)
  check((await server.getNetwork()).passphrase === Networks.TESTNET, "Unexpected network");
const saved: Record<string, string> | undefined = supplied
  ? JSON.parse(supplied.toString("utf8")).envelopes
  : offline
    ? loadArchive()
    : undefined;
if (supplied)
  check(
    saved && Object.keys(saved).length === expectedTransactions,
    "Expected every signed wallet envelope, including renewals",
  );
const envelopes: Record<string, string> = {};
const proofs = [];
for (const { file, steps, funding, raw } of snapshots) {
  const report = JSON.parse(raw.toString("utf8")) as Report;
  // The original signed archives use a fixed return to the transaction source.
  report.transfer = checkedTransfer(
    supplied && report.transfer !== undefined
      ? report.transfer
      : { recipient: report.payer, amount: "1.00" },
  );
  check(
    report.network === "testnet" &&
      report.token === token &&
      /^[0-9a-f]{64}$/.test(report.commitment) &&
      Object.keys(report.receipts).length === steps.length,
    `Unexpected ${file} report`,
  );
  if (supplied && process.env.COMMITMENT !== undefined)
    check(report.commitment === process.env.COMMITMENT, "Different enrollment commitment");
  const payer = Keypair.fromPublicKey(report.payer);
  let previous = 0;
  let sequence: bigint | undefined;
  let previousTime = 0;
  let lastHeartbeat = 0;
  const nonces = new Set<string>();
  const sequenceSteps = steps.flatMap((step) => [
    ...(step === "heartbeat" ? priorHeartbeats.map((receipt) => ({ step, receipt })) : []),
    { step, receipt: report.receipts[step] },
  ]);
  for (const { step, receipt } of sequenceSteps) {
    check(
      receipt && /^[0-9a-f]{64}$/.test(receipt.hash) && !Object.hasOwn(envelopes, receipt.hash),
      `Missing or repeated ${file} ${step} receipt`,
    );
    const result = await server?.getTransaction(receipt.hash);
    if (result?.status === "NOT_FOUND")
      throw new VerificationFailure(
        `RPC history unavailable for ${receipt.hash}. Check the testnet explorer or run a new integration test.`,
      );
    const encoded = result?.envelopeXdr.toXdr("base64") ?? saved?.[receipt.hash];
    if (supplied) check(saved?.[receipt.hash] === encoded, "Supplied envelope differs from RPC");
    check(typeof encoded === "string" && encoded.length <= 8192, "Missing or oversized envelope");
    const envelope = xdr.TransactionEnvelope.fromXdr(encoded, "base64");
    check(envelope.toXdr("base64") === encoded, "Noncanonical envelope");
    const tx = new Transaction(envelope, Networks.TESTNET);
    const expected = ["invalidSignature", "expired"].includes(step) ? "FAILED" : "SUCCESS";
    const [outer] = tx.signatures;
    const timestamp = receipt.createdAt;
    check(
      receipt.status === expected &&
        Number.isSafeInteger(timestamp) &&
        timestamp > previousTime &&
        (sequence === undefined || BigInt(tx.sequence) === sequence + 1n) &&
        Number.isSafeInteger(receipt.ledger) &&
        receipt.ledger > previous &&
        receipt.envelopeBytes === envelope.toXdr().length &&
        hex(tx.hash()) === receipt.hash &&
        tx.source === report.payer &&
        tx.signatures.length === 1 &&
        outer &&
        hex(outer.hint.value) === hex(payer.signatureHint()) &&
        payer.verify(tx.hash(), outer.signature),
      `Mismatch in ${file} ${step} receipt ${receipt.hash}`,
    );
    if (result) {
      check(
        result.status === expected &&
          result.ledger === receipt.ledger &&
          result.resultXdr.feeCharged.toString() === receipt.feeStroops &&
          Number(result.createdAt) === timestamp &&
          (step !== "deploy" ||
            (result.status === "SUCCESS" && result.returnValue?.equals(address(report.wallet)))),
        `RPC mismatch for ${file} ${step} receipt ${receipt.hash}`,
      );
    }
    previous = receipt.ledger;
    sequence = BigInt(tx.sequence);
    previousTime = timestamp;
    if (step === "heartbeat" || step === "renewal") lastHeartbeat = timestamp;
    const proof = verifyOperation(report, step, tx, receipt.ledger, funding);
    if (proof) {
      if (supplied) {
        check(!nonces.has(proof.nonce), "Repeated authorization nonce");
        nonces.add(proof.nonce);
      }
      if (proof.rule === 1) {
        const stale = timestamp - lastHeartbeat > 90;
        check(stale === (step === "expired"), "Wrong presence window");
      }
      proofs.push(proof);
    }
    envelopes[receipt.hash] = encoded;
    console.log(file, step, result?.status ?? "SIGNED ENVELOPE", receipt.hash);
  }
}

check(
  Object.keys(envelopes).length === expectedTransactions &&
    proofs.length === expectedAuthorizations,
  "Incomplete wallet evidence",
);
const verification = spawnSync(".venv/bin/python", ["scripts/verify_receipts.py"], {
  env: {
    ...process.env,
    PYTHONPATH: "services/neuro",
    NOHA_ARCHIVE: archived ? "1" : "0",
    NOHA_DEMO: local ? "1" : "0",
  },
  input: JSON.stringify(proofs),
  stdio: ["pipe", "inherit", "pipe"],
});
if (verification.error) throw verification.error;
check(verification.status === 0, "Independent receipt verification failed");
if (capture) {
  const raw = Buffer.from(`${JSON.stringify({ network: "testnet", envelopes }, null, 2)}\n`);
  check(raw.length <= maxArchive && hex(hash(raw)) === archivePin, "Unexpected wallet archive");
  if (existsSync(capturePath)) {
    check(readBounded(capturePath, maxArchive).equals(raw), "Existing local capture differs");
  } else {
    writeFileSync(capturePath, raw, { flag: "wx" });
  }
  console.log(`Verified ${expectedTransactions} public envelopes in ${capturePath}`);
}
if (offline) {
  console.log(
    `Verified ${expectedTransactions} signed testnet envelopes offline. Inclusion, status and ledger metadata require RPC.`,
  );
}

/** Read-only receipt checks. No secrets, transaction submission or private EEG inputs. */
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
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

type Receipt = {
  hash: string;
  status: "SUCCESS" | "FAILED";
  ledger: number;
  feeStroops: string;
  envelopeBytes: number;
  createdAt?: number;
};
type Report = {
  network: string;
  wallet: string;
  payer: string;
  token: string;
  commitment: string;
  receipts: Record<string, Receipt>;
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
const deployment = JSON.parse(readFileSync("deployments/testnet.json", "utf8"));
const { account, verifier, spending, presence } = deployment.contracts;
const token = Asset.native().contractId(Networks.TESTNET);
const address = (id: string) => Address.fromString(id).toScVal();
const amount = (xlm: bigint) => nativeToScVal(xlm * 10_000_000n, { type: "i128" });
const hex = (value: Uint8Array) => Buffer.from(value).toString("hex");

function check(value: unknown, reason: string): asserts value {
  if (!value) throw Error(reason);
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
  const heartbeat = step === "heartbeat" || step === "renewal";
  const expected = new xdr.InvokeContractArgs({
    contractAddress: Address.fromString(heartbeat ? presence.contractId : token).toScAddress(),
    functionName: heartbeat ? "heartbeat" : "transfer",
    args: heartbeat
      ? [wallet, xdr.ScVal.scvU32(1)]
      : step === "fund"
        ? [payer, wallet, amount(funding)]
        : [wallet, payer, amount(1n)],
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

const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 30000 });
const info = await server.getNetwork();
check(
  info.passphrase === Networks.TESTNET && deployment.network === "testnet",
  "Unexpected network",
);
const proofs = [];
for (const [file, { steps, funding }] of Object.entries(reports)) {
  const report = JSON.parse(readFileSync(`deployments/${file}.json`, "utf8")) as Report;
  check(
    report.network === "testnet" &&
      report.token === token &&
      /^[0-9a-f]{64}$/.test(report.commitment) &&
      Object.keys(report.receipts).length === steps.length,
    `Unexpected ${file} report`,
  );
  const payer = Keypair.fromPublicKey(report.payer);
  let previous = 0;
  let lastHeartbeat = 0;
  for (const step of steps) {
    const receipt = report.receipts[step];
    check(receipt, `Missing ${file} ${step} receipt`);
    const result = await server.getTransaction(receipt.hash);
    if (result.status === "NOT_FOUND")
      throw Error(
        `RPC history unavailable for ${receipt.hash}. Check the testnet explorer or run a new integration test.`,
      );
    const tx = new Transaction(result.envelopeXdr, Networks.TESTNET);
    const expected = ["invalidSignature", "expired"].includes(step) ? "FAILED" : "SUCCESS";
    const [outer] = tx.signatures;
    const timestamp = Number(result.createdAt);
    check(
      result.status === expected &&
        receipt.status === expected &&
        result.ledger === receipt.ledger &&
        result.ledger > previous &&
        result.resultXdr.feeCharged.toString() === receipt.feeStroops &&
        receipt.envelopeBytes === result.envelopeXdr.toXdr().length &&
        hex(tx.hash()) === receipt.hash &&
        tx.source === report.payer &&
        tx.signatures.length === 1 &&
        outer &&
        payer.verify(tx.hash(), outer.signature) &&
        (receipt.createdAt === undefined || receipt.createdAt === timestamp),
      `Mismatch in ${file} ${step} receipt ${receipt.hash}`,
    );
    previous = result.ledger;
    if (step === "deploy")
      check(
        result.status === "SUCCESS" && result.returnValue?.equals(address(report.wallet)),
        "Unexpected deployment address",
      );
    if (step === "heartbeat" || step === "renewal") lastHeartbeat = timestamp;
    const proof = verifyOperation(report, step, tx, result.ledger, funding);
    if (proof) {
      if (proof.rule === 1) {
        const stale = timestamp - lastHeartbeat > 90;
        check(stale === (step === "expired"), "Wrong presence window");
      }
      proofs.push(proof);
    }
    console.log(file, step, result.status, receipt.hash);
  }
}

const verification = spawnSync(".venv/bin/python", ["scripts/verify_receipts.py"], {
  env: { ...process.env, PYTHONPATH: "services/neuro" },
  input: JSON.stringify(proofs),
  stdio: ["pipe", "inherit", "inherit"],
});
if (verification.error) throw verification.error;
check(verification.status === 0, "Independent receipt verification failed");

/** Local synthetic envelopes exercise the wallet proof reader without submitting to Stellar. */
import { spawnSync } from "node:child_process";
import { generateKeyPairSync, randomBytes, sign } from "node:crypto";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
  Account,
  Address,
  Asset,
  hash,
  Keypair,
  Networks,
  nativeToScVal,
  Operation,
  TransactionBuilder,
  xdr,
} from "@stellar/stellar-sdk";
import { expect, test } from "vitest";
import { struct } from "./guarded-proof.ts";
import { authorizeTestnet } from "./index.ts";

async function paymentProof() {
  const { contracts } = JSON.parse(readFileSync("deployments/testnet.json", "utf8"));
  const payer = Keypair.random();
  const account = new Account(payer.publicKey(), "0");
  const neural = generateKeyPairSync("ml-dsa-44");
  const publicKey = neural.publicKey.export({ format: "raw-public" });
  const commitment = hash(publicKey);
  const hex = (data) => Buffer.from(data).toString("hex");
  const address = (id) => Address.fromString(id).toScVal();
  const token = Asset.native().contractId(Networks.TESTNET);
  const config = struct({
    commitment: xdr.ScVal.scvBytes(commitment),
    limit: nativeToScVal(50000000n, { type: "i128" }),
    period_ledgers: xdr.ScVal.scvU32(100),
    presence: address(contracts.presence.contractId),
    spending: address(contracts.spending.contractId),
    token: address(token),
    verifier: address(contracts.verifier.contractId),
  });
  const deploy = Operation.createCustomContract({
    address: Address.fromString(payer.publicKey()),
    salt: randomBytes(32),
    wasmHash: Buffer.from(contracts.account.wasmHash, "hex"),
    constructorArgs: [config],
  });
  const { contractIdPreimage } = deploy.body.invokeHostFunctionOp.hostFunction.value;
  const preimage = xdr.HashIdPreimage.envelopeTypeContractId(
    new xdr.HashIdPreimageContractId({
      networkId: hash(Buffer.from(Networks.TESTNET)),
      contractIdPreimage,
    }),
  );
  const wallet = Address.contract(hash(preimage.toXdr())).toString();
  const report = {
    network: "testnet",
    payer: payer.publicKey(),
    token,
    wallet,
    commitment: hex(commitment),
    receipts: {},
    envelopes: {},
    priorHeartbeats: [],
  };
  const amount = nativeToScVal(10000000n, { type: "i128" });
  const user = address(payer.publicKey());
  let ledger = 0;
  for (const stage of ["deploy", "fund", "heartbeat", "heartbeat", "payment"]) {
    ledger += 1;
    const heartbeat = stage === "heartbeat";
    const op =
      stage === "deploy"
        ? deploy
        : Operation.invokeContractFunction({
            contract: heartbeat ? contracts.presence.contractId : token,
            function: heartbeat ? "heartbeat" : "transfer",
            args: heartbeat
              ? [address(wallet), xdr.ScVal.scvU32(1)]
              : stage === "fund"
                ? [user, address(wallet), amount]
                : [address(wallet), user, amount],
          });
    const func = op.body.invokeHostFunctionOp.hostFunction;
    const fn = xdr.SorobanAuthorizedFunction;
    const local = stage === "deploy" || stage === "fund";
    const entry = new xdr.SorobanAuthorizationEntry({
      credentials: local
        ? xdr.SorobanCredentials.sorobanCredentialsSourceAccount()
        : xdr.SorobanCredentials.sorobanCredentialsAddressV2(
            new xdr.SorobanAddressCredentials({
              address: Address.fromString(wallet).toScAddress(),
              nonce: BigInt(ledger),
              signatureExpirationLedger: 0,
              signature: xdr.ScVal.scvVoid(),
            }),
          ),
      rootInvocation: new xdr.SorobanAuthorizedInvocation({
        function:
          stage === "deploy"
            ? fn.sorobanAuthorizedFunctionTypeCreateContractV2HostFn(func.value)
            : fn.sorobanAuthorizedFunctionTypeContractFn(func.value),
        subInvocations: [],
      }),
    });
    const auth = local
      ? entry
      : await authorizeTestnet(entry, wallet, heartbeat ? 0 : 1, 50, {
          verifier: contracts.verifier.contractId,
          commitment,
          sign: async (digest, context) => ({
            publicKey,
            signature: sign(null, digest, {
              key: neural.privateKey,
              context: Buffer.from(context),
            }),
          }),
        });
    const tx = new TransactionBuilder(account, { fee: "1000", networkPassphrase: Networks.TESTNET })
      .addOperation(Operation.invokeHostFunction({ func, auth: [auth] }))
      .setTimeout(60)
      .build();
    tx.sign(payer);
    const id = hex(tx.hash());
    if (report.receipts[stage]) report.priorHeartbeats.push(report.receipts[stage]);
    report.receipts[stage] = {
      hash: id,
      status: "SUCCESS",
      ledger,
      createdAt: ledger * 30,
      envelopeBytes: tx.toEnvelope().toXdr().length,
    };
    report.envelopes[id] = tx.toEnvelope().toXdr("base64");
  }
  return report;
}

test("every renewal stays in the contiguous signed proof and removing one breaks verification", async () => {
  const dir = mkdtempSync(join(tmpdir(), "noha-renewal-"));
  try {
    const file = join(dir, "proof.json");
    const proof = await paymentProof();
    const verify = () => {
      writeFileSync(file, JSON.stringify(proof));
      return spawnSync(process.execPath, ["packages/sdk/src/verify.mts", "--receipt", file], {
        encoding: "utf8",
        env: { ...process.env, NOHA_DEMO: "0" },
        timeout: 15000,
      });
    };
    const result = verify();
    expect(result.status, result.stderr).toBe(0);
    expect(result.stdout).toContain("Verified 5 signed testnet envelopes offline");
    delete proof.envelopes[proof.priorHeartbeats.pop().hash];
    const missing = verify();
    expect(missing.status).toBe(1);
    expect(missing.stderr).toContain("Receipt verification failed. Mismatch");
    expect(missing.stderr).not.toContain(" at ");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}, 35000);

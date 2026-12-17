import {
  Account,
  Address,
  hash,
  Keypair,
  Operation,
  TransactionBuilder,
  xdr,
} from "@stellar/stellar-sdk";
import { expect, test } from "vitest";
import {
  authorize,
  call,
  checkOperation,
  deploy,
  network,
  type Plan,
  walletId,
} from "./guarded-plan";
import { disposableFactors, hex, verifyGuarded } from "./guarded-proof";
import { checkedTransfer, toStroops } from "./transfer";

test("console transfer accepts whole cents through one test XLM and checks the StrKey", () => {
  const recipient = Keypair.random().publicKey();
  for (const amount of ["0.00", "1.01", "1", "1.0", "0.001", "1e-1", 1, null]) {
    expect(() => checkedTransfer({ recipient, amount })).toThrow();
  }
  expect(() => checkedTransfer({ recipient: "G".repeat(56), amount: "0.25" })).toThrow();
  expect(toStroops(checkedTransfer({ recipient, amount: "0.01" }))).toEqual(100_000n);
  expect(toStroops(checkedTransfer({ recipient, amount: "1.00" }))).toEqual(10_000_000n);
});

test("software Guarded factors bind the digest, role and exact rule", () => {
  const factors = disposableFactors();
  const digest = Buffer.alloc(32, 213);
  for (const rule of [0, 2, 3, 4, 8] as const) {
    const proof = factors.proof(rule, digest);
    verifyGuarded(factors.keys, rule, digest, proof);
    expect(() => verifyGuarded(factors.keys, rule, Buffer.alloc(32), proof)).toThrow();
    expect(() => verifyGuarded(factors.keys, rule === 0 ? 3 : 0, digest, proof)).toThrow();
    expect(() => verifyGuarded(disposableFactors().keys, rule, digest, proof)).toThrow();
  }
});

test("Guarded deployment, funding and direct authorization envelopes are checked offline", async () => {
  const wasm = Buffer.from("opaque fixture");
  const payer = Keypair.random().publicKey();
  const fixture = disposableFactors();
  const plan: Plan = {
    payer,
    wallet: "",
    agentUntil: 10000,
    salt: "ab".repeat(32),
    wasmHash: hex(hash(wasm)),
    keys: fixture.keys,
  };
  plan.wallet = walletId(plan);
  expect(walletId({ ...plan, salt: "fa".repeat(32) })).not.toBe(plan.wallet);
  const tx = (op: xdr.Operation) =>
    new TransactionBuilder(new Account(payer, "0"), { fee: "1000", networkPassphrase: network })
      .addOperation(op)
      .setTimeout(180)
      .build();
  checkOperation(plan, "Upload guarded", tx(Operation.uploadContractWasm({ wasm })), 1000);
  const root = (op: xdr.Operation) => {
    if (op.body.type !== "invokeHostFunction") throw Error("Missing function");
    const fn = op.body.invokeHostFunctionOp.hostFunction;
    const auth = xdr.SorobanAuthorizedFunction;
    const invocation =
      fn.type === "hostFunctionTypeCreateContractV2"
        ? auth.sorobanAuthorizedFunctionTypeCreateContractV2HostFn(fn.createContractV2)
        : fn.type === "hostFunctionTypeInvokeContract"
          ? auth.sorobanAuthorizedFunctionTypeContractFn(fn.invokeContract)
          : null;
    if (!invocation) throw Error("Missing invocation");
    return new xdr.SorobanAuthorizedInvocation({ function: invocation, subInvocations: [] });
  };
  for (const step of ["Deploy guarded", "fund"] as const) {
    const op =
      step === "Deploy guarded"
        ? deploy(plan)
        : Operation.invokeContractFunction(call(plan, "fund"));
    if (op.body.type !== "invokeHostFunction") throw Error("Missing function");
    const host = op.body.invokeHostFunctionOp;
    const entry = new xdr.SorobanAuthorizationEntry({
      rootInvocation: root(op),
      credentials: xdr.SorobanCredentials.sorobanCredentialsSourceAccount(),
    });
    const full = new xdr.Operation({
      sourceAccount: null,
      body: xdr.OperationBody.invokeHostFunction(
        new xdr.InvokeHostFunctionOp({ hostFunction: host.hostFunction, auth: [entry] }),
      ),
    });
    checkOperation(plan, step, tx(full), 1000);
  }
  for (const step of ["agent", "heartbeat", "escalate", "revoke", "sweep"] as const) {
    const op = Operation.invokeContractFunction(call(plan, step));
    const entry = new xdr.SorobanAuthorizationEntry({
      rootInvocation: root(op),
      credentials: xdr.SorobanCredentials.sorobanCredentialsAddressV2(
        new xdr.SorobanAddressCredentials({
          address: Address.fromString(plan.wallet).toScAddress(),
          nonce: 81n,
          signatureExpirationLedger: 0,
          signature: xdr.ScVal.scvVoid(),
        }),
      ),
    });
    await expect(
      authorize(plan, step === "agent" ? "heartbeat" : "agent", entry, 1012, fixture),
    ).rejects.toThrow();
    const signed = await authorize(plan, step, entry, 1012, fixture);
    checkOperation(plan, step, tx(signed), 1000);
    expect(() => checkOperation(plan, step, tx(signed), 1013)).toThrow();
    expect(() =>
      checkOperation(plan, step === "revoke" ? "agent" : "revoke", tx(signed), 1000),
    ).toThrow();
  }
});

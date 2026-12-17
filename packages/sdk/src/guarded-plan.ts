/** The guarded run has one disposable merchant, the fee payer. Values below are stroops. */
import {
  Address,
  Asset,
  authorizeEntry,
  buildAuthorizationEntryPreimage,
  hash,
  Keypair,
  Networks,
  nativeToScVal,
  Operation,
  type Transaction,
  xdr,
} from "@stellar/stellar-sdk";
import {
  type disposableFactors,
  hex,
  type PublicFactors,
  type Rule,
  struct,
  verifyGuarded,
} from "./guarded-proof.ts";
import { authDigest } from "./index.ts";

export const network = Networks.TESTNET;
export const token = Asset.native().contractId(network);
export const verifier = "CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y";
export const verifierHash = "ae3b621725a8ea128333eaf72d0c7b6c0fb605ad889ef36beabd6992a4d77293";
export const steps = [
  "Upload guarded",
  "Deploy guarded",
  "fund",
  "agent",
  "heartbeat",
  "escalate",
  "revoke",
  "sweep",
] as const;
export type Step = (typeof steps)[number];
type Call = Exclude<Step, "Upload guarded" | "Deploy guarded"> | "probe";
export interface Plan {
  payer: string;
  wallet: string;
  wasmHash: string;
  salt: string;
  agentUntil: number;
  keys: PublicFactors;
}

export function ensure(value: unknown): asserts value {
  if (!value) throw Error("Unexpected guarded testnet result");
}

const sc = xdr.ScVal;
export const address = (id: string) => Address.fromString(id).toScVal();
const i128 = (n: bigint) => nativeToScVal(n, { type: "i128" });

export function config(plan: Plan) {
  const { payer, keys, agentUntil } = plan;
  return struct({
    agent: sc.scvBytes(Keypair.fromPublicKey(keys.agent).rawPublicKey()),
    agent_limit: i128(2_000_000n),
    agent_until: sc.scvU64(BigInt(agentUntil)),
    commitment: sc.scvBytes(Buffer.from(keys.commitment, "hex")),
    daily_limit: i128(10_000_000n),
    everyday_limit: i128(5_000_000n),
    guardian: sc.scvBytes(Keypair.fromPublicKey(keys.guardian).rawPublicKey()),
    merchant: address(payer),
    owner: sc.scvBytes(Buffer.from(keys.owner, "hex")),
    token: address(token),
    verifier: address(verifier),
  });
}

export function deploy(plan: Plan) {
  return Operation.createCustomContract({
    address: Address.fromString(plan.payer),
    wasmHash: Buffer.from(plan.wasmHash, "hex"),
    salt: Buffer.from(plan.salt, "hex"),
    constructorArgs: [config(plan)],
  });
}

function host(operation: xdr.Operation) {
  const body = operation.body;
  ensure(body.type === "invokeHostFunction");
  return body.invokeHostFunctionOp.hostFunction;
}

export function walletId(plan: Plan) {
  const op = host(deploy(plan));
  ensure(op.type === "hostFunctionTypeCreateContractV2");
  const preimage = xdr.HashIdPreimage.envelopeTypeContractId(
    new xdr.HashIdPreimageContractId({
      networkId: hash(Buffer.from(network)),
      contractIdPreimage: op.createContractV2.contractIdPreimage,
    }),
  );
  return Address.contract(hash(preimage.toXdr())).toString();
}

const amounts = {
  fund: 10_000_000n,
  agent: 1_000_000n,
  escalate: 5_000_000n,
  probe: 1_000_000n,
  sweep: 4_000_000n,
};
const rules = { agent: 3, heartbeat: 0, escalate: 4, probe: 4, revoke: 8, sweep: 2 } as const;

export function call(plan: Plan, step: Call) {
  if (step === "heartbeat" || step === "revoke")
    return { contract: plan.wallet, function: step, args: [] };
  const from = step === "fund" ? plan.payer : plan.wallet;
  const to = step === "fund" ? plan.wallet : plan.payer;
  return {
    contract: token,
    function: "transfer",
    args: [address(from), address(to), i128(amounts[step])],
  };
}

function checkCall(entry: xdr.SorobanAuthorizationEntry, expected: xdr.HostFunction) {
  const invocation = entry.rootInvocation;
  const fn = invocation.function;
  ensure(
    !invocation.subInvocations.length &&
      expected.type === "hostFunctionTypeInvokeContract" &&
      fn.type === "sorobanAuthorizedFunctionTypeContractFn" &&
      fn.contractFn.equals(expected.invokeContract),
  );
}

function bound(entry: xdr.SorobanAuthorizationEntry, plan: Plan) {
  const cred = entry.credentials;
  ensure(
    cred.type === "sorobanCredentialsAddressV2" &&
      Address.fromScAddress(cred.addressV2.address).toString() === plan.wallet,
  );
  return cred.addressV2;
}

export async function authorize(
  plan: Plan,
  step: Exclude<Call, "fund">,
  entry: xdr.SorobanAuthorizationEntry,
  expires: number,
  fixture: ReturnType<typeof disposableFactors>,
) {
  const operation = call(plan, step);
  checkCall(entry, host(Operation.invokeContractFunction(operation)));
  bound(entry, plan);
  const rule = rules[step];
  const signed = await authorizeEntry(
    entry,
    async (_, payload) => ({
      signatureScVal: fixture.proof(rule, authDigest(plan.wallet, payload, [rule])),
    }),
    expires,
    network,
    plan.wallet,
  );
  checkProof(plan, rule, signed, expires);
  return Operation.invokeContractFunction({ ...operation, auth: [signed] });
}

function checkProof(plan: Plan, rule: Rule, entry: xdr.SorobanAuthorizationEntry, ledger: number) {
  const { signature, signatureExpirationLedger: expires } = bound(entry, plan);
  ensure(expires >= ledger && expires <= ledger + 24);
  const payload = hash(buildAuthorizationEntryPreimage(entry, expires, network).toXdr());
  verifyGuarded(plan.keys, rule, authDigest(plan.wallet, payload, [rule]), signature);
}

/** Check both the outer operation and its sole direct authorization before submission or archival. */
export function checkOperation(plan: Plan, step: Step, tx: Transaction, ledger: number) {
  const [op] = tx.operations;
  ensure(
    tx.source === plan.payer &&
      tx.operations.length === 1 &&
      op?.type === "invokeHostFunction" &&
      !op.source,
  );
  if (step === "Upload guarded") {
    ensure(
      op.func.type === "hostFunctionTypeUploadContractWasm" &&
        !op.auth?.length &&
        hex(hash(op.func.wasm)) === plan.wasmHash,
    );
    return;
  }
  const [entry] = op.auth ?? [];
  ensure(entry && op.auth?.length === 1 && !entry.rootInvocation.subInvocations.length);
  if (step === "Deploy guarded") {
    const fn = entry.rootInvocation.function;
    ensure(
      op.func.type === "hostFunctionTypeCreateContractV2" &&
        op.func.equals(host(deploy(plan))) &&
        entry.credentials.type === "sorobanCredentialsSourceAccount" &&
        fn.type === "sorobanAuthorizedFunctionTypeCreateContractV2HostFn" &&
        fn.createContractV2HostFn.equals(op.func.createContractV2),
    );
    return;
  }
  ensure(op.func.equals(host(Operation.invokeContractFunction(call(plan, step)))));
  checkCall(entry, op.func);
  if (step === "fund") {
    ensure(entry.credentials.type === "sorobanCredentialsSourceAccount");
  } else {
    checkProof(plan, rules[step], entry, ledger);
  }
}

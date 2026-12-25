/** The payer signs only testnet envelopes. Guarded separately authorizes each wallet call. */
import { p256 } from "@noble/curves/nist.js";
import { hkdf } from "@noble/hashes/hkdf.js";
import { sha256 } from "@noble/hashes/sha2.js";
import {
  concatBytes,
  bytesToHex as hex,
  hexToBytes,
  utf8ToBytes as utf8,
} from "@noble/hashes/utils.js";
import type { Attack } from "@noha/protocol";
import { authDigest, signatureData } from "@noha/sdk";
import {
  Address,
  Asset,
  authorizeEntry,
  hash,
  Keypair,
  Networks,
  nativeToScVal,
  Operation,
  rpc,
  StrKey,
  scValToNative,
  type Transaction,
  TransactionBuilder,
  xdr,
} from "@stellar/stellar-sdk";
import { exclusive } from "./history-cache";
import {
  Failure,
  missing,
  Refusal,
  read,
  resultCode,
  sleep,
  transportCode,
  unavailable,
  Vanished,
} from "./network";

const network = Networks.TESTNET;
const token = Asset.native().contractId(network);
const verifier = "CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y";
const verifierHash = "ae3b621725a8ea128333eaf72d0c7b6c0fb605ad889ef36beabd6992a4d77293";
const guardedHash = "f6bf2d77386b6cf0e4a67e5c1868a21342e6923a56f30b2367ee9abebab1415b";
const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 20000 });
// The helper pays every fee in free test XLM. A transaction that restores archived
// code pays a few XLM of rent, so this ceiling only stops a broken estimate.
const feeCeiling = 500_000_000n;
const sc = xdr.ScVal;
const bytes = (raw: Uint8Array) => sc.scvBytes(raw);
const address = (id: string) => Address.fromString(id).toScVal();
const amount = (n: bigint) => nativeToScVal(n, { type: "i128" });
const invoke = Operation.invokeContractFunction;
type Call = Pick<Parameters<typeof invoke>[0], "contract" | "function" | "args">;
type Rule = 0 | 1 | 3 | 8;
type Prepared = { tx: Transaction; sim: rpc.Api.SimulateTransactionSuccessResponse };
type Scenario = Attack["scenario"];

export type Keys = {
  seed: Uint8Array;
  publicKey: Uint8Array;
  sign: (digest: Uint8Array) => Uint8Array;
};
export type AccountPlan = {
  wallet: string;
  payer: string;
  commitment: string;
  verifier: string;
  merchant: string;
  agent: string;
  agentLimit: string;
  agentUntil: number;
};
export type Receipt = {
  hash: string;
  ledger: number;
  createdAt: number;
  status: "SUCCESS" | "FAILED";
  label: string;
};

function ensure(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}

/** Bid a multiple of what recent contract calls paid, between 0.0001 and 0.1 XLM. */
async function inclusionFee(multiple: bigint) {
  const stats = await server.getFeeStats().catch(() => undefined);
  const bid = multiple * BigInt(stats?.sorobanInclusionFee.p90 ?? 500);
  return String(bid < 1_000n ? 1_000n : bid > 1_000_000n ? 1_000_000n : bid);
}

/** Take the footprint, restore list and resource fee from the simulation that just ran. */
async function assemble({ tx, sim }: Prepared, multiple = 2n) {
  // The ledger refunds whatever this 20% margin does not use.
  sim.transactionData.setResourceFee((BigInt(sim.minResourceFee) * 6n) / 5n);
  const priced = TransactionBuilder.cloneFrom(tx, {
    fee: await inclusionFee(multiple),
    networkPassphrase: network,
  }).build();
  return rpc.assembleTransaction(priced, sim).build();
}

// A fresh simulation and sequence number can fix these. Anything else is final.
const outdated = new Set([
  "txINSUFFICIENT_FEE",
  "txSOROBAN_INVALID",
  "txBAD_SEQ",
  "txTOO_LATE",
  "INVOKE_HOST_FUNCTION_ENTRY_ARCHIVED",
  "INVOKE_HOST_FUNCTION_INSUFFICIENT_REFUNDABLE_FEE",
  "INVOKE_HOST_FUNCTION_RESOURCE_LIMIT_EXCEEDED",
]);

function struct(fields: Record<string, xdr.ScVal>) {
  return sc.scvMap(
    Object.entries(fields)
      .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
      .map(([name, val]) => new xdr.ScMapEntry({ key: sc.scvSymbol(name), val })),
  );
}

function role(seed: Uint8Array, purpose: string) {
  ensure(seed.length === 32, "Invalid helper key");
  return hkdf(sha256, seed, utf8(network), utf8(`noha:guarded:v1:${purpose}`), 32);
}

function helper(keys: Keys, purpose: "payer" | "agent" | "guardian") {
  return Keypair.fromRawEd25519Seed(role(keys.seed, purpose));
}

function config(plan: AccountPlan, keys: Keys) {
  // Keep the owner's ordinary route above the entire XLM supply. The independent
  // delegated route is limited to one merchant, the selected UTC budget and expiry.
  return struct({
    agent: bytes(helper(keys, "agent").rawPublicKey()),
    agent_limit: amount(BigInt(plan.agentLimit)),
    agent_until: sc.scvU64(BigInt(plan.agentUntil)),
    commitment: bytes(hexToBytes(plan.commitment)),
    daily_limit: amount((1n << 127n) - 1n),
    everyday_limit: amount((1n << 126n) - 1n),
    guardian: bytes(helper(keys, "guardian").rawPublicKey()),
    merchant: address(plan.merchant),
    owner: bytes(p256.getPublicKey(role(keys.seed, "owner"), false)),
    token: address(token),
    verifier: address(plan.verifier),
  });
}
function contract(payer: string, wasm: string, args: xdr.ScVal[] = []) {
  const operation = Operation.createCustomContract({
    address: Address.fromString(payer),
    wasmHash: hexToBytes(wasm),
    salt: hash(utf8(`noha:testnet:v1:${wasm}`)),
    constructorArgs: args,
  });
  const body = operation.body;
  ensure(body.type === "invokeHostFunction", "Invalid deployment");
  const host = body.invokeHostFunctionOp.hostFunction;
  ensure(host.type === "hostFunctionTypeCreateContractV2", "Invalid deployment arguments");
  const preimage = xdr.HashIdPreimage.envelopeTypeContractId(
    new xdr.HashIdPreimageContractId({
      networkId: hash(utf8(network)),
      contractIdPreimage: host.createContractV2.contractIdPreimage,
    }),
  );
  return { operation, id: Address.contract(hash(preimage.toXdr())).toString() };
}

export function planAccount(keys: Keys, agentLimit = 20_000_000n): AccountPlan {
  ensure(agentLimit > 0n && agentLimit < 1n << 63n, "Choose a positive agent limit.");
  const payer = helper(keys, "payer").publicKey();
  return {
    wallet: contract(payer, guardedHash).id,
    payer,
    merchant: payer,
    verifier,
    commitment: hex(hash(keys.publicKey)),
    agent: helper(keys, "agent").publicKey(),
    agentUntil: Math.floor(Date.now() / 1000) + 30 * 86400,
    agentLimit: agentLimit.toString(),
  };
}

// The existing Guarded revocation method validates this exact software ES256
// assertion and a separate Ed25519 signature. It does not use a hardware passkey.
function adminAssertion(keys: Keys, digest: Uint8Array) {
  const auth = concatBytes(hash(utf8("localhost")), new Uint8Array([5, 0, 0, 0, 1]));
  const challenge = btoa(String.fromCharCode(...digest))
    .replaceAll("+", "-")
    .replaceAll("/", "_")
    .replaceAll("=", "");
  const client = utf8(
    JSON.stringify({
      type: "webauthn.get",
      challenge,
      origin: "http://localhost:3000",
      crossOrigin: false,
    }),
  );
  const signature = p256.sign(concatBytes(auth, hash(client)), role(keys.seed, "owner"), {
    lowS: true,
    prehash: true,
  });
  return struct({
    authenticator_data: bytes(auth),
    client_data: bytes(client),
    signature: bytes(signature),
  }).toXdr();
}

function proof(keys: Keys, digest: Uint8Array, rule: Rule, control?: "forged" | "unsigned") {
  const empty = sc.scvVoid();
  let neural: xdr.ScVal = empty;
  if ((rule === 0 || rule === 1) && control !== "unsigned") {
    const signature = keys.sign(digest).slice();
    if (control === "forged") signature[0] = (signature[0] ?? 0) ^ 1;
    neural = bytes(signatureData({ publicKey: keys.publicKey, signature }));
  }
  return struct({
    agent: rule === 3 ? bytes(helper(keys, "agent").sign(digest)) : empty,
    guardian: rule === 8 ? bytes(helper(keys, "guardian").sign(digest)) : empty,
    neural,
    owner: rule === 8 ? bytes(adminAssertion(keys, digest)) : empty,
    rule: sc.scvU32(rule),
  });
}

function transfer(from: string, to: string, stroops: bigint): Call {
  ensure(
    (StrKey.isValidEd25519PublicKey(to) || StrKey.isValidContract(to)) && from !== to,
    "Enter a different G or C address on Stellar testnet.",
  );
  ensure(stroops > 0n && stroops < 1n << 127n, "Enter a positive XLM amount.");
  return {
    contract: token,
    function: "transfer",
    args: [address(from), address(to), amount(stroops)],
  };
}

async function exists(id: string, wasmHash: string) {
  const instance = await read(() => server.getContractInstance(id)).catch((error: unknown) => {
    if (missing(error)) return;
    throw error;
  });
  if (!instance) return false;
  ensure(
    instance.executable.type === "contractExecutableWasm" &&
      hex(instance.executable.value.value) === wasmHash,
    "Unexpected contract code on testnet. Signing stopped.",
  );
  return true;
}

export class Testnet {
  private plan: AccountPlan;
  private keys: Keys;
  private record: (receipt: Receipt) => void | Promise<void>;
  private progress: (message: string) => void;

  constructor(
    plan: AccountPlan,
    keys: Keys,
    onReceipt: (receipt: Receipt) => void | Promise<void>,
    onProgress = (_text: string) => {},
  ) {
    const expected = planAccount(keys, BigInt(plan.agentLimit));
    ensure(
      expected.payer === plan.payer &&
        expected.wallet === plan.wallet &&
        expected.commitment === plan.commitment &&
        expected.agent === plan.agent &&
        expected.merchant === plan.merchant &&
        (plan.verifier === verifier || plan.verifier === contract(plan.payer, verifierHash).id),
      "Wallet and signing keys do not match.",
    );
    this.plan = plan;
    this.keys = keys;
    this.record = onReceipt;
    this.progress = onProgress;
  }

  private async networkCheck() {
    const info = await read(() => server.getNetwork());
    if (info.passphrase !== network)
      throw new Failure(
        "The RPC did not answer as Stellar testnet, so nothing was signed. Reload the page and try again.",
        `PASSPHRASE_MISMATCH · ${info.passphrase}`,
      );
    if (!(Number(info.protocolVersion) >= 30))
      throw new Failure(
        "Testnet does not support ML-DSA signatures right now, so nothing was signed. Try again later.",
        `PROTOCOL_VERSION · ${info.protocolVersion}`,
      );
  }

  /** Look twice before reporting a reset, because one RPC node can trail the others. */
  async present() {
    if (await exists(this.plan.wallet, guardedHash)) return true;
    await sleep(6000);
    return exists(this.plan.wallet, guardedHash);
  }

  private async attached() {
    if (!(await this.present())) throw new Vanished();
  }

  private async draft(op: xdr.Operation) {
    const payer = await read(() => server.getAccount(this.plan.payer));
    return new TransactionBuilder(payer, { fee: "1000", networkPassphrase: network })
      .addOperation(op)
      .setTimeout(240)
      .build();
  }

  private async simulate(op: xdr.Operation, mode: "record" | "enforce" = "record") {
    const tx = await this.draft(op);
    const sim = await read(() => server.simulateTransaction(tx, undefined, mode, true));
    if (rpc.Api.isSimulationError(sim) || !sim.result)
      throw new Failure(
        "Testnet simulation failed. Check the account, balance and spending rules.",
        "error" in sim ? sim.error.split("\n")[0].slice(0, 160) : "SIMULATION_EMPTY",
      );
    return { tx, sim, result: sim.result };
  }

  /**
   * Send what `prepare` simulates, and prepare once more if Stellar found it outdated.
   * One helper pays for the wallet, so hold its sequence number until a ledger answers.
   */
  private broadcast(
    label: string,
    prepare: () => Promise<Prepared>,
    expected: Receipt["status"] = "SUCCESS",
  ): Promise<Receipt> {
    return exclusive(async () => {
      try {
        return await this.transmit(label, await assemble(await prepare()), expected);
      } catch (error) {
        if (!(error instanceof Refusal && outdated.has(error.result))) throw error;
        this.progress(`${label} · network changed, simulating again`);
        await sleep(1500);
        return this.transmit(label, await assemble(await prepare(), 20n), expected);
      }
    }, `noha-payer-${this.plan.payer}`);
  }

  private async transmit(
    label: string,
    tx: Transaction,
    expected: Receipt["status"],
  ): Promise<Receipt> {
    ensure(
      tx.source === this.plan.payer && tx.networkPassphrase === network,
      "Unexpected network or transaction source. Nothing was signed.",
    );
    if (BigInt(tx.fee) > feeCeiling)
      throw new Failure(
        "Testnet quoted an unusually high fee, so nothing was signed. Try again in a few minutes.",
        `${label} · FEE ${tx.fee} stroops`,
      );
    tx.sign(helper(this.keys, "payer"));
    const id = hex(tx.hash());
    this.progress(`${label} · waiting for a ledger`);
    await this.deliver(label, tx, id);
    const deadline = Date.now() + 90_000;
    for (let i = 1; i <= 30 && Date.now() < deadline; i++) {
      await sleep(1800);
      // The ledger may already hold this transaction, so a failed read proves nothing.
      const result = await server.getTransaction(id).catch(() => undefined);
      if (!result || result.status === "NOT_FOUND") {
        if (i % 8 === 0) await server.sendTransaction(tx).catch(() => undefined);
        continue;
      }
      ensure(tx.toEnvelope().equals(result.envelopeXdr), "Unexpected ledger envelope.");
      const receipt: Receipt = {
        label,
        hash: id,
        ledger: result.ledger,
        createdAt: Number(result.createdAt),
        status: result.status,
      };
      await this.record(receipt);
      const code = resultCode(result.resultXdr);
      // An attack counts as blocked only if the contract itself rejected the call.
      const blocked = code === "INVOKE_HOST_FUNCTION_TRAPPED";
      if (receipt.status === expected && (expected === "SUCCESS" || blocked)) return receipt;
      if (receipt.status === "FAILED") throw new Refusal(label, code);
      throw new Failure(
        "Testnet accepted a transaction it should have refused. Check it on Stellar Expert.",
        `${label} · ${id}`,
        false,
      );
    }
    throw new Failure(
      "Stellar has not confirmed this transaction yet. It can still go through, so check History before you try again.",
      `PENDING · ${id}`,
      false,
    );
  }

  /**
   * Hand over one signed envelope. Repeat only that envelope: a fresh sequence number after
   * a lost response could pay twice.
   */
  private async deliver(label: string, tx: Transaction, id: string) {
    let lost = false;
    let code = "";
    for (let i = 1; i <= 4; i++) {
      const sent = await server.sendTransaction(tx).catch((error: unknown) => {
        code = transportCode(error);
        // Only a rate limiter surely answered before the transaction reached Stellar.
        lost ||= code !== "HTTP 429";
      });
      if (sent && sent.status !== "TRY_AGAIN_LATER") {
        ensure(sent.hash === id, "Unexpected transaction hash.");
        // After a lost response, an error can mean that the first copy already landed.
        if (sent.status === "ERROR" && !lost)
          throw new Refusal(label, resultCode(sent.errorResult));
        return;
      }
      if (sent) code = sent.status;
      await sleep(1200 * i);
    }
    if (lost) return;
    if (code === "HTTP 429") throw unavailable(code);
    throw new Failure(
      "Stellar testnet is busy and did not take this transaction. No funds left your wallet. Try again in a minute.",
      `${label} · ${code}`,
    );
  }

  private setup(label: string, op: xdr.Operation) {
    this.progress(label);
    return this.broadcast(label, () => this.sponsored(op));
  }

  private async sponsored(op: xdr.Operation) {
    const { tx, sim, result } = await this.simulate(op);
    // Deployment and top-ups are signed by the helper alone. Verify that the
    // simulator did not append a nested operation under that authorization.
    if (op.body.type === "invokeHostFunction") {
      const host = op.body.invokeHostFunctionOp.hostFunction;
      if (host.type === "hostFunctionTypeUploadContractWasm") {
        ensure(!result.auth.length, "Unexpected upload authorization.");
      } else {
        const [entry] = result.auth;
        const fn = entry?.rootInvocation.function;
        ensure(
          entry &&
            result.auth.length === 1 &&
            entry.credentials.type === "sorobanCredentialsSourceAccount" &&
            !entry.rootInvocation.subInvocations.length &&
            ((fn?.type === "sorobanAuthorizedFunctionTypeContractFn" &&
              host.type === "hostFunctionTypeInvokeContract" &&
              fn.contractFn.equals(host.invokeContract)) ||
              (fn?.type === "sorobanAuthorizedFunctionTypeCreateContractV2HostFn" &&
                host.type === "hostFunctionTypeCreateContractV2" &&
                fn.createContractV2HostFn.equals(host.createContractV2))),
          "Unexpected helper authorization.",
        );
      }
    }
    return { tx, sim };
  }

  private async ensureWasm(name: string, digest: string) {
    const present = await read(() => server.getContractWasmByHash(hexToBytes(digest))).catch(
      (error: unknown) => {
        if (missing(error)) return;
        throw error;
      },
    );
    if (present && hex(hash(present)) === digest) return;
    const response = await fetch(`/wasm/${name}.wasm`, { redirect: "error" }).catch(() => null);
    if (!response?.ok)
      throw new Failure(
        "Could not load the contract code from this site. Check your connection, then try again.",
        `${name}.wasm · ${response ? `HTTP ${response.status}` : "UNREACHABLE"}`,
      );
    const wasm = new Uint8Array(await response.arrayBuffer());
    ensure(hex(hash(wasm)) === digest, "Release checksum mismatch.");
    await this.setup(`Upload ${name}`, Operation.uploadContractWasm({ wasm }));
  }

  private async ensurePayer() {
    const key = xdr.LedgerKey.account(
      new xdr.LedgerKeyAccount({ accountId: helper(this.keys, "payer").xdrPublicKey() }),
    );
    const funded = async () =>
      (await read(() => server.getLedgerEntries(key))).entries.length === 1;
    if (await funded()) return;
    this.progress("Requesting test XLM from Friendbot");
    let code = "";
    for (let i = 1; i <= 3; i++) {
      code = await fetch(`https://friendbot.stellar.org/?addr=${this.plan.payer}`, {
        signal: AbortSignal.timeout(25_000),
        redirect: "error",
      }).then(({ status }) => `HTTP ${status}`, transportCode);
      if (await funded()) return;
      await sleep(1500 * i);
      if (await funded()) return;
    }
    throw new Failure(
      "Friendbot, the testnet faucet, could not fund your helper. Your account plan is saved. Try again in a few minutes.",
      `Friendbot · ${code}`,
    );
  }

  async create() {
    this.progress("Checking Stellar testnet");
    await this.networkCheck();
    await this.ensurePayer();
    let receipt: Receipt | undefined;
    if (!(await exists(this.plan.verifier, verifierHash))) {
      // Following a testnet reset redeploy checksummed code under this payer.
      const replacement = contract(this.plan.payer, verifierHash);
      if (!(await exists(replacement.id, verifierHash))) {
        await this.ensureWasm("mldsa_verifier", verifierHash);
        await this.setup("Deploy verifier", replacement.operation);
      }
      this.plan.verifier = replacement.id;
    }
    if (await exists(this.plan.wallet, guardedHash)) {
      // A lost confirmation can leave the saved plan with an older expiry than the ledger.
      this.plan.agentUntil = Number(scValToNative(await this.view("config")).agent_until);
    } else {
      // The contract refuses a delegation that has already ended.
      const now = Math.floor(Date.now() / 1000);
      if (this.plan.agentUntil < now + 3600) this.plan.agentUntil = now + 30 * 86400;
      await this.ensureWasm("noha_guarded", guardedHash);
      const deployment = contract(this.plan.payer, guardedHash, [config(this.plan, this.keys)]);
      receipt = await this.setup("Create smart account", deployment.operation);
    }
    await this.state();
    return receipt;
  }

  private async view(method: "config" | "state") {
    const call = invoke({ contract: this.plan.wallet, function: method, args: [] });
    return (await this.simulate(call)).result.retval;
  }

  async state() {
    await this.attached();
    const [installed, current, checked] = await Promise.all([
      this.view("config"),
      this.view("state"),
      exists(this.plan.verifier, verifierHash),
    ]);
    ensure(
      checked && installed.equals(config(this.plan, this.keys)),
      "Testnet account does not match this vault.",
    );
    const state = scValToNative(current);
    return {
      agentSpent: String(state.agent_spent),
      spent: String(state.spent),
      heartbeat: Number(state.heartbeat ?? 0),
      revoked: Boolean(state.revoked),
      agentLimit: this.plan.agentLimit,
      agentUntil: this.plan.agentUntil,
    };
  }

  async fund() {
    await this.networkCheck();
    await this.ensurePayer();
    await this.state();
    return this.setup(
      "Friendbot deposit",
      invoke(transfer(this.plan.payer, this.plan.wallet, 100_000_000n)),
    );
  }
  private async signed(call: Call, rule: Rule, control?: "forged" | "unsigned", lifetime = 24) {
    const operation = invoke(call);
    const { sim, result } = await this.simulate(operation);
    const [entry] = result.auth;
    const fn = entry?.rootInvocation.function;
    const body = operation.body;
    ensure(body.type === "invokeHostFunction", "Invalid operation");
    const host = body.invokeHostFunctionOp.hostFunction;
    ensure(
      entry &&
        result.auth.length === 1 &&
        !entry.rootInvocation.subInvocations.length &&
        entry.credentials.type === "sorobanCredentialsAddressV2" &&
        Address.fromScAddress(entry.credentials.addressV2.address).toString() ===
          this.plan.wallet &&
        fn?.type === "sorobanAuthorizedFunctionTypeContractFn" &&
        host.type === "hostFunctionTypeInvokeContract" &&
        fn.contractFn.equals(host.invokeContract),
      "Authorization does not match the reviewed request.",
    );
    const sign = async (fault?: "forged" | "unsigned") => {
      const signed = await authorizeEntry(
        entry,
        async (_, payload) => ({
          signatureScVal: proof(
            this.keys,
            authDigest(this.plan.wallet, payload, [rule]),
            rule,
            fault,
          ),
        }),
        sim.latestLedger + lifetime,
        network,
        this.plan.wallet,
      );
      return invoke({ ...call, auth: [signed] });
    };
    const op = await sign();
    const valid = await this.simulate(op, "enforce");
    // Invalid authorizations cannot simulate. Reuse the verified resource footprint,
    // keeping the invocation and nonce unchanged, and submit only the negative control.
    const tx = control ? await this.draft(await sign(control)) : valid.tx;
    return { op, sim: valid.sim, tx };
  }

  private async submit(label: string, call: Call, rule: Rule) {
    this.progress(label);
    await Promise.all([this.networkCheck(), this.attached()]);
    return this.broadcast(label, () => this.signed(call, rule));
  }

  private pulse(): Call {
    return { contract: this.plan.wallet, function: "heartbeat", args: [] };
  }

  heartbeat() {
    return this.submit("Heartbeat", this.pulse(), 0);
  }

  async send(to: string, stroops: bigint) {
    const call = transfer(this.plan.wallet, to, stroops);
    if (StrKey.isValidEd25519PublicKey(to)) {
      const recipient = await fetch(`https://horizon-testnet.stellar.org/accounts/${to}`, {
        signal: AbortSignal.timeout(5500),
        redirect: "error",
      }).catch(() => null);
      if (!recipient?.ok) {
        const key = xdr.LedgerKey.account(
          new xdr.LedgerKeyAccount({ accountId: Keypair.fromPublicKey(to).xdrPublicKey() }),
        );
        const accounts = await read(() => server.getLedgerEntries(key));
        ensure(
          accounts.entries.length === 1,
          "Activate that G address on Stellar testnet before sending.",
        );
      }
    }
    await this.heartbeat();
    return this.submit("Send XLM", call, 1);
  }

  async agentPay(stroops: bigint) {
    const { agentSpent, agentLimit, revoked, agentUntil } = await this.state();
    ensure(!revoked && agentUntil > Date.now() / 1000, "The delegated agent is no longer active.");
    ensure(
      BigInt(agentSpent) + stroops <= BigInt(agentLimit),
      "This would exceed the agent's daily allowance.",
    );
    return this.submit("Agent payment", transfer(this.plan.wallet, this.plan.merchant, stroops), 3);
  }

  revoke() {
    return this.submit(
      "Revoke agent",
      { contract: this.plan.wallet, function: "revoke", args: [] },
      8,
    );
  }

  async attack(scenario: Scenario): Promise<Receipt> {
    await Promise.all([this.networkCheck(), this.attached()]);
    const label = `Attack Lab · ${scenario}`;
    let prepare: () => Promise<Prepared>;
    if (scenario === "stale_heartbeat") {
      const heartbeat = await this.heartbeat();
      const { op, sim } = await this.signed(
        transfer(this.plan.wallet, this.plan.payer, 1n),
        1,
        undefined,
        100,
      );
      const deadline = Date.now() + 135_000;
      for (;;) {
        const latest = await read(() => server.getLatestLedger());
        const remaining = heartbeat.createdAt + 91 - Number(latest.closeTime);
        if (remaining <= 0) break;
        ensure(Date.now() < deadline, "Testnet ledger time did not advance.");
        this.progress(`Waiting for presence to expire · ${remaining}s`);
        await sleep(3500);
      }
      const tx = await this.draft(op);
      const stale = await read(() => server.simulateTransaction(tx, undefined, "enforce", true));
      ensure(
        rpc.Api.isSimulationError(stale) && (await this.state()).heartbeat === heartbeat.createdAt,
        "Presence changed while waiting. No stale transfer was submitted.",
      );
      prepare = async () => ({ tx: await this.draft(op), sim });
    } else if (scenario === "signature_replay") {
      // Consume the nonce using a harmless heartbeat. Replay its identical signed
      // credentials with a fresh payer sequence. Neither operation moves funds.
      const { op, sim } = await this.signed(this.pulse(), 0);
      prepare = async () => ({ tx: await this.draft(op), sim });
      await this.broadcast("Heartbeat", prepare);
    } else {
      prepare = () =>
        this.signed(this.pulse(), 0, scenario === "forged_signature" ? "forged" : "unsigned");
    }
    return this.broadcast(label, prepare, "FAILED");
  }
}

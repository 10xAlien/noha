/**
 * An in-memory Stellar testnet behind `fetch`, for tests only. It answers the JSON-RPC
 * calls the wallet makes, so failures travel through the real SDK client. It checks every
 * authorization the way the guarded contract does, and Node's own ML-DSA verifies the signatures.
 */
import { createPublicKey, verify } from "node:crypto";
import { readFileSync } from "node:fs";
import {
  Address,
  Asset,
  buildAuthorizationEntryPreimage,
  hash,
  Keypair,
  Networks,
  nativeToScVal,
  StrKey,
  scValToNative,
  type Transaction,
  TransactionBuilder,
  xdr,
} from "@stellar/stellar-sdk";
import { authDigest } from "../packages/sdk/src/index";

type Contract = {
  wasm: string;
  archived: boolean;
  config?: xdr.ScVal;
  heartbeat?: number;
  agentSpent?: bigint;
  revoked?: boolean;
};
type Outcome = xdr.InvokeHostFunctionResult;
type Closed = { tx: Transaction; ledger: number; at: number; outcome: Outcome; value: xdr.ScVal };
type Event = {
  id: string;
  ledger: number;
  at: number;
  hash: string;
  topic: string[];
  value: string;
};
type Transfer = { from: string; to: string; amount: bigint };
/** What a wallet has to authorize, and what it moves when it is a payment. */
type Guarded = { account: string; name: string; payment?: Transfer };
// biome-ignore lint/suspicious/noExplicitAny: raw JSON-RPC parameters
type Params = any;

const sc = xdr.ScVal;
const base64 = (value: { toXdr(format: "base64"): string }) => value.toXdr("base64");
const hex = (bytes: Uint8Array) => Buffer.from(bytes).toString("hex");
const release = (name: string) => new Uint8Array(readFileSync(`contracts/release/${name}.wasm`));

export const verifier = "CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y";
export const wasm = {
  mldsa_verifier: release("mldsa_verifier"),
  noha_guarded: release("noha_guarded"),
};
const token = Asset.native().contractId(Networks.TESTNET);
/** DER prefix of an ML-DSA-44 public key. */
const spki = Buffer.from("30820532300b06096086480165030403110382052100", "hex");
const digest = {
  verifier: hex(hash(wasm.mldsa_verifier)),
  guarded: hex(hash(wasm.noha_guarded)),
};

function encodeResult(result: xdr.TransactionResultResult) {
  return base64(
    new xdr.TransactionResult({ feeCharged: 0n, result, ext: xdr.TransactionResultExt.v0() }),
  );
}

export const reply = (result: unknown) =>
  new Response(JSON.stringify({ jsonrpc: "2.0", id: 1, result }));

export class FakeTestnet {
  ledger = 6_442_000;
  now = Math.floor(Date.now() / 1000);
  passphrase: string = Networks.TESTNET;
  friendbot = true;
  /** What testnet charged on 2026-12-25, with and without the archived Wasm. */
  fees = { live: 124_859n, archived: 22_518_594n };
  accounts = new Map<string, bigint>();
  code = new Map<string, { bytes: Uint8Array; archived: boolean }>();
  contracts = new Map<string, Contract>();
  /** Native XLM held by smart accounts, in stroops. */
  balances = new Map<string, bigint>();
  events: Event[] = [];
  calls: string[] = [];
  sent: Transaction[] = [];
  /** Answer the nth call of a method in place of the ledger, or never answer it. */
  intercept?: (method: string, nth: number) => Response | Error | "hang" | undefined;
  /** Accept the nth submission, then drop the connection before the reply. */
  lose?: (nth: number) => boolean;
  /** Refuse the nth submitted transaction before it reaches a ledger. */
  refuse?: (nth: number) => xdr.TransactionResultResult | undefined;
  private pending = new Map<string, Transaction>();
  private closed = new Map<string, Closed>();
  private nonces = new Set<bigint>();

  constructor({ archived = false, deployed = true } = {}) {
    if (!deployed) return;
    this.code.set(digest.verifier, { bytes: wasm.mldsa_verifier, archived });
    this.code.set(digest.guarded, { bytes: wasm.noha_guarded, archived });
    this.contracts.set(verifier, { wasm: digest.verifier, archived });
  }

  /** Erase every entry and start counting ledgers again, like a testnet reset. */
  reset() {
    for (const store of [
      this.accounts,
      this.code,
      this.contracts,
      this.balances,
      this.pending,
      this.closed,
    ])
      store.clear();
    this.events = [];
    this.ledger = 1_000;
  }

  /** Someone else pays this wallet. */
  deposit(from: string, to: string, amount: bigint) {
    this.close();
    this.move({ from, to, amount }, hex(hash(`deposit ${this.ledger}`)));
  }

  private close() {
    this.ledger += 1;
    this.now += 5;
  }

  private move({ from, to, amount }: Transfer, id: string) {
    for (const [account, change] of [
      [from, -amount],
      [to, amount],
    ] as const)
      if (StrKey.isValidContract(account))
        this.balances.set(account, (this.balances.get(account) ?? 0n) + change);
    this.emit("transfer", [from, to], amount, id);
  }

  private emit(name: string, accounts: string[], amount: bigint, id: string) {
    this.events.push({
      id: `${String(this.ledger).padStart(12, "0")}-${String(this.events.length).padStart(10, "0")}`,
      ledger: this.ledger,
      at: this.now,
      hash: id,
      topic: [sc.scvSymbol(name), ...accounts.map((a) => Address.fromString(a).toScVal())].map(
        base64,
      ),
      value: base64(nativeToScVal(amount, { type: "i128" })),
    });
  }

  fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const request = new Request(
      new URL(input instanceof Request ? input.url : input, "http://noha.test"),
      init,
    );
    const url = new URL(request.url);
    const method =
      url.hostname === "soroban-testnet.stellar.org"
        ? JSON.parse(await request.clone().text()).method
        : url.hostname === "friendbot.stellar.org"
          ? "/friendbot"
          : url.pathname;
    this.calls.push(method);
    const params = method in this ? JSON.parse(await request.text()).params : undefined;
    const fault = this.intercept?.(method, this.count(method));
    if (fault === "hang")
      return new Promise((_, reject) => {
        const stop = () => reject(request.signal.reason);
        if (request.signal.aborted) stop();
        else request.signal.addEventListener("abort", stop);
      });
    if (fault instanceof Error) throw fault;
    if (fault) return fault;
    if (method === "/friendbot") return this.fund(url.searchParams.get("addr") ?? "");
    const holder = /^\/accounts\/(G[A-Z2-7]{55})$/.exec(url.pathname)?.[1];
    if (holder) return new Response("{}", { status: this.accounts.has(holder) ? 200 : 404 });
    const file = /^\/wasm\/(mldsa_verifier|noha_guarded)\.wasm$/.exec(url.pathname)?.[1];
    if (file) return new Response(wasm[file as keyof typeof wasm]);
    if (!(method in this)) throw TypeError(`Unexpected request: ${method}`);
    const result = (this as unknown as Record<string, (params: Params) => unknown>)[method]?.(
      params,
    );
    if (method === "sendTransaction" && this.lose?.(this.count(method)))
      throw TypeError("fetch failed");
    return reply(result);
  };

  count(method: string) {
    return this.calls.filter((name) => name === method).length;
  }

  private fund(address: string) {
    if (!this.friendbot) return new Response("Service unavailable", { status: 503 });
    if (this.accounts.has(address)) return new Response("{}", { status: 400 });
    this.accounts.set(address, BigInt(this.ledger) << 32n);
    return new Response("{}");
  }

  getNetwork() {
    return { passphrase: this.passphrase, protocolVersion: 30 };
  }

  getHealth() {
    return { status: "healthy", latestLedger: this.ledger, oldestLedger: 1 };
  }

  getEvents({ startLedger = 0, endLedger = Infinity, filters }: Params) {
    const wanted: string[][] = filters.flatMap((filter: Params) => filter.topics);
    const events = this.events
      .filter(({ ledger }) => ledger >= startLedger && ledger < endLedger)
      .filter(({ topic }) =>
        wanted.some((want) => want.every((t, i) => t === "*" || t === "**" || t === topic[i])),
      )
      .map(({ id, ledger, at, hash, topic, value }) => ({
        id,
        ledger,
        topic,
        value,
        type: "contract",
        contractId: token,
        txHash: hash,
        ledgerClosedAt: new Date(at * 1000).toISOString(),
        transactionIndex: 1,
        operationIndex: 0,
        inSuccessfulContractCall: true,
      }));
    return { events, cursor: "0", latestLedger: this.ledger, oldestLedger: 1 };
  }

  /** Every look at the clock lets one ledger close, so waiting for it ends. */
  getLatestLedger() {
    this.close();
    const zero = new Uint8Array(32);
    const header = new xdr.LedgerHeader({
      ledgerVersion: 30,
      previousLedgerHash: zero,
      scpValue: new xdr.StellarValue({
        txSetHash: zero,
        closeTime: BigInt(this.now),
        upgrades: [],
        ext: xdr.StellarValueExt.stellarValueBasic(),
      }),
      txSetResultHash: zero,
      bucketListHash: zero,
      ledgerSeq: this.ledger,
      totalCoins: 0n,
      feePool: 0n,
      inflationSeq: 0,
      idPool: 0n,
      baseFee: 100,
      baseReserve: 5_000_000,
      maxTxSetSize: 100,
      skipList: [zero, zero, zero, zero],
      ext: xdr.LedgerHeaderExt.v0(),
    });
    const metadata = xdr.LedgerCloseMeta.v0(
      new xdr.LedgerCloseMetaV0({
        ledgerHeader: new xdr.LedgerHeaderHistoryEntry({
          hash: zero,
          header,
          ext: xdr.LedgerHeaderHistoryEntryExt.v0(),
        }),
        txSet: new xdr.TransactionSet({ previousLedgerHash: zero, txs: [] }),
        txProcessing: [],
        upgradesProcessing: [],
        scpInfo: [],
      }),
    );
    return {
      id: hex(zero),
      sequence: this.ledger,
      protocolVersion: 30,
      closeTime: String(this.now),
      headerXdr: base64(header),
      metadataXdr: base64(metadata),
    };
  }

  getFeeStats() {
    return { sorobanInclusionFee: { p90: "100" }, latestLedger: this.ledger };
  }

  getLedgerEntries({ keys }: { keys: string[] }) {
    const entries = keys.flatMap((key) => {
      const found = this.entry(xdr.LedgerKey.fromXdr(key, "base64"));
      if (!found) return [];
      const { data, archived } = found;
      const liveUntilLedgerSeq = archived ? 0 : this.ledger + 120_960;
      return [{ key, xdr: base64(data), lastModifiedLedgerSeq: 1, liveUntilLedgerSeq }];
    });
    return { entries, latestLedger: this.ledger };
  }

  private entry(key: xdr.LedgerKey) {
    if (key.type === "account") {
      const accountId = key.account.accountId;
      const seqNum = this.accounts.get(
        Address.fromScAddress(xdr.ScAddress.scAddressTypeAccount(accountId)).toString(),
      );
      if (seqNum === undefined) return;
      const data = xdr.LedgerEntryData.account(
        new xdr.AccountEntry({
          accountId,
          balance: 100_000_000_000n,
          seqNum,
          numSubEntries: 0,
          inflationDest: null,
          flags: 0,
          homeDomain: "",
          thresholds: new Uint8Array([1, 0, 0, 0]),
          signers: [],
          ext: xdr.AccountEntryExt.v0(),
        }),
      );
      return { data, archived: false };
    }
    if (key.type === "contractCode") {
      const id = hex(key.contractCode.hash.value);
      const found = this.code.get(id);
      if (!found) return;
      const data = xdr.LedgerEntryData.contractCode(
        new xdr.ContractCodeEntry({
          ext: xdr.ContractCodeEntryExt.v0(),
          hash: hexBytes(id),
          code: found.bytes,
        }),
      );
      return { data, archived: found.archived };
    }
    if (key.type === "contractData") {
      const contract = key.contractData.contract;
      const id = Address.fromScAddress(contract).toString();
      if (id === token) {
        const [, holder] = scValToNative(key.contractData.key);
        const amount = this.balances.get(holder);
        if (amount === undefined) return;
        const data = xdr.LedgerEntryData.contractData(
          new xdr.ContractDataEntry({
            ext: xdr.ExtensionPoint.v0(),
            contract,
            key: key.contractData.key,
            durability: xdr.ContractDataDurability.persistent,
            val: nativeToScVal(
              { amount, authorized: true, clawback: false },
              {
                type: { amount: ["symbol", "i128"], authorized: ["symbol"], clawback: ["symbol"] },
              },
            ),
          }),
        );
        return { data, archived: false };
      }
      const found = this.contracts.get(id);
      if (!found) return;
      const data = xdr.LedgerEntryData.contractData(
        new xdr.ContractDataEntry({
          ext: xdr.ExtensionPoint.v0(),
          contract,
          key: sc.scvLedgerKeyContractInstance(),
          durability: xdr.ContractDataDurability.persistent,
          val: sc.scvContractInstance(
            new xdr.ScContractInstance({
              executable: xdr.ContractExecutable.contractExecutableWasm(hexBytes(found.wasm)),
              storage: null,
            }),
          ),
        }),
      );
      return { data, archived: found.archived };
    }
  }

  private touch(key: xdr.LedgerKey) {
    if (key.type === "contractCode") return this.code.get(hex(key.contractCode.hash.value));
    if (key.type === "contractData")
      return this.contracts.get(Address.fromScAddress(key.contractData.contract).toString());
  }

  private call(tx: Transaction) {
    const [op] = tx.operations;
    if (op?.type !== "invokeHostFunction") throw Error("Expected a contract call");
    const instance = (id: string) =>
      xdr.LedgerKey.contractData(
        new xdr.LedgerKeyContractData({
          contract: Address.fromString(id).toScAddress(),
          key: sc.scvLedgerKeyContractInstance(),
          durability: xdr.ContractDataDurability.persistent,
        }),
      );
    const code = (id: string) =>
      xdr.LedgerKey.contractCode(new xdr.LedgerKeyContractCode({ hash: hexBytes(id) }));
    const { func } = op;
    if (func.type === "hostFunctionTypeCreateContractV2") {
      const { contractIdPreimage, executable, constructorArgs } = func.createContractV2;
      if (executable.type !== "contractExecutableWasm") throw Error("Expected Wasm");
      const id = Address.contract(
        hash(
          xdr.HashIdPreimage.envelopeTypeContractId(
            new xdr.HashIdPreimageContractId({
              networkId: hash(new TextEncoder().encode(Networks.TESTNET)),
              contractIdPreimage,
            }),
          ).toXdr(),
        ),
      ).toString();
      const wasmHash = hex(executable.wasmHash.value);
      const until = constructorArgs[0] && scValToNative(constructorArgs[0]).agent_until;
      const expired = until !== undefined && Number(until) <= this.now;
      return {
        keys: [instance(id), code(wasmHash)],
        missing: !this.code.has(wasmHash) || this.contracts.has(id) || expired,
        authorized:
          xdr.SorobanAuthorizedFunction.sorobanAuthorizedFunctionTypeCreateContractV2HostFn(
            func.createContractV2,
          ),
        value: Address.fromString(id).toScVal(),
        apply: () => {
          this.contracts.set(id, { wasm: wasmHash, archived: false, config: constructorArgs[0] });
        },
      };
    }
    if (func.type === "hostFunctionTypeUploadContractWasm") {
      const id = hex(hash(func.wasm));
      return {
        keys: [code(id)],
        missing: false,
        value: sc.scvBytes(hexBytes(id)),
        apply: () => this.code.set(id, { bytes: func.wasm, archived: false }),
      };
    }
    if (func.type !== "hostFunctionTypeInvokeContract") throw Error("Unexpected host function");
    const target = Address.fromScAddress(func.invokeContract.contractAddress).toString();
    const name = func.invokeContract.functionName.toString();
    const wallet = this.contracts.get(target);
    let payment: Transfer | undefined;
    if (target === token && name === "transfer") {
      const [from, to, amount] = func.invokeContract.args.map((arg) => scValToNative(arg));
      payment = { from, to, amount };
    }
    const signer = payment ? payment.from : target;
    const short = payment && StrKey.isValidContract(signer) && !this.covers(payment);
    const state = nativeToScVal(
      {
        agent_spent: wallet?.agentSpent ?? 0n,
        spent: 0n,
        revoked: wallet?.revoked ?? false,
        heartbeat: wallet?.heartbeat ?? null,
      },
      {
        type: Object.fromEntries(
          ["agent_spent", "spent", "revoked", "heartbeat"].map((k) => [k, ["symbol", null]]),
        ),
      },
    );
    const read = name === "config" ? wallet?.config : name === "state" ? state : undefined;
    return {
      keys: [instance(target)],
      missing: payment ? short : !wallet,
      authorized: read
        ? undefined
        : xdr.SorobanAuthorizedFunction.sorobanAuthorizedFunctionTypeContractFn(
            func.invokeContract,
          ),
      guarded:
        !read && StrKey.isValidContract(signer) ? { account: signer, name, payment } : undefined,
      value: read ?? sc.scvVoid(),
      apply: (id: string) => {
        if (payment) {
          const agent =
            scValToNative(
              op.auth?.[0]?.credentials.type === "sorobanCredentialsAddressV2"
                ? op.auth[0].credentials.addressV2.signature
                : sc.scvVoid(),
            )?.rule === 3;
          const payer = this.contracts.get(payment.from);
          if (agent && payer) payer.agentSpent = (payer.agentSpent ?? 0n) + payment.amount;
          this.move(payment, id);
        } else if (wallet && name === "heartbeat") wallet.heartbeat = this.now;
        else if (wallet && name === "revoke") wallet.revoked = true;
      },
    };
  }

  private covers({ from, amount }: Transfer) {
    return (this.balances.get(from) ?? 0n) >= amount;
  }

  /** The guarded contract's own checks: one route per rule, one use per nonce. */
  private permits(tx: Transaction, { account, name, payment }: Guarded): boolean {
    const [op] = tx.operations;
    const entry = op?.type === "invokeHostFunction" ? op.auth?.[0] : undefined;
    const wallet = this.contracts.get(account);
    if (entry?.credentials.type !== "sorobanCredentialsAddressV2" || !wallet?.config) return false;
    const { address, nonce, signature, signatureExpirationLedger } = entry.credentials.addressV2;
    if (
      Address.fromScAddress(address).toString() !== account ||
      this.nonces.has(nonce) ||
      signatureExpirationLedger < this.ledger
    )
      return false;
    const proof = scValToNative(signature);
    const config = scValToNative(wallet.config);
    const payload = hash(
      buildAuthorizationEntryPreimage(entry, signatureExpirationLedger, Networks.TESTNET).toXdr(),
    );
    const message = authDigest(account, payload, [proof.rule]);
    const signed = (key: Uint8Array, value?: Uint8Array) =>
      !!value && Keypair.fromPublicKey(StrKey.encodeEd25519PublicKey(key)).verify(message, value);
    const fresh = wallet.heartbeat !== undefined && this.now - wallet.heartbeat <= 90;
    if (proof.rule === 0)
      return name === "heartbeat" && this.neural(proof.neural, message, config.commitment);
    if (proof.rule === 1)
      return !!payment && fresh && this.neural(proof.neural, message, config.commitment);
    if (proof.rule === 3)
      return (
        !!payment &&
        payment.to === config.merchant &&
        !wallet.revoked &&
        this.now < Number(config.agent_until) &&
        (wallet.agentSpent ?? 0n) + payment.amount <= config.agent_limit &&
        signed(config.agent, proof.agent)
      );
    return (
      proof.rule === 8 &&
      name === "revoke" &&
      !wallet.revoked &&
      !!proof.owner &&
      signed(config.guardian, proof.guardian)
    );
  }

  private neural(proof: Uint8Array | null, message: Uint8Array, commitment: Uint8Array) {
    if (!proof) return false;
    const { public_key, signature } = scValToNative(xdr.ScVal.fromXdr(proof));
    const key = createPublicKey({
      key: Buffer.concat([spki, public_key]),
      format: "der",
      type: "spki",
    });
    const context = Buffer.from("noha:auth:v1");
    return (
      hex(hash(public_key)) === hex(commitment) &&
      verify(null, message, { key, context }, signature)
    );
  }

  simulateTransaction({ transaction, authMode }: { transaction: string; authMode: string }) {
    const tx = TransactionBuilder.fromXDR(transaction, Networks.TESTNET) as Transaction;
    const { keys, missing, authorized, value, guarded } = this.call(tx);
    if (missing)
      return { error: "HostError: Error(Storage, MissingValue)", latestLedger: this.ledger };
    if (authMode === "enforce" && guarded && !this.permits(tx, guarded))
      return { error: "HostError: Error(Auth, InvalidAction)", latestLedger: this.ledger };
    const archived = keys.flatMap((key, i) => (this.touch(key)?.archived ? [i] : []));
    const fee = archived.length ? this.fees.archived : this.fees.live;
    const transactionData = new xdr.SorobanTransactionData({
      ext: archived.length
        ? xdr.SorobanTransactionDataExt.resourceExt(
            new xdr.SorobanResourcesExtV0({ archivedSorobanEntries: archived }),
          )
        : xdr.SorobanTransactionDataExt.v0(),
      resources: new xdr.SorobanResources({
        footprint: new xdr.LedgerFootprint({ readOnly: [], readWrite: keys }),
        instructions: 1_000_000,
        diskReadBytes: 1_000,
        writeBytes: 1_000,
      }),
      resourceFee: fee,
    });
    const auth = authorized
      ? [
          new xdr.SorobanAuthorizationEntry({
            credentials: guarded
              ? xdr.SorobanCredentials.sorobanCredentialsAddressV2(
                  new xdr.SorobanAddressCredentials({
                    address: Address.fromString(guarded.account).toScAddress(),
                    nonce: BigInt(this.calls.length) << 20n,
                    signatureExpirationLedger: 0,
                    signature: sc.scvVoid(),
                  }),
                )
              : xdr.SorobanCredentials.sorobanCredentialsSourceAccount(),
            rootInvocation: new xdr.SorobanAuthorizedInvocation({
              function: authorized,
              subInvocations: [],
            }),
          }),
        ]
      : [];
    return {
      transactionData: base64(transactionData),
      minResourceFee: String(fee),
      results: [{ auth: auth.map(base64), xdr: base64(value) }],
      latestLedger: this.ledger,
    };
  }

  sendTransaction({ transaction }: { transaction: string }) {
    const tx = TransactionBuilder.fromXDR(transaction, Networks.TESTNET) as Transaction;
    const id = hex(tx.hash());
    const sequence = this.accounts.get(tx.source);
    const { archived, resourceFee } = restores(tx);
    const due = this.call(tx).keys.flatMap((key, i) => (this.touch(key)?.archived ? [i] : []));
    const answer = (status: string, result?: xdr.TransactionResultResult) => ({
      status,
      hash: id,
      latestLedger: this.ledger,
      latestLedgerCloseTime: String(this.now),
      ...(result && { errorResultXdr: encodeResult(result) }),
    });
    const refusal = this.refuse?.(this.count("sendTransaction"));
    if (refusal) return answer("ERROR", refusal);
    // Stellar queues one transaction per account and recognizes a repeated envelope.
    if (this.pending.has(id)) return answer("DUPLICATE");
    if ([...this.pending.values()].some(({ source }) => source === tx.source))
      return answer("TRY_AGAIN_LATER");
    if (
      !Keypair.fromPublicKey(tx.source).verify(
        tx.hash(),
        tx.signatures[0]?.signature ?? new Uint8Array(64),
      )
    )
      return answer("ERROR", xdr.TransactionResultResult.txBadAuth());
    if (sequence === undefined) return answer("ERROR", xdr.TransactionResultResult.txNoAccount());
    if (BigInt(tx.sequence) !== sequence + 1n)
      return answer("ERROR", xdr.TransactionResultResult.txBadSeq());
    if (BigInt(tx.fee) - resourceFee < 100n)
      return answer("ERROR", xdr.TransactionResultResult.txInsufficientFee());
    if (
      resourceFee < (due.length ? this.fees.archived : this.fees.live) ||
      due.join() !== archived.join()
    )
      return answer("ERROR", xdr.TransactionResultResult.txSorobanInvalid());
    this.sent.push(tx);
    this.pending.set(id, tx);
    return answer("PENDING");
  }

  getTransaction({ hash: id }: { hash: string }) {
    const waiting = this.pending.get(id);
    if (waiting) {
      this.pending.delete(id);
      this.close();
      const call = this.call(waiting);
      const [op] = waiting.operations;
      const refused =
        call.missing || (call.guarded !== undefined && !this.permits(waiting, call.guarded));
      this.accounts.set(waiting.source, BigInt(waiting.sequence));
      this.emit("fee", [waiting.source], BigInt(waiting.fee), id);
      for (const key of call.keys) {
        const entry = this.touch(key);
        if (entry) entry.archived = false;
      }
      if (!refused) {
        const entry = op?.type === "invokeHostFunction" ? op.auth?.[0] : undefined;
        if (entry?.credentials.type === "sorobanCredentialsAddressV2")
          this.nonces.add(entry.credentials.addressV2.nonce);
        call.apply(id);
      }
      this.closed.set(id, {
        tx: waiting,
        ledger: this.ledger,
        at: this.now,
        outcome: refused
          ? xdr.InvokeHostFunctionResult.invokeHostFunctionTrapped()
          : xdr.InvokeHostFunctionResult.invokeHostFunctionSuccess(new Uint8Array(32)),
        value: call.value,
      });
    }
    const latest = { latestLedger: this.ledger, latestLedgerCloseTime: String(this.now) };
    const found = this.closed.get(id);
    if (!found) return { status: "NOT_FOUND", ...latest };
    const ok = found.outcome.type === "invokeHostFunctionSuccess";
    const results = [
      xdr.OperationResult.opInner(xdr.OperationResultTr.invokeHostFunction(found.outcome)),
    ];
    return {
      ...latest,
      status: ok ? "SUCCESS" : "FAILED",
      txHash: id,
      ledger: found.ledger,
      createdAt: String(found.at),
      applicationOrder: 1,
      feeBump: false,
      envelopeXdr: base64(found.tx.toEnvelope()),
      resultXdr: encodeResult(
        ok
          ? xdr.TransactionResultResult.txSuccess(results)
          : xdr.TransactionResultResult.txFailed(results),
      ),
      resultMetaXdr: base64(
        xdr.TransactionMeta.v4(
          new xdr.TransactionMetaV4({
            ext: xdr.ExtensionPoint.v0(),
            txChangesBefore: [],
            operations: [],
            txChangesAfter: [],
            sorobanMeta: new xdr.SorobanTransactionMetaV2({
              ext: xdr.SorobanTransactionMetaExt.v0(),
              returnValue: found.value,
            }),
            events: [],
            diagnosticEvents: [],
          }),
        ),
      ),
    };
  }
}

function hexBytes(value: string) {
  return new Uint8Array(Buffer.from(value, "hex"));
}

/** The entries a transaction agreed to restore, and the resource fee it pays. */
export function restores(tx: Transaction) {
  const envelope = tx.toEnvelope();
  if (envelope.type !== "envelopeTypeTx" || envelope.v1.tx.ext.type !== "sorobanData")
    throw Error("Expected a priced contract call");
  const { ext, resourceFee } = envelope.v1.tx.ext.sorobanData;
  return {
    archived: ext.type === "resourceExt" ? ext.resourceExt.archivedSorobanEntries : [],
    resourceFee,
  };
}

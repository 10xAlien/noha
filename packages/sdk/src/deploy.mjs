import { createHash, randomBytes } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import {
  Address,
  Asset,
  Contract,
  Networks,
  nativeToScVal,
  Operation,
  rpc,
  TransactionBuilder,
  xdr,
} from "@stellar/stellar-sdk";
import { testnetJournal } from "./journal.mjs";
import { loadPayer, readTestnet } from "./testnet-payer.mjs";

const root = new URL("../../../", import.meta.url);
const published = new URL("deployments/testnet.json", root);
const cache = new URL(".noha/testnet.json", root);
const release = new URL("contracts/release/", root);
const names = {
  verifier: "mldsa_verifier",
  presence: "presence_policy",
  spending: "spend_limit_policy",
  allowlist: "allowlist_policy",
  account: "noha_account",
  factory: "noha_factory",
};
const sha256 = (data) => createHash("sha256").update(data).digest("hex");
const bytes = (hex) => nativeToScVal(Buffer.from(hex, "hex"));
const address = (id) => Address.fromString(id).toScVal();

class DeploymentError extends Error {
  name = "DeploymentError";
}

export function checkedRelease(directory = release) {
  const sums = readFileSync(new URL("SHA256SUMS", directory), "utf8").trim().split("\n");
  function checked(name) {
    const wasm = readFileSync(new URL(`${name}.wasm`, directory));
    const wasmHash = sha256(wasm);
    if (!sums.includes(`${wasmHash}  ${name}.wasm`))
      throw new DeploymentError(`Checksum mismatch for ${name}.wasm. Restore contracts/release.`);
    return { wasm, wasmHash };
  }
  // The independent Guarded account has its own deployment and constructor.
  checked("noha_guarded");
  return Object.entries(names).map(([name, file]) => ({ name, ...checked(file) }));
}

// A single ledger snapshot checks both code and instances, including after a reset.
// Retry reads only. An interrupted submission may have already reached consensus.
async function readLedger(server, files, contracts) {
  const keys = [];
  const code = new Map();
  const instances = new Map();
  for (const { name, wasmHash } of files) {
    const key = xdr.LedgerKey.contractCode(
      new xdr.LedgerKeyContractCode({
        hash: new xdr.Hash(Buffer.from(wasmHash, "hex")),
      }),
    );
    keys.push(key);
    code.set(name, key);
    if (contracts[name]?.contractId && contracts[name].wasmHash === wasmHash) {
      const instance = new Contract(contracts[name].contractId).getFootprint();
      keys.push(instance);
      instances.set(name, instance);
    }
  }
  const { entries } = await readTestnet(() => server.getLedgerEntries(...keys));
  const lookup = (key) => entries.find((entry) => entry.key.equals(key))?.val;
  return {
    uploaded(name, wasmHash) {
      const value = lookup(code.get(name));
      if (!value) return false;
      if (value.type !== "contractCode" || sha256(value.value.code) !== wasmHash)
        throw new DeploymentError("RPC bytecode hash mismatch");
      return true;
    },
    instance(name) {
      if (!instances.has(name)) return null;
      const value = lookup(instances.get(name));
      if (!value) return null;
      if (value.type !== "contractData" || value.value.val.type !== "scvContractInstance")
        throw new DeploymentError("Unexpected contract ledger entry");
      return value.value.val.value;
    },
  };
}

function checkInstance(instance, record, template) {
  if (!instance || !record.contractId) return false;
  const executable = instance.executable;
  if (
    executable.type !== "contractExecutableWasm" ||
    Buffer.from(executable.value.value).toString("hex") !== record.wasmHash
  )
    throw new DeploymentError(`Unexpected executable at ${record.contractId}`);
  if (template) {
    const key = xdr.ScVal.scvSymbol("template");
    return instance.storage?.some((entry) => entry.key.equals(key) && entry.val.equals(template));
  }
  return true;
}

function save(data, path) {
  mkdirSync(new URL(".", path), { recursive: true, mode: 0o700 });
  const temporary = new URL(`testnet-${randomBytes(8).toString("hex")}.local.json`, path);
  writeFileSync(temporary, `${JSON.stringify(data, null, 2)}\n`, { flag: "wx" });
  renameSync(temporary, path);
}

function factoryTemplate(contracts) {
  return nativeToScVal(
    new Map([
      ["account_hash", bytes(contracts.account.wasmHash)],
      ["presence", address(contracts.presence.contractId)],
      ["spending", address(contracts.spending.contractId)],
      ["token", address(Asset.native().contractId(Networks.TESTNET))],
      ["verifier", address(contracts.verifier.contractId)],
    ]),
    { type: ["symbol", null] },
  );
}

export async function deployTestnet(demo = false) {
  const files = checkedRelease();
  const path = demo ? cache : published;
  const source = existsSync(path) ? path : published;
  const data = existsSync(source)
    ? JSON.parse(readFileSync(source, "utf8"))
    : { network: "testnet", contracts: {} };
  if (data.network !== "testnet") throw new DeploymentError("Expected testnet manifest");
  const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 15000 });
  const info = await readTestnet(() => server.getNetwork());
  if (info.passphrase !== Networks.TESTNET || !(info.protocolVersion >= 30))
    throw new DeploymentError("Expected a Protocol 30 or newer Stellar testnet RPC");
  let payer;
  async function signer() {
    if (!payer) payer = await loadPayer(server);
    return payer;
  }
  async function submit(label, operation) {
    const key = await signer();
    const journal = testnetJournal("deploy", key.publicKey());
    const source = await readTestnet(() => server.getAccount(key.publicKey()));
    const draft = new TransactionBuilder(source, {
      fee: "1000",
      networkPassphrase: Networks.TESTNET,
    })
      .addOperation(operation)
      .setTimeout(180)
      .build();
    const tx = await server.prepareTransaction(draft);
    tx.sign(key);
    const hash = Buffer.from(tx.hash()).toString("hex");
    console.log(label, hash);
    journal.prepared(label, hash);
    const sent = await server.sendTransaction(tx);
    journal.submitted(label, hash, sent);
    if (sent.hash !== hash || !["PENDING", "DUPLICATE"].includes(sent.status))
      throw new DeploymentError(`RPC did not accept transaction ${hash}`);
    const result = await readTestnet(() =>
      server.pollTransaction(hash, { attempts: 20, sleepStrategy: () => 2000 }),
    );
    journal.confirmed(label, hash, result);
    if (result.status !== "SUCCESS") throw new DeploymentError(`No confirmed success for ${hash}`);
    return { hash, value: result.returnValue, deployer: key.publicKey() };
  }

  await reconcileContracts({
    contracts: data.contracts,
    files,
    server,
    signer,
    submit,
    persist: () => save(data, path),
  });
  if (demo) {
    await Promise.all([loadPayer(server, "wallet"), loadPayer(server, "lab")]);
    save(data, path);
  }
}

export async function reconcileContracts({ contracts, files, server, signer, submit, persist }) {
  const ledger = await readLedger(server, files, contracts);
  for (const { name, wasm, wasmHash } of files) {
    if (contracts[name]?.wasmHash !== wasmHash) contracts[name] = { wasmHash };
    if (!ledger.uploaded(name, wasmHash)) {
      const upload = await submit(`Upload ${name}`, Operation.uploadContractWasm({ wasm }));
      if (
        sha256(await readTestnet(() => server.getContractWasmByHash(wasmHash, "hex"))) !== wasmHash
      )
        throw new DeploymentError("Uploaded code mismatch");
      contracts[name] = { wasmHash, uploadTxHash: upload.hash, deployer: upload.deployer };
      persist();
    }
    if (name === "account") continue;
    const record = contracts[name];
    const template = name === "factory" ? factoryTemplate(contracts) : undefined;
    if (!checkInstance(ledger.instance(name), record, template)) {
      const key = await signer();
      const created = await submit(
        `Deploy ${name}`,
        Operation.createCustomContract({
          address: Address.fromString(key.publicKey()),
          wasmHash: Buffer.from(wasmHash, "hex"),
          salt: randomBytes(32),
          constructorArgs: template ? [template] : [],
        }),
      );
      record.contractId = Address.fromScVal(created.value).toString();
      record.deployTxHash = created.hash;
      record.deployer = created.deployer;
      if (
        !checkInstance(
          await readTestnet(() => server.getContractInstance(record.contractId)),
          record,
          template,
        )
      )
        throw new DeploymentError(`Missing or incorrect ${name} instance`);
      persist();
    }
    console.log(`Verified ${name}`, record.contractId);
  }

  // The unfunded reference wallet uses only an archived public commitment.
  // Each enrollment creates its own disposable wallet with its own signer.
  const { account, factory } = contracts;
  if (
    account.factory !== factory.contractId ||
    !checkInstance(ledger.instance("account"), account)
  ) {
    const { commitment } = JSON.parse(
      readFileSync(new URL("deployments/console.json", root), "utf8"),
    );
    const salt = randomBytes(32).toString("hex");
    const created = await submit(
      "Deploy account",
      Operation.invokeContractFunction({
        contract: factory.contractId,
        function: "create",
        args: [bytes(salt), bytes(commitment)],
      }),
    );
    account.contractId = Address.fromScVal(created.value).toString();
    account.factory = factory.contractId;
    account.commitment = commitment;
    account.salt = salt;
    account.deployTxHash = created.hash;
    account.deployer = created.deployer;
    if (
      !checkInstance(
        await readTestnet(() => server.getContractInstance(account.contractId)),
        account,
      )
    )
      throw new DeploymentError("Missing reference wallet");
    persist();
  }
  console.log("Verified account", account.contractId);
}

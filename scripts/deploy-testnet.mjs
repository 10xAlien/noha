// Testnet only. Build the four Wasm artifacts with "make contracts" first.
import { createHash, randomBytes } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { testnetJournal } from "../packages/sdk/src/journal.mjs";

const requireSdk = createRequire(new URL("../packages/sdk/package.json", import.meta.url));
const { Address, Keypair, Networks, Operation, TransactionBuilder, rpc } =
  requireSdk("@stellar/stellar-sdk");

const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 30_000 });
const manifest = new URL("../deployments/testnet.json", import.meta.url);
const builds = new URL("../contracts/target/wasm32v1-none/release/", import.meta.url);
const names = {
  verifier: "mldsa_verifier",
  presence: "presence_policy",
  spending: "spend_limit_policy",
  account: "noha_account",
};
const sha256 = (data) => createHash("sha256").update(data).digest("hex");

class DeploymentError extends Error {}
let stage = "reading deployment inputs";
let payer;
let journal;

async function loadPayer() {
  if (payer) return payer;
  stage = "funding a new testnet account with Friendbot";
  payer = Keypair.random();
  journal = testnetJournal("deploy", payer.publicKey());
  const response = await journal.friendbot(
    () =>
      fetch(`https://friendbot.stellar.org/?addr=${payer.publicKey()}`, {
        signal: AbortSignal.timeout(45_000),
        redirect: "error",
      }),
    (hash) => server.getTransaction(hash),
  );
  if (!response.ok) throw new DeploymentError(`Friendbot returned HTTP ${response.status}`);
  console.log("Funded testnet deployer", payer.publicKey());
  return payer;
}

async function submit(label, operation) {
  const signer = await loadPayer();
  stage = `preparing ${label}`;
  const source = await server.getAccount(signer.publicKey());
  const draft = new TransactionBuilder(source, { fee: "1000", networkPassphrase: Networks.TESTNET })
    .addOperation(operation)
    .setTimeout(180)
    .build();
  const tx = await server.prepareTransaction(draft);
  tx.sign(signer);
  stage = `submitting ${label}`;
  const hash = Buffer.from(tx.hash()).toString("hex");
  console.log(label, hash);
  journal.prepared(label, hash);
  const sent = await server.sendTransaction(tx);
  journal.submitted(label, hash, sent);
  if (sent.hash !== hash || !["PENDING", "DUPLICATE"].includes(sent.status)) {
    throw new DeploymentError(`RPC did not accept transaction ${hash}`);
  }
  stage = `checking ${hash}`;
  const result = await server.pollTransaction(hash, { attempts: 20, sleepStrategy: () => 2000 });
  journal.confirmed(label, hash, result);
  if (result.status !== "SUCCESS") throw new DeploymentError(`No confirmed success for ${hash}`);
  return { hash, value: result.returnValue, deployer: signer.publicKey() };
}

async function lookup(read) {
  try {
    return await read();
  } catch (error) {
    if (error.code === 404) return null;
    throw error;
  }
}

async function checkCode(wasmHash) {
  const wasm = await lookup(() => server.getContractWasmByHash(wasmHash, "hex"));
  if (!wasm) return false;
  if (sha256(wasm) !== wasmHash) throw new DeploymentError("RPC bytecode hash mismatch");
  return true;
}

async function checkInstance(contractId, wasmHash) {
  const instance = await lookup(() => server.getContractInstance(contractId));
  if (!instance) return false;
  const executable = instance.executable;
  if (
    executable.type !== "contractExecutableWasm" ||
    Buffer.from(executable.value.value).toString("hex") !== wasmHash
  ) {
    throw new DeploymentError(`Unexpected executable at ${contractId}`);
  }
  return true;
}

function save(data) {
  mkdirSync(new URL(".", manifest), { recursive: true });
  const temporary = new URL(`testnet-${process.pid}.local.json`, manifest);
  writeFileSync(temporary, `${JSON.stringify(data, null, 2)}\n`, { flag: "wx" });
  renameSync(temporary, manifest);
}

async function deploy() {
  const data = existsSync(manifest)
    ? JSON.parse(readFileSync(manifest, "utf8"))
    : { network: "testnet", contracts: {} };
  if (data.network !== "testnet") throw new DeploymentError("Expected testnet manifest");
  const files = Object.entries(names).map(([name, file]) => {
    const wasm = readFileSync(new URL(`${file}.wasm`, builds));
    return { name, wasm, wasmHash: sha256(wasm) };
  });
  stage = "checking Stellar testnet";
  const info = await server.getNetwork();
  if (info.passphrase !== Networks.TESTNET || !(info.protocolVersion >= 30)) {
    throw new DeploymentError("Expected a Protocol 30 or newer Stellar testnet RPC");
  }
  for (const { name, wasm, wasmHash } of files) {
    stage = `verifying ${name} on testnet`;
    const previous = data.contracts[name];
    const same = previous?.wasmHash === wasmHash;
    let record = same ? previous : { wasmHash };
    let changed = !same;
    const codeExists = await checkCode(wasmHash);
    if (!codeExists) {
      const upload = await submit(`Upload ${name}`, Operation.uploadContractWasm({ wasm }));
      stage = `verifying uploaded ${name}`;
      if (!(await checkCode(wasmHash))) throw new DeploymentError("Missing uploaded code");
      record = { wasmHash, uploadTxHash: upload.hash, deployer: upload.deployer };
      changed = true;
    }
    if (
      name !== "account" &&
      (!record.contractId || !(await checkInstance(record.contractId, wasmHash)))
    ) {
      const signer = await loadPayer();
      const created = await submit(
        `Deploy ${name}`,
        Operation.createCustomContract({
          address: new Address(signer.publicKey()),
          wasmHash: Buffer.from(wasmHash, "hex"),
          salt: randomBytes(32),
        }),
      );
      stage = `verifying deployed ${name}`;
      const contractId = Address.fromScVal(created.value).toString();
      if (!(await checkInstance(contractId, wasmHash)))
        throw new DeploymentError("Missing instance");
      record = { ...record, contractId, deployTxHash: created.hash, deployer: created.deployer };
      changed = true;
    }
    // A wallet requires its own commitment. Only the three shared contracts are instantiated.
    if (changed) {
      data.contracts[name] = record;
      save(data);
    }
    console.log(`Verified ${name}`, record.contractId ?? record.wasmHash);
  }
}

// Avoid logging request bodies, signing material or raw exceptions from dependencies.
deploy().catch((error) => {
  const code = error?.cause?.code ?? error?.code;
  const detail =
    error instanceof DeploymentError
      ? error.message
      : ["ENOTFOUND", "ECONNRESET", "ETIMEDOUT", "ENOENT"].includes(code)
        ? code
        : "Check build artifacts and testnet RPC availability";
  console.error(`Testnet deployment stopped while ${stage}. ${detail}`);
  process.exitCode = 1;
});

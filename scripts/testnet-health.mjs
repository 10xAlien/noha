/**
 * Check the published testnet contracts and keep them from being archived. Testnet archives
 * an entry that nobody extends for a week. Anyone may restore or extend it, so this needs no
 * secret. A throwaway account funded by Friendbot pays.
 *
 * node scripts/testnet-health.mjs            restore, then extend what expires within 30 days
 * node scripts/testnet-health.mjs --max      extend every entry to the network maximum
 * node scripts/testnet-health.mjs --check    report without submitting
 */
import { appendFileSync, readFileSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";
import {
  Account,
  Address,
  Contract,
  Keypair,
  Networks,
  Operation,
  rpc,
  SorobanDataBuilder,
  TransactionBuilder,
  xdr,
} from "@stellar/stellar-sdk";

const [mode] = process.argv.slice(2);
if (mode && !["--max", "--check"].includes(mode)) throw Error("Use --max, --check or no option.");
const day = 86_400;
const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), "utf8");
const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 20_000 });
const hex = (bytes) => Buffer.from(bytes).toString("hex");
const id = (key) => key.toXdr("base64");
const problems = [];
const report = [];

async function retry(task, attempts = 6) {
  for (let i = 1; ; i++) {
    try {
      return await task();
    } catch (error) {
      if (i === attempts || error?.code === 404) throw error;
      await sleep(Math.min(1000 * 2 ** i, 15_000));
    }
  }
}

// Every contract a reader can open from the docs, and one read call for each kind.
const { contracts } = JSON.parse(read("deployments/testnet.json"));
const published = [
  ...new Set(
    [
      "README.md",
      "docs/BROWSER_RECEIPTS.md",
      "docs/DEMO_RECEIPTS.md",
      "docs/TRANSACTIONS.md",
      "docs/onchain.md",
    ]
      .map(read)
      .join("\n")
      .match(/\bC[A-Z2-7]{55}\b/g),
  ),
];
const release = new Map(
  read("contracts/release/SHA256SUMS")
    .trim()
    .split("\n")
    .map((line) => line.replace(".wasm", "").split("  ")),
);
const reference = Address.fromString(contracts.account.contractId).toScVal();
const rule = (n) => xdr.ScVal.scvU32(n);
const reads = {
  mldsa_verifier: [
    ["canonicalize_key", xdr.ScVal.scvBytes(Buffer.from(contracts.account.commitment, "hex"))],
  ],
  presence_policy: [["last_heartbeat", reference, rule(1)]],
  spend_limit_policy: [["spent", reference, rule(1)]],
  allowlist_policy: [["recipients", reference, rule(1)]],
  noha_factory: [["template"]],
  noha_account: [
    ["get_context_rule", rule(0)],
    ["get_context_rule", rule(1)],
  ],
  noha_guarded: [["config"], ["state"]],
  native: [["decimals"]],
};

const codeKey = (digest) =>
  xdr.LedgerKey.contractCode(new xdr.LedgerKeyContractCode({ hash: Buffer.from(digest, "hex") }));

/** Look up when entries expire. Archived entries come back with a past ledger. */
async function expiries(keys) {
  const found = new Map();
  let latest = 0;
  for (let i = 0; i < keys.length; i += 150) {
    const page = await retry(() => server.getLedgerEntries(...keys.slice(i, i + 150)));
    latest = page.latestLedger;
    for (const entry of page.entries) found.set(id(entry.key), entry);
  }
  return { latest, get: (key) => found.get(id(key)) };
}

async function simulate(contract, [method, ...args]) {
  const source = new Account(Keypair.random().publicKey(), "0");
  const tx = new TransactionBuilder(source, { fee: "100", networkPassphrase: Networks.TESTNET })
    .addOperation(Operation.invokeContractFunction({ contract, function: method, args }))
    .setTimeout(60)
    .build();
  const result = await retry(() => server.simulateTransaction(tx));
  if (rpc.Api.isSimulationError(result)) {
    // No published account installed an allowlist, so NotInstalled is that policy's right answer.
    if (method === "recipients" && result.error.includes("Error(Contract, #3240)")) return [];
    throw Error(result.error.split("\n")[0]);
  }
  const { readOnly, readWrite } = result.transactionData.build().resources.footprint;
  return [...readOnly, ...readWrite];
}

/** Collect the entries behind each published contract while proving it still answers. */
async function survey() {
  const keys = new Map([...release.keys()].map((digest) => [id(codeKey(digest)), codeKey(digest)]));
  const names = new Map(
    [...release].map(([digest, name]) => [id(codeKey(digest)), `${name} Wasm`]),
  );
  await Promise.all(
    published.map(async (contract) => {
      try {
        const { executable } = await retry(() => server.getContractInstance(contract));
        const kind =
          executable.type === "contractExecutableWasm"
            ? release.get(hex(executable.wasmHash.value))
            : "native";
        if (!kind) throw Error("runs unknown code");
        const instance = new Contract(contract).getFootprint();
        const touched = await Promise.all(reads[kind].map((call) => simulate(contract, call)));
        for (const key of [instance, ...touched.flat()]) {
          if (key.type !== "contractData" && key.type !== "contractCode") continue;
          keys.set(id(key), key);
          if (!names.has(id(key))) names.set(id(key), `${kind} ${contract}`);
        }
      } catch (error) {
        problems.push(
          error?.code === 404
            ? `${contract} does not exist. Testnet was probably reset. See contracts/README.md.`
            : `${contract} did not answer a read call: ${error?.message ?? error}`,
        );
      }
    }),
  );
  return { keys: [...keys.values()], name: (key) => names.get(id(key)) };
}

async function fund() {
  const payer = Keypair.random();
  const started = Date.now();
  await retry(async () => {
    // A slow reply can still have funded the account, so trust the ledger instead.
    await fetch(`https://friendbot.stellar.org/?addr=${payer.publicKey()}`, {
      signal: AbortSignal.timeout(30_000),
    }).catch(() => null);
    await server.getAccount(payer.publicKey());
  });
  report.push(`Friendbot funded a new account in ${((Date.now() - started) / 1000).toFixed(1)} s.`);
  return payer;
}

async function submit(payer, operation, data) {
  const source = await retry(() => server.getAccount(payer.publicKey()));
  const draft = new TransactionBuilder(source, {
    fee: "10000",
    networkPassphrase: Networks.TESTNET,
  })
    .addOperation(operation)
    .setSorobanData(data)
    .setTimeout(120)
    .build();
  const quote = await retry(() => server.simulateTransaction(draft));
  if (rpc.Api.isSimulationError(quote)) throw Error(quote.error.split("\n")[0]);
  // Unused resource fees come back, so leave room for the price to move.
  quote.transactionData.setResourceFee((BigInt(quote.minResourceFee) * 6n) / 5n);
  const tx = rpc.assembleTransaction(draft, quote).build();
  tx.sign(payer);
  const sent = await retry(() => server.sendTransaction(tx));
  if (sent.status === "ERROR") throw Error(`Refused with ${sent.errorResult?.result.type}`);
  for (let i = 0; i < 60; i++) {
    await sleep(2000);
    const result = await retry(() => server.getTransaction(sent.hash));
    if (result.status === "NOT_FOUND") continue;
    if (result.status !== "SUCCESS") throw Error(`Transaction ${sent.hash} failed`);
    return sent.hash;
  }
  throw Error(`Transaction ${sent.hash} was not confirmed within two minutes`);
}

const count = ({ length }) => `${length} ledger ${length === 1 ? "entry" : "entries"}`;

// Wasm entries dominate the cost, so each one travels alone.
function batches(keys) {
  const code = keys.filter((key) => key.type === "contractCode").map((key) => [key]);
  const data = keys.filter((key) => key.type !== "contractCode");
  for (let i = 0; i < data.length; i += 25) code.push(data.slice(i, i + 25));
  return code;
}

const network = await retry(() => server.getNetwork());
if (network.passphrase !== Networks.TESTNET || Number(network.protocolVersion) < 30)
  throw Error("Expected Stellar testnet on Protocol 30 or newer.");
const health = await retry(() => server.getHealth());
const pace =
  (Number(health.latestLedgerCloseTime) - Number(health.oldestLedgerCloseTime)) /
  (health.latestLedger - health.oldestLedger);
const setting = await retry(() =>
  server.getLedgerEntries(
    xdr.LedgerKey.configSetting(
      new xdr.LedgerKeyConfigSetting({
        configSettingId: xdr.ConfigSettingId.configSettingStateArchival,
      }),
    ),
  ),
);
const longest = setting.entries[0].val.value.value.maxEntryTtl - 1;
report.push(
  `Protocol ${network.protocolVersion}, one ledger every ${pace.toFixed(2)} s, longest lifetime ${Math.floor((longest * pace) / day)} days.`,
);

const payer = await fund();
const { keys, name } = await survey();
const before = await expiries(keys);
const left = (state, key) => (state.get(key)?.liveUntilLedgerSeq ?? 0) - state.latest;
for (const key of keys)
  if (!before.get(key)) problems.push(`${name(key)} has a missing ledger entry.`);
const present = keys.filter((key) => before.get(key));
const archived = present.filter((key) => left(before, key) <= 0);
const due = present.filter((key) => mode === "--max" || left(before, key) * pace < 30 * day);

if (mode !== "--check") {
  for (const group of batches(archived)) {
    const data = new SorobanDataBuilder().setReadWrite(group).build();
    const hash = await submit(payer, Operation.restoreFootprint({}), data);
    report.push(`Restored ${count(group)} in ${hash}.`);
  }
  for (const group of batches(due)) {
    const data = new SorobanDataBuilder().setReadOnly(group).build();
    const hash = await submit(payer, Operation.extendFootprintTtl({ extendTo: longest }), data);
    report.push(`Extended ${count(group)} in ${hash}.`);
  }
}

const after = await expiries(present);
const soonest = new Map();
for (const key of present) {
  const days = (left(after, key) * pace) / day;
  if (days < 30)
    problems.push(`${name(key)} ${days <= 0 ? "is archived" : "expires within 30 days"}.`);
  if (!soonest.has(name(key)) || days < soonest.get(name(key))) soonest.set(name(key), days);
}
const date = (days) => new Date(Date.now() + days * day * 1000).toISOString().slice(0, 10);

// Every wallet creates its own fee payer. Only the deployers are shared between runs.
const deployers = new Set(Object.values(contracts).map(({ deployer }) => deployer));
const balances = await Promise.all(
  [...deployers].map(async (address) => {
    try {
      const { balance } = await retry(() => server.getAccountEntry(address), 3);
      const xlm = Number(balance / 10_000_000n);
      if (xlm < 100) problems.push(`Deployer ${address} holds only ${xlm} test XLM.`);
      return [address, `${xlm} XLM`];
    } catch {
      problems.push(`Deployer ${address} is missing.`);
      return [address, "missing"];
    }
  }),
);

const table = (head, rows) =>
  [head, head.map(() => "---"), ...rows].map((row) => `| ${row.join(" | ")} |`).join("\n");
const summary = [
  `## Testnet health · ${problems.length ? "problems found" : "all checks passed"}`,
  ...problems.map((problem) => `- **Problem:** ${problem}`),
  ...report.map((line) => `- ${line}`),
  "",
  table(
    ["Contract", "Expires", "Days left"],
    [...soonest].sort().map(([label, days]) => [label, date(days), Math.floor(days)]),
  ),
  "",
  table(["Shared account", "Balance"], balances),
  "",
].join("\n");
console.log(summary);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, summary);
if (process.env.GITHUB_ACTIONS) for (const problem of problems) console.log(`::error::${problem}`);
process.exitCode = problems.length ? 1 : 0;

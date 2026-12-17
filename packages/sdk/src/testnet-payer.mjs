/** Private, local testnet fee payers. Separate sequences let the wallet and lab run together. */
import {
  closeSync,
  constants,
  fstatSync,
  lstatSync,
  mkdirSync,
  openSync,
  readFileSync,
  writeFileSync,
} from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { Keypair, Networks, xdr } from "@stellar/stellar-sdk";
import { testnetJournal } from "./journal.mjs";

const roles = { deploy: "deploy", lab: "lab", wallet: "console" };

function payerKey(role, directory) {
  mkdirSync(directory, { recursive: true, mode: 0o700 });
  if (!lstatSync(directory).isDirectory()) throw Error("Expected local key directory");
  const path = new URL(`${role}.key`, directory);
  try {
    const payer = Keypair.random();
    writeFileSync(path, payer.secret(), { mode: 0o600, flag: "wx" });
    return payer;
  } catch (error) {
    if (error.code !== "EEXIST") throw error;
  }
  const fd = openSync(path, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
  try {
    const info = fstatSync(fd);
    if (!info.isFile() || info.size !== 56 || (info.mode & 0o077) !== 0)
      throw Error("Expected a private testnet key file");
    return Keypair.fromSecret(readFileSync(fd, "utf8"));
  } finally {
    closeSync(fd);
  }
}

/** Retry only transport reads. Never repeat a payment, signature or submission. */
export async function readTestnet(read) {
  for (const wait of [500, 1500]) {
    try {
      return await read();
    } catch (error) {
      if (error?.code === 404) throw error;
      await sleep(wait);
    }
  }
  return read();
}

export async function loadPayer(
  server,
  role = "deploy",
  directory = new URL("../../../.noha/", import.meta.url),
) {
  if (
    !Object.hasOwn(roles, role) ||
    (await readTestnet(() => server.getNetwork())).passphrase !== Networks.TESTNET
  )
    throw Error("Expected Stellar testnet");
  const key = payerKey(role, directory);
  const address = key.publicKey();
  const ledgerKey = xdr.LedgerKey.account(
    new xdr.LedgerKeyAccount({ accountId: key.xdrPublicKey() }),
  );
  const funded = async () =>
    (await readTestnet(() => server.getLedgerEntries(ledgerKey))).entries.length === 1;
  if (await funded()) return key;
  const journal = testnetJournal(
    roles[role],
    address,
    fileURLToPath(new URL("funding.local.md", directory)),
  );
  for (let attempt = 1; attempt <= 3; attempt++) {
    await journal
      .friendbot(
        () =>
          fetch(`https://friendbot.stellar.org/?addr=${address}`, {
            signal: AbortSignal.timeout(15_000),
            redirect: "error",
          }),
        (hash) => server.getTransaction(hash),
      )
      .catch(() => null);
    // A timed-out request may already have created the account.
    if (await funded()) return key;
    await sleep(1000 * attempt);
    if (await funded()) return key;
  }
  throw Error("Friendbot did not fund this testnet account after three attempts");
}

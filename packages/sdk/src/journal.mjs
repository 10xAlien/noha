/** Emit only allowlisted, public Stellar testnet fields. Never serialize a response or error. */
import {
  closeSync,
  constants,
  fstatSync,
  fsyncSync,
  mkdirSync,
  openSync,
  writeFileSync,
} from "node:fs";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { Networks, StrKey, TransactionBuilder, xdr } from "@stellar/stellar-sdk";

const journal = fileURLToPath(
  new URL("../../../deployments/transactions.local.md", import.meta.url),
);
const heading = [
  "# Stellar testnet transactions",
  "",
  "Each row records one observation. PREPARED precedes submission. Only SUCCESS and FAILED indicate ledger inclusion. Friendbot creates its own transaction.",
  "",
  "| Observed UTC | Mode | Action | Disposable payer | Status | Testnet transaction | Ledger | Charged stroops |",
  "| --- | --- | --- | --- | --- | --- | ---: | ---: |",
  "",
].join("\n");
const actions = new Set([
  "Friendbot",
  "Upload verifier",
  "Upload presence",
  "Upload spending",
  "Upload account",
  "Upload allowlist",
  "Deploy allowlist",
  "Upload factory",
  "Deploy factory",
  "Deploy account",
  "Upload guarded",
  "Deploy guarded",
  "agent",
  "escalate",
  "revoke",
  "sweep",
  "Deploy verifier",
  "Deploy presence",
  "Deploy spending",
  "deploy",
  "fund",
  "heartbeat",
  "payment",
  "impostor",
  "replay",
  "synthetic",
  "edited",
  "stolen_device",
  "helper_leak",
  "forged_signature",
  "signature_replay",
  "stale_heartbeat",
  "fee_payer",
  "invalidSignature",
  "expired",
  "renewal",
  "restored",
]);
const validHash = (value) => typeof value === "string" && /^[a-fA-F0-9]{64}$/.test(value);
const number = (value) =>
  ["number", "string", "bigint"].includes(typeof value) &&
  /^(0|[1-9][0-9]{0,18})$/.test(String(value))
    ? String(value)
    : "unavailable";

function append(file, row) {
  mkdirSync(dirname(file), { recursive: true });
  const { O_CREAT, O_WRONLY, O_APPEND, O_NOFOLLOW } = constants;
  const fd = openSync(file, O_CREAT | O_WRONLY | O_APPEND | O_NOFOLLOW, 0o600);
  try {
    writeFileSync(fd, (fstatSync(fd).size === 0 ? heading : "") + row);
    fsyncSync(fd);
  } finally {
    closeSync(fd);
  }
}

// Friendbot supports several backends. Some return only a signed envelope.
function fundingHash(body) {
  const hash = [body?.hash, body?.txHash, body?.id].find(validHash);
  if (hash) return hash.toLowerCase();
  const envelope = body?.envelope_xdr ?? body?.envelopeXdr;
  if (typeof envelope !== "string") return;
  try {
    const tx = TransactionBuilder.fromXdr(envelope, Networks.TESTNET);
    return Buffer.from(tx.hash()).toString("hex");
  } catch {
    return;
  }
}

function fundingFee(body) {
  const result = body?.result_xdr ?? body?.resultXdr;
  if (typeof result === "string") {
    try {
      return xdr.TransactionResult.fromXdr(result, "base64").feeCharged;
    } catch {
      // Keep any directly reported numeric fee.
    }
  }
  return body?.fee_charged ?? body?.feeCharged;
}

export function testnetJournal(mode, payer, file = journal, observe = undefined) {
  if (
    !["deploy", "lab", "synthetic", "replay", "console", "guarded"].includes(mode) ||
    !StrKey.isValidEd25519PublicKey(payer)
  )
    throw Error("Invalid journal mode or payer");

  function record(action, hash, status, ledger, fee) {
    if (
      !actions.has(action) ||
      (!validHash(hash) && !(action === "Friendbot" && hash === undefined))
    )
      throw Error("Invalid testnet action or hash");
    const link = hash
      ? `[${hash}](https://stellar.expert/explorer/testnet/tx/${hash})`
      : "unavailable";
    const fields = [
      new Date().toISOString(),
      mode,
      action,
      payer,
      status,
      link,
      number(ledger),
      number(fee),
    ];
    append(file, `| ${fields.join(" | ")} |\n`);
    observe?.({ action, hash: hash ?? null, status, ledger: number(ledger), fee: number(fee) });
  }

  function confirmed(action, hash, result) {
    if (result.txHash && result.txHash !== hash) throw Error("Unexpected transaction hash");
    if (result.status === "SUCCESS" || result.status === "FAILED") {
      record(action, hash, result.status, result.ledger, result.resultXdr.feeCharged);
    } else {
      record(action, hash, "UNCONFIRMED");
    }
  }

  return {
    prepared(action, hash) {
      record(action, hash, "PREPARED");
    },
    submitted(action, hash, sent) {
      const status =
        sent.hash === hash &&
        ["PENDING", "DUPLICATE", "ERROR", "TRY_AGAIN_LATER"].includes(sent.status)
          ? sent.status
          : "UNCONFIRMED";
      record(action, hash, status);
    },
    confirmed,
    async friendbot(request, lookup) {
      record("Friendbot", undefined, "REQUESTED");
      let response;
      try {
        response = await request();
      } catch {
        record("Friendbot", undefined, "UNCONFIRMED");
        throw Error("Friendbot request failed");
      }
      const body = await response.json().catch(() => null);
      const hash = fundingHash(body);
      record("Friendbot", hash, `HTTP ${number(response.status)}`, body?.ledger, fundingFee(body));
      if (hash) {
        const result = await lookup(hash).catch(() => null);
        if (result) confirmed("Friendbot", hash, result);
        else record("Friendbot", hash, "UNCONFIRMED");
      }
      return response;
    },
  };
}

/** Turn RPC, Friendbot and ledger failures into a sentence, a next step and the exact code. */
import type { xdr } from "@stellar/stellar-sdk";

export const sleep = (ms: number) => new Promise((done) => setTimeout(done, ms));

/** The message says what happened and what to do next. The code is for anyone checking. */
export class Failure extends Error {
  code?: string;
  /** Whether running the same step again is safe and can help. */
  retry: boolean;
  constructor(message: string, code?: string, retry = true) {
    super(message);
    this.code = code;
    this.retry = retry;
  }
}

/** A testnet reset removes every wallet. Its address depends only on the saved key. */
export class Vanished extends Failure {
  constructor() {
    super(
      "Stellar reset its testnet, which removed this wallet. Resume setup to create it again at the same address.",
      "CONTRACT_NOT_FOUND",
      false,
    );
  }
}

const refusals: Record<string, string> = {
  txINSUFFICIENT_FEE: "Testnet is busy and its fees keep rising. Try again in a minute.",
  txSOROBAN_INVALID: "Testnet keeps changing the price of this transaction. Try again in a minute.",
  txBAD_SEQ: "Another transaction from this wallet went first. Try again.",
  txNO_ACCOUNT: "Testnet cannot find the helper account that pays fees. Try again in a minute.",
  txINSUFFICIENT_BALANCE:
    "Your helper has too little test XLM left for the fee. Reset the demo data in Security to get a new helper.",
  txTOO_LATE:
    "The transaction expired first. Check that your device clock is right, then try again.",
  txTOO_EARLY: "Your device clock runs ahead of testnet. Correct it, then try again.",
  txBAD_AUTH: "Stellar did not accept the helper's signature. Reload the page and unlock again.",
  INVOKE_HOST_FUNCTION_TRAPPED:
    "Your smart account refused this transaction. Check the balance, presence and agent limit.",
  INVOKE_HOST_FUNCTION_ENTRY_ARCHIVED:
    "Testnet archived data that this transaction needs. Try again to restore it.",
};

// Repeating these changes nothing until the person does something about the cause.
const settled = ["txINSUFFICIENT_BALANCE", "txBAD_AUTH", "INVOKE_HOST_FUNCTION_TRAPPED"];

/** Stellar applied nothing: refused before a ledger, or included and rolled back. */
export class Refusal extends Failure {
  result: string;
  constructor(label: string, result: string) {
    const reason = refusals[result] ?? "Stellar refused this transaction. Try again.";
    const retry = !settled.includes(result);
    super(`${reason} No funds left your wallet.`, `${label} · ${result}`, retry);
    this.result = result;
  }
}

/** The first failing code, spelled the way Stellar documents it. */
export function resultCode(result?: xdr.TransactionResult) {
  const tx = result?.result;
  const op = tx?.type === "txFailed" ? tx.results[0] : undefined;
  const code =
    op?.type === "opInner" && op.tr.type === "invokeHostFunction"
      ? op.tr.invokeHostFunctionResult.type
      : (op?.type ?? tx?.type ?? "txUnknown");
  const [, prefix, name] = /^(tx)?(.*)$/.exec(code) ?? [];
  return (prefix ?? "") + name.replace(/(?<=.)[A-Z]/g, "_$&").toUpperCase();
}

type Fault = { response?: { status?: number }; code?: unknown; name?: string; message?: string };

/** The ledger answered that this entry does not exist. */
export function missing(error: unknown) {
  return (Object(error) as Fault).code === 404;
}

/** HTTP 429, RPC -32603, TIMEOUT or UNREACHABLE. */
export function transportCode(error: unknown) {
  const { response, code, name, message = "" } = Object(error) as Fault;
  if (response?.status) return `HTTP ${response.status}`;
  if (typeof code === "number") return `RPC ${code}`;
  if (message.startsWith("Account not found")) return "ACCOUNT_NOT_FOUND";
  return name === "TimeoutError" || /timeout|timed out/i.test(message) ? "TIMEOUT" : "UNREACHABLE";
}

// A request that the RPC calls malformed or forbidden will not succeed later either.
const permanent = /^(HTTP 4(?!08|25|29)\d\d|RPC -32(700|60[0-2]))$/;

export function unavailable(code: string) {
  const reason =
    code === "HTTP 429"
      ? "Stellar testnet is limiting requests from your network. Try again in a minute."
      : code === "ACCOUNT_NOT_FOUND"
        ? refusals.txNO_ACCOUNT
        : "Stellar testnet is not answering. Check your connection, then try again.";
  return new Failure(`${reason} No funds left your wallet.`, `Stellar RPC · ${code}`);
}

/** Repeat a read with growing, uneven pauses, so several wallets do not retry in step. */
export async function read<T>(fn: () => Promise<T>, longest = 8000): Promise<T> {
  const started = Date.now();
  for (let wait = 500; ; wait *= 2.5) {
    let code = "INVALID_RESPONSE";
    try {
      const value = await fn();
      // The SDK resolves to undefined when a gateway answers with a web page.
      if (value !== undefined) return value;
    } catch (error) {
      if (missing(error) || error instanceof Failure) throw error;
      // The SDK throws this while parsing a reply that is not a JSON-RPC result.
      if (!(error instanceof TypeError)) code = transportCode(error);
    }
    if (wait > longest || Date.now() - started > 45_000 || permanent.test(code))
      throw unavailable(code);
    await sleep(wait * (1 + Math.random() / 2));
  }
}

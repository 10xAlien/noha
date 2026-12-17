import { StrKey } from "@stellar/stellar-sdk";

/** One console deposit, returned to the payer or sent to a reviewed testnet account. */
export function checkedTransfer(input: unknown) {
  if (!input || typeof input !== "object") throw Error("Missing transfer");
  const { recipient, amount } = input as Record<string, unknown>;
  if (
    typeof recipient !== "string" ||
    !StrKey.isValidEd25519PublicKey(recipient) ||
    typeof amount !== "string" ||
    !/^(1\.00|0\.(0[1-9]|[1-9][0-9]))$/.test(amount)
  )
    throw Error("Expected a classic destination and 0.01 to 1.00 test XLM");
  return { recipient, amount };
}

export function toStroops(transfer: ReturnType<typeof checkedTransfer>) {
  return BigInt(transfer.amount.replace(".", "")) * 100_000n;
}

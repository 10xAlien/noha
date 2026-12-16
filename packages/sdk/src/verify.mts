/** Read-only receipt checks. No secrets or transaction submission. */
import { readFileSync } from "node:fs";
import { Networks, rpc, Transaction } from "@stellar/stellar-sdk";

const server = new rpc.Server("https://soroban-testnet.stellar.org", { timeout: 30000 });
const info = await server.getNetwork();
if (info.passphrase !== Networks.TESTNET) throw Error("Unexpected network");
type Receipt = {
  hash: string;
  status: "SUCCESS" | "FAILED";
  ledger: number;
  feeStroops: string;
  envelopeBytes: number;
  createdAt?: number;
};
for (const file of ["first-payment", "expiry"]) {
  const report = JSON.parse(readFileSync(`deployments/${file}.json`, "utf8")) as {
    network: string;
    payer: string;
    receipts: Record<string, Receipt>;
  };
  if (report.network !== "testnet") throw Error("Unexpected report");
  for (const [step, receipt] of Object.entries(report.receipts)) {
    const result = await server.getTransaction(receipt.hash);
    if (result.status === "NOT_FOUND")
      throw Error(
        `RPC history unavailable for ${receipt.hash}. Check the testnet explorer or run a new integration test.`,
      );
    const tx = new Transaction(result.envelopeXdr, Networks.TESTNET);
    const expected = ["invalidSignature", "expired"].includes(step) ? "FAILED" : "SUCCESS";
    if (
      result.status !== expected ||
      receipt.status !== expected ||
      result.ledger !== receipt.ledger ||
      result.resultXdr.feeCharged.toString() !== receipt.feeStroops ||
      receipt.envelopeBytes !== result.envelopeXdr.toXdr().length ||
      Buffer.from(tx.hash()).toString("hex") !== receipt.hash ||
      tx.source !== report.payer ||
      (receipt.createdAt !== undefined && receipt.createdAt !== Number(result.createdAt))
    ) {
      throw Error(`Mismatch in ${step} receipt ${receipt.hash}`);
    }
    console.log(file, step, result.status, receipt.hash);
  }
}

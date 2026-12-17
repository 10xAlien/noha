/** Private IPC with the replay engine. Only public transaction data goes into the receipt. */
import { mkdirSync, writeFileSync } from "node:fs";
import { createInterface } from "node:readline";
import { checkedTransfer } from "./transfer.ts";

export class ConsoleSession {
  private readonly lines = createInterface({ input: process.stdin })[Symbol.asyncIterator]();
  private readonly envelopes: Record<string, string> = {};

  send(event: object) {
    process.stdout.write(`${JSON.stringify(event)}\n`);
  }

  private async receive(length: number) {
    const line = await this.lines.next();
    if (line.done || line.value.length !== length || !/^[a-f0-9]+$/.test(line.value))
      throw Error("Unexpected engine response");
    return Buffer.from(line.value, "hex");
  }

  async start(payer: string) {
    this.send({ kind: "payer", payer });
    const line = await this.lines.next();
    if (line.done || line.value.length > 256) throw Error("Missing account review");
    const setup = JSON.parse(line.value);
    if (typeof setup?.commitment !== "string" || !/^[a-f0-9]{64}$/.test(setup.commitment))
      throw Error("Invalid commitment");
    return { commitment: Buffer.from(setup.commitment, "hex"), transfer: checkedTransfer(setup) };
  }

  async review(wallet: string) {
    this.send({ kind: "ready", wallet });
    const line = await this.lines.next();
    if (line.done || !["renew", "approve", "pay"].includes(line.value)) throw Error("No review");
    return line.value;
  }

  async signature(request: object) {
    this.send({ kind: "authorize", ...request });
    return this.receive(2 * (1312 + 2420));
  }

  capture(hash: string, envelope: string) {
    // A renewal consumes a payer sequence number. Preserve every signed envelope.
    this.envelopes[hash] = envelope;
  }

  finish(report: { payer: string; wallet: string }) {
    const dir = ".cache/testnet";
    mkdirSync(dir, { recursive: true, mode: 0o700 });
    // Only public, signed transaction envelopes. No raw sensor data, seeds or device material.
    writeFileSync(
      `${dir}/${report.wallet}.json`,
      `${JSON.stringify({ ...report, envelopes: this.envelopes }, null, 2)}\n`,
      { flag: "wx", mode: 0o600 },
    );
    this.send({ kind: "complete" });
  }

  close() {
    process.stdin.destroy();
  }
}

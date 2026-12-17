/** Private IPC with the replay engine. The disposable payer lives only in this process. */
import { mkdirSync, writeFileSync } from "node:fs";
import { createInterface } from "node:readline";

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
    return this.receive(64);
  }

  async review(wallet: string) {
    this.send({ kind: "ready", wallet });
    const line = await this.lines.next();
    if (line.done || line.value !== "approve") throw Error("No review");
  }

  async signature(request: object) {
    this.send({ kind: "authorize", ...request });
    return this.receive(2 * (1312 + 2420));
  }

  capture(hash: string, envelope: string) {
    this.envelopes[hash] = envelope;
  }

  finish(report: { payer: string }) {
    const dir = ".cache/testnet";
    mkdirSync(dir, { recursive: true, mode: 0o700 });
    // Only public, signed transaction envelopes. No raw sensor data, seeds or device material.
    writeFileSync(
      `${dir}/${report.payer}.json`,
      `${JSON.stringify({ ...report, envelopes: this.envelopes }, null, 2)}\n`,
      { flag: "wx", mode: 0o600 },
    );
    this.send({ kind: "complete" });
  }

  close() {
    process.stdin.destroy();
  }
}

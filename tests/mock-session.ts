import { appendFile, mkdir } from "node:fs/promises";
import { test as base } from "@playwright/test";
import type { Account } from "../packages/protocol/index";
import { engineUrl as engine } from "./loopback";

// The mock generates a fresh activity ID for each local settlement or refusal.
// Each test starts with one in-memory session and shares no network wallet.
export const test = base.extend<{ journal: undefined }>({
  journal: [
    async ({ request }, use, info) => {
      const snapshot = async (): Promise<Account> => {
        const result = await request.get(`${engine}/account`);
        const value: Account = await result.json();
        if (!result.ok() || value.mode !== "mock") throw Error("Expected a mock account");
        return value;
      };
      const initial = await snapshot();
      const ids = new Set(initial.history.map((row) => row.id));
      try {
        await use(undefined);
      } finally {
        const wallet = await snapshot();
        const rows = wallet.history
          .filter(
            (row) =>
              !ids.has(row.id) &&
              !["mock-funding", "mock-limit", "mock-seat", "mock-shopping", "mock-first"].includes(
                row.id,
              ),
          )
          .reverse();
        if (rows.length) {
          const path = ".cache/ui-tests";
          await mkdir(path, { recursive: true });
          const report = rows
            .map(
              (row) =>
                `| ${new Date(row.at).toISOString()} | ${row.id} | ${row.kind} | ${row.amount} ${row.asset} | ${row.party} | ${row.detail} |`,
            )
            .join("\n");
          await appendFile(
            `${path}/mock-transactions.md`,
            `## ${info.title}\n\nMOCK · in memory · no ledger submission\n\n| UTC | Activity | Result | Amount | Party | Details |\n| --- | --- | --- | --- | --- | --- |\n${report}\n\n`,
          );
        }
      }
    },
    { auto: true },
  ],
});

import { defineConfig } from "@playwright/test";

const replay = process.env.NOHA_E2E === "replay";
const url = "http://127.0.0.1:3000";
export default defineConfig({
  testDir: "./tests",
  testMatch: replay
    ? "replay.spec.ts"
    : ["monitor.spec.ts", "identity.spec.ts", "wallet.spec.ts", "site.spec.ts"],
  workers: 1,
  use: { channel: process.env.NOHA_BROWSER || undefined },
  webServer: replay
    ? {
        command: "env -u NOHA_RECORDINGS -u NOHA_VAULT_DIR NOHA_OPEN=0 make demo",
        gracefulShutdown: { signal: "SIGTERM", timeout: 10000 },
        url,
        timeout: 150000,
      }
    : [
        { command: "make mock", url: "http://127.0.0.1:8787/health" },
        {
          command:
            process.env.NOHA_PRODUCTION === "1"
              ? "corepack pnpm --filter web start"
              : "corepack pnpm --filter web dev",
          url,
          timeout: 90000,
        },
      ],
});

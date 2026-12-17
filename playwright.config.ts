import { defineConfig } from "@playwright/test";
import { engineUrl, port, webUrl as url } from "./tests/loopback";

const journey = process.env.NOHA_E2E === "stellar" || process.env.NOHA_E2E === "onboarding";
const replay = journey || process.env.NOHA_E2E === "replay";

export default defineConfig({
  testDir: "./tests",
  testMatch: journey
    ? "stellar.spec.ts"
    : replay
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
        { command: "make mock", url: `${engineUrl}/health` },
        {
          command: `PORT=${port} make web`,
          url,
          timeout: 90000,
        },
      ],
});

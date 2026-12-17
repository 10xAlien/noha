import { defineConfig } from "@playwright/test";
import { engineUrl, port, webUrl as url } from "./tests/loopback";

const journey = process.env.NOHA_E2E === "stellar" || process.env.NOHA_E2E === "onboarding";
const passkey = process.env.NOHA_E2E === "passkey";
const unified = passkey || process.env.NOHA_E2E === "unified";
const muse = unified || process.env.NOHA_E2E === "muse";
const replay = muse || journey || process.env.NOHA_E2E === "replay";

export default defineConfig({
  testDir: "./tests",
  testMatch: passkey
    ? "guarded-passkey.spec.ts"
    : muse
      ? "muse.spec.ts"
      : journey
        ? "stellar.spec.ts"
        : replay
          ? "replay.spec.ts"
          : [
              "monitor.spec.ts",
              "identity.spec.ts",
              "wallet.spec.ts",
              "site.spec.ts",
              "live.spec.ts",
            ],
  workers: 1,
  use: { channel: process.env.NOHA_BROWSER || undefined },
  webServer: replay
    ? {
        command: `env -u NOHA_RECORDINGS -u NOHA_VAULT_DIR NOHA_OPEN=0 make ${unified ? "wallet-local" : muse && process.env.NOHA_MUSE_V7 === "1" ? "muse-v7-local" : muse && process.env.NOHA_MUSE_V6 === "1" ? "muse-v6-local" : muse && process.env.NOHA_MUSE_V5 === "1" ? "muse-v5-local" : muse && process.env.NOHA_MUSE_V4 === "1" ? "muse-local" : "demo-native"}`,
        env: muse
          ? { NOHA_MUSE: "1", NOHA_TESTNET: "0" }
          : journey && process.env.NOHA_MUSE === "1"
            ? { NOHA_MUSE: "1", NOHA_TESTNET: "1" }
            : { NOHA_MUSE: "0" },
        gracefulShutdown: { signal: "SIGTERM", timeout: 10000 },
        // The launcher checks both the engine and the UI before announcing readiness.
        wait: { stdout: /Noha · REPLAY · http:\/\/localhost:/ },
        timeout: 180000,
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

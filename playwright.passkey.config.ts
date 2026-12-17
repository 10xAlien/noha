// Isolate the test listeners when the normal local wallet is running. Chrome still
// uses the contract's exact origin for WebAuthn, including its normal port.
import { defineConfig } from "@playwright/test";

const pair = process.env.NOHA_TEST_PAIR;
if (!pair || !/^[a-f0-9]{64}$/.test(pair) || process.env.NOHA_E2E !== "passkey")
  throw Error("Supply a fresh local test pairing and select the passkey test.");

export default defineConfig({
  testDir: "./tests",
  testMatch: "guarded-passkey.spec.ts",
  workers: 1,
  metadata: { isolatedPasskey: true },
  use: {
    channel: process.env.NOHA_BROWSER || "chrome",
    launchOptions: {
      args: [
        "--host-resolver-rules=MAP localhost:3000 127.0.0.1:3057, MAP 127.0.0.1:8787 127.0.0.1:8844",
      ],
    },
  },
  webServer: [
    {
      command:
        "make guarded-local-build && env -u NOHA_RECORDINGS -u NOHA_VAULT_DIR .venv/bin/python -m uvicorn noha.replay:create_app --factory --host 127.0.0.1 --port 8844",
      env: {
        NOHA_INSTANCE: "0",
        NOHA_MUSE: "1",
        NOHA_MUSE_V6: process.env.NOHA_MUSE_V7 === "1" ? "0" : "1",
        NOHA_TESTNET: "0",
        NOHA_OFFLINE: "1",
        NOHA_UNIFIED: "1",
        NOHA_GUARDED_LOCAL: "1",
        NOHA_PAIRING: pair,
        NUMBA_NUM_THREADS: "1",
        PYTHONPATH: "services/neuro:.",
      },
      gracefulShutdown: { signal: "SIGTERM", timeout: 10000 },
      url: "http://127.0.0.1:8844/health",
      timeout: 180_000,
    },
    {
      command: "env -u NOHA_TEST_PAIR NOHA_PRODUCTION=1 PORT=3057 make web",
      gracefulShutdown: { signal: "SIGTERM", timeout: 10000 },
      url: "http://127.0.0.1:3057/",
      timeout: 60_000,
    },
  ],
});

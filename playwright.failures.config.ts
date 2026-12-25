import { existsSync } from "node:fs";
import { defineConfig } from "@playwright/test";

// The test answers every request itself, so it needs neither a server nor testnet.
export default defineConfig({
  testDir: "./tests",
  testMatch: "failures.spec.ts",
  workers: 1,
  retries: 0,
  timeout: 240_000,
  outputDir: ".cache/failures",
  use: {
    channel:
      process.env.NOHA_BROWSER || (existsSync("/Applications/Google Chrome.app") ? "chrome" : undefined),
    viewport: { width: 1360, height: 900 },
  },
});

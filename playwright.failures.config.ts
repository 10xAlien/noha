import { existsSync } from "node:fs";
import { defineConfig } from "@playwright/test";

// The tests answer every request themselves, so they need neither a server nor testnet.
export default defineConfig({
  testDir: "./tests",
  testMatch: ["browser-wallet.spec.ts", "failures.spec.ts"],
  fullyParallel: true,
  workers: 2,
  retries: 0,
  timeout: 240_000,
  outputDir: ".cache/failures",
  use: {
    channel:
      process.env.NOHA_BROWSER || (existsSync("/Applications/Google Chrome.app") ? "chrome" : undefined),
    viewport: { width: 1360, height: 900 },
  },
});

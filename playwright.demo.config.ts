import { defineConfig } from "@playwright/test";

const url = new URL(process.env.NOHA_DEMO_URL ?? "http://localhost:3000");
if (!["localhost", "127.0.0.1"].includes(url.hostname) || url.protocol !== "http:")
  throw Error("Set NOHA_DEMO_URL to the local console URL.");

export default defineConfig({
  testDir: "./tests",
  testMatch: process.env.NOHA_DEMO_PAYMENT === "1" ? "demo-payment.spec.ts" : "demo.spec.ts",
  workers: 1,
  retries: 0,
  timeout: 3_600_000,
  use: {
    baseURL: url.origin,
    channel: process.env.NOHA_BROWSER || undefined,
    viewport: { width: 1440, height: 900 },
  },
});

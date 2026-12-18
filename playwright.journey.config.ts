import { existsSync } from "node:fs";
import { defineConfig } from "@playwright/test";

const url = new URL(process.env.BASE_URL ?? "http://localhost:3000");
if (url.protocol !== "https:" && !["localhost", "127.0.0.1"].includes(url.hostname))
  throw Error("Use HTTPS or a loopback address.");
export default defineConfig({
  testDir: "./tests",
  testMatch: "journey.spec.ts",
  workers: 1,
  retries: 0,
  timeout: 1_500_000,
  outputDir: `.cache/journey/${url.hostname}`,
  expect: { timeout: 60_000 },
  use: {
    baseURL: url.origin,
    actionTimeout: 30000,
    channel: process.env.NOHA_BROWSER || (existsSync("/Applications/Google Chrome.app") ? "chrome" : undefined),
    viewport: { width: 1360, height: 900 },
    trace: "off",
    video: "off",
  },
});

import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  use: { channel: process.env.NOHA_BROWSER || undefined },
  webServer: [
    { command: "make mock", url: "http://127.0.0.1:8787/health" },
    { command: "corepack pnpm --filter web dev", url: "http://127.0.0.1:3000", timeout: 90000 },
  ],
});

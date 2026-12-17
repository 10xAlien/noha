import { expect, test } from "@playwright/test";
import type { Attack } from "../packages/protocol/index";

const cases = [
  "impostor",
  "replay",
  "synthetic",
  "edited",
  "stolen_device",
  "helper_leak",
  "forged_signature",
  "signature_replay",
  "stale_heartbeat",
  "fee_payer",
] as const satisfies readonly Attack["scenario"][];

// Run explicitly against the already-running Compose app. REPLAYED submits real
// attempts from disposable testnet accounts. MOCK must stay entirely local.
test("Judge Mode and every Attack Lab scenario", async ({ page, context }) => {
  const errors: string[] = [];
  const submissions: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (req) => {
    if (req.method() === "POST" && req.url().includes("/vault/attacks/"))
      submissions.push(req.url().split("/").at(-1) ?? "");
  });
  await page.goto("/");
  const mode = page.locator(".topbar .mode > span").first();
  await expect(mode).toHaveText(/^(REPLAYED|MOCK)$/, { timeout: 30_000 });
  const source = await mode.innerText();
  if (process.env.NOHA_EXPECT_MODE) expect(source).toBe(process.env.NOHA_EXPECT_MODE);
  console.log(`Console source ${source}`);
  await page.getByRole("button", { name: "Judge mode", exact: true }).click();
  const guide = page.getByRole("dialog", { name: "Judge mode" });
  for (let step = 1; step <= 11; step++) {
    await expect(guide).toContainText(`${source} · Step ${step} of 11`);
    const next = guide.getByRole("button", {
      name: step === 11 ? "Finish tour" : "Next",
      exact: true,
    });
    await expect(next).toBeInViewport();
    await next.click();
  }
  await expect(guide).toHaveCount(0);
  expect(submissions).toEqual([]);
  await page.getByRole("button", { name: "Attack Lab", exact: true }).click();
  await expect(page.locator(".case-list [data-scenario]")).toHaveCount(cases.length);
  const receipts = new Set<string>();
  for (const scenario of cases) {
    await test.step(scenario, async () => {
      await page.locator(`[data-scenario="${scenario}"]`).click();
      if (scenario === "fee_payer")
        await expect(page.getByText("Simulated fee-payer compromise")).toBeVisible();
      await page.getByRole("button", { name: "Run attack", exact: true }).click();
      const outcome = page.locator(".run-box .outcome");
      await expect(outcome).toBeVisible({ timeout: source === "MOCK" ? 12_000 : 450_000 });
      if (source === "MOCK") {
        await expect(outcome).toContainText("Blocked by the local check");
        await expect(page.locator(".run-box a")).toHaveCount(0);
        return;
      }
      const detail = await outcome.innerText();
      expect.soft(detail, scenario).toContain("Blocked on chain");
      const receipt = outcome.getByRole("link");
      if ((await receipt.count()) !== 1) {
        errors.push(`${scenario}: ${detail}`);
        return;
      }
      const hash = await receipt.locator("code").innerText();
      expect(hash).toMatch(/^[0-9a-f]{64}$/);
      expect.soft(receipts.has(hash), scenario).toBe(false);
      receipts.add(hash);
      const href = `https://stellar.expert/explorer/testnet/tx/${hash}`;
      await expect(receipt).toHaveAttribute("href", href);
      console.log(`${scenario} ${href}`);
      const explorer = await context.newPage();
      try {
        await expect(async () => {
          const response = await explorer.goto(href, { waitUntil: "commit", timeout: 20_000 });
          expect(response?.ok(), href).toBe(true);
          await expect(explorer.locator("body"), href).toContainText(hash.slice(0, 6), {
            timeout: 25_000,
          });
        }).toPass({ timeout: 135_000, intervals: [1500, 5000] });
        console.log("Verified", href);
      } catch {
        errors.push(`Explorer unavailable for ${hash}`);
      } finally {
        await explorer.close();
      }
    });
  }
  expect(submissions).toEqual(source === "MOCK" ? [] : cases);
  expect(errors).toEqual([]);
});

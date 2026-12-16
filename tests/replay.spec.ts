import { expect, test } from "@playwright/test";

for (const width of [1440, 390]) {
  test(`replay summaries stay distinct from the mock at ${width}px`, async ({ page }) => {
    test.setTimeout(180_000);
    await page.setViewportSize({ width, height: 890 });
    await page.goto("http://127.0.0.1:3000");
    await expect(page.getByText("REPLAYED", { exact: true })).toBeVisible({ timeout: 30000 });
    await expect(page.getByRole("paragraph").filter({ hasText: /T9\/T10 proxies/ })).toBeVisible();
    await expect(page.getByText("eeg.bands").first()).toBeVisible();
    const trial = page
      .getByRole("listitem")
      .filter({ hasText: "auth.trial" })
      .filter({ hasText: /"status":"(verified|failed)"/ })
      .first();
    await expect(trial).toBeVisible({ timeout: 130_000 });
    await expect(trial).toContainText('"status":"verified"');
    await expect(trial).toContainText('"simulatedResponse":true');
    await expect(trial).toContainText('"localOnly":true');
    await expect(trial).toContainText(/"finishedAt":\d+/);
    await expect(page.getByRole("button", { name: "Simulate payment" })).toHaveCount(0);
    await page.getByRole("button", { name: "Pause" }).click();
    await expect(page.getByRole("button", { name: "Resume" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
      width,
    );
    if (process.env.NOHA_SCREENSHOTS === "1")
      await page.screenshot({ path: `test-results/replay-${width}.png`, fullPage: true });
  });
}

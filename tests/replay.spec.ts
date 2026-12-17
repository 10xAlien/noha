import { expect, test } from "@playwright/test";

for (const width of [1440, 390]) {
  test(`replay summaries stay distinct from the mock at ${width}px`, async ({ page }) => {
    test.setTimeout(180_000);
    await page.setViewportSize({ width, height: 890 });
    await page.goto("http://127.0.0.1:3000");
    await expect(page.getByText("REPLAYED", { exact: true })).toBeVisible({ timeout: 30000 });
    await expect(page.getByText(/T9\/T10 proxies/)).toBeVisible();
    await expect(page.locator(".bars .bar")).toHaveCount(5);
    const trial = page.locator(".trial");
    await expect(trial).toContainText("verified", { timeout: 130_000 });
    await expect(trial).toContainText("Simulated blink response · local only");
    await expect(trial).toContainText("Finished");
    await expect(page.locator(".pill")).toBeDisabled();
    await expect(page.locator(".trace").first()).toHaveAttribute(
      "aria-label",
      /raw signal unavailable/,
    );
    await expect(page.locator(".smart button")).toBeDisabled();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
      width,
    );
    if (process.env.NOHA_SCREENSHOTS === "1")
      await page.screenshot({ path: `test-results/replay-${width}.png`, fullPage: true });
  });
}
test("replay serves historical controls and keeps both visit studies separate", async ({
  page,
}) => {
  await page.goto("http://127.0.0.1:3000");
  const { steps, data } = await page.evaluate(async () => {
    const metrics = await fetch("http://127.0.0.1:8787/metrics");
    if (!metrics.ok) throw new Error("Missing replay metrics");
    const data = await metrics.json();
    const steps = await new Promise<string[]>((resolve, reject) => {
      const ws = new WebSocket("ws://127.0.0.1:8787/ws?evidence=1");
      const rows: string[] = [];
      let labeled = false;
      ws.onmessage = ({ data }) => {
        const event = JSON.parse(data);
        if (event.mode !== "replay") return reject(new Error("Unexpected stream mode"));
        if (event.type === "system.mode") {
          labeled = event.data.labels.some((label: string) =>
            label.startsWith("Archived controls"),
          );
        } else if (event.type === "attack.step" && labeled) {
          rows.push(event.data.status);
        } else if (event.type === "eeg.quality") {
          resolve(rows);
          ws.close();
        } else reject(new Error("Unexpected evidence sequence"));
      };
      ws.onclose = () => reject(new Error("Archive stream ended early"));
    });
    return { steps, data };
  });
  expect(steps).toHaveLength(10);
  expect(steps.filter((step) => step === "accepted")).toHaveLength(3);
  expect(steps.filter((step) => step === "blocked")).toHaveLength(7);
  expect(data.mode).toBe("replay");
  expect(data.measurements.external_longterm_four_joint_other_attempts).toBe(480);
  expect(data.measurements.external_holdout_four_joint_other_attempts).toBe(312);
  expect(data.measurements.external_holdout_four_joint_owners_all).toBe(6);
});

test("the console separates the historical control, lab cap and external site cohorts", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  async function capture(frame: string) {
    if (process.env.NOHA_SCREENSHOTS === "1")
      await page.screenshot({ path: `.cache/ui/built/${frame}-1440.png` });
  }
  await page.goto("http://127.0.0.1:3000/?view=attacks");
  await page.getByRole("button", { name: /Forged signature/ }).click();
  await page.getByRole("button", { name: "Read evidence" }).click();
  await expect(page.getByText("Blocked on chain · archived")).toBeVisible();
  await capture("attack-lab-4-blocked-on-chain");
  await page.getByRole("button", { name: /Impostor/ }).click();
  await page.getByRole("button", { name: "Read evidence" }).click();
  await expect(page.getByText(/1\/675 passed with the 61-channel lab cap/)).toContainText("0/675");
  await capture("attack-lab-5-got-through-capped");
  await page.getByRole("button", { name: "Transparency" }).click();
  await expect(page.getByRole("table")).toContainText("31/45");
  await capture("transparency-1-overview");
  await page.getByRole("button", { name: "Other site" }).click();
  const rows = page.getByRole("row");
  await expect(rows.filter({ hasText: "Initial site transfer" })).toContainText("64–65/480");
  await expect(rows.filter({ hasText: "Reserved cohort" })).toContainText("0/312");
});

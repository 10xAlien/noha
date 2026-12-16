import { expect, test } from "@playwright/test";

test("shows a labeled stream and locks after losing presence", async ({ page }) => {
  await page.goto("http://127.0.0.1:3000");
  await expect(page.getByText("MOCK", { exact: true })).toBeVisible();
  await expect(page.getByText("eeg.quality").first()).toBeVisible();
  const pay = page.getByRole("button", { name: "Simulate payment" });
  await page.getByRole("button", { name: "Simulate blink" }).click();
  await expect(pay).toBeEnabled();
  await pay.click();
  await expect(page.getByText(/"status":"success"/).first()).toBeVisible();
  await page.getByRole("button", { name: "Remove headset" }).click();
  await expect(page.getByText("LOCKED headset off")).toBeVisible();
  await expect(pay).toBeDisabled();
});

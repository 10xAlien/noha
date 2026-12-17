import { expect, type Page } from "@playwright/test";
import { engineUrl as engine, webUrl } from "./loopback";
import { test } from "./mock-session";

const web = `${webUrl}/`;

const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });

test.beforeEach(async ({ request }) => {
  expect((await request.post(`${engine}/mock/reset`)).ok()).toBe(true);
  expect((await request.post(`${engine}/liveness/challenge`)).ok()).toBe(true);
});

test("send validates the Stellar checksum, exact allowance and awake state", async ({
  page,
  request,
}) => {
  await page.goto(`${web}?view=wallet`);
  await button(page, "Send").click();
  const amount = page.getByLabel("You send");
  const review = button(page, "Review");
  await amount.click();
  const underline = "rgb(190, 194, 204) 0px 2px 0px 0px";
  await expect(amount).toHaveCSS("box-shadow", underline);
  if (process.env.NOHA_SCREENSHOTS) await page.screenshot({ path: ".cache/ui/amount-focused.png" });
  await amount.press("Tab");
  await page.keyboard.press("Shift+Tab");
  await expect(amount).toBeFocused();
  await expect(amount).toHaveCSS("box-shadow", underline);
  await button(page, "Max").click();
  await expect(amount).toHaveValue("154.00");
  await expect(review).toBeEnabled();
  await amount.fill("154.0000001");
  await expect(page.getByText("Over today’s limit")).toBeVisible();
  await expect(review).toBeDisabled();
  await amount.fill("0.00000001");
  await expect(review).toBeDisabled();
  await button(page, "25").click();
  await button(page, "Clear recipient").click();
  const address = page.getByPlaceholder("Stellar G address");
  const valid = "GDDGWOELEPMVX6GVEPSIDBR4LFDZNDL6GUHEU3KXZUNFQCWIWCZAWIKK";
  await address.fill(`${valid.slice(0, -1)}A`);
  await expect(page.getByText("Invalid", { exact: true })).toBeVisible();
  await expect(review).toBeDisabled();
  await address.fill(valid);
  await expect(page.getByText("Valid", { exact: true })).toBeVisible();
  await expect(review).toBeEnabled();
  await request.post(`${engine}/mock/alertness`, { data: { state: "drowsy" } });
  await expect(review).toBeDisabled();
  await request.post(`${engine}/mock/alertness`, { data: { state: "awake" } });
  await expect(page.getByText("Acquiring", { exact: true })).toBeVisible();
  await expect(review).toBeDisabled();
});

test("phone wallet has a readable balance, history and local-only activity details", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${web}?view=wallet`);
  await expect(button(page, "Assets")).toHaveAttribute("aria-pressed", "true");
  await button(page, "Receive").click();
  await expect(page.getByText("Deposit address unavailable")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(button(page, "Receive")).toBeFocused();
  await button(page, "Activity").click();
  await button(page, "View history").click();
  await button(page, "Refused").click();
  await expect(page.getByText("Heartbeat expired")).toBeVisible();
  await expect(page.getByText("Sent to Ada")).toHaveCount(0);
  await button(page, "Sent").click();
  await page.getByRole("button", { name: /Sent to Ada/ }).click();
  await expect(page.getByRole("dialog")).toContainText("No submission");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await button(page, "Done").click();
});

test("agent escalation records one payment and clears the pending request", async ({
  page,
  request,
}) => {
  await page.goto(`${web}?view=agents`);
  await button(page, "Approve with your mind").click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("Northwind Air");
  await dialog.getByRole("button", { name: "Approve with your mind" }).click();
  await expect(dialog.getByRole("button", { name: "Done" })).toBeVisible({ timeout: 15000 });
  await button(page, "Done").click();
  await expect(page.getByText("Nothing waiting")).toBeVisible();
  const account = await (await request.get(`${engine}/account`)).json();
  expect(account.spentToday).toBe("132.00");
  expect(account.history[0]).toMatchObject({
    kind: "agent",
    party: "Northwind Air",
    amount: "86.00",
  });
});

test("deny and allowlist changes leave balances intact", async ({ page, request }) => {
  await page.goto(`${web}?view=agents`);
  await button(page, "Deny").click();
  await expect(page.getByText("You denied Northwind Air")).toBeVisible();
  await button(page, "Add merchant").click();
  await page.getByLabel("Mock merchant name").fill("Cafe");
  await page.getByRole("dialog").getByRole("button", { name: "Add merchant" }).click();
  await expect(page.getByText("Cafe", { exact: true })).toBeVisible();
  const account = await (await request.get(`${engine}/account`)).json();
  expect(account.spentToday).toBe("46.00");
  expect(account.allowlist).toContain("Cafe");
});

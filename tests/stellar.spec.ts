import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import type { TestnetState, VaultSnapshot } from "../packages/protocol/index";
import { engineUrl, localUrl } from "./loopback";
import { completeOnboarding } from "./onboarding";

test("landing page, enrollment, recovery and Stellar testnet review", async ({ page, request }) => {
  test.setTimeout(600000);
  const btn = (name: string) => page.getByRole("button", { name, exact: true });
  const vault = `${engineUrl}/vault`;
  const headers = { origin: localUrl, "X-Noha-Vault": "1" };
  const state = async (): Promise<TestnetState> =>
    (await request.get(`${vault}/testnet`, { headers })).json();
  const account = async (): Promise<VaultSnapshot> =>
    (await request.get(vault, { headers })).json();
  const errors: string[] = [];
  const writes: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (req) => {
    if (req.method() === "POST" && req.url().includes("/vault/testnet/")) writes.push(req.url());
  });
  const shot = async (label: string) => {
    if (process.env.NOHA_SCREENSHOTS === "1") {
      await page.evaluate(async () => {
        await document.fonts.ready;
        await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      });
      await page.screenshot({
        path: `.cache/stellar-ui/${label}.png`,
        fullPage: true,
        animations: "disabled",
      });
    }
  };
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${localUrl}/site`);
  await page.getByRole("link", { name: "Get started", exact: true }).first().click();
  await expect(page).toHaveURL(`${localUrl}/?view=onboarding`);
  const commitment = await completeOnboarding(page);
  await shot("console");
  await btn("Open Stellar testnet").click();
  await expect(btn("Create and fund")).toBeEnabled();
  expect((await state()).phase).toBe("idle");
  expect(writes).toEqual([]);
  await shot("create");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("mobile-create");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  const submit = process.env.NOHA_E2E === "stellar";
  if (!submit) {
    await btn("Local wallet").click();
    await expect(page.getByText("500.00", { exact: false }).first()).toBeVisible();
    await btn("Open Stellar testnet").click();
    await expect(btn("Create and fund")).toBeEnabled();
    // A prior signer’s public ledger may still exist after a fresh enrollment.
    const previous = JSON.parse(readFileSync("deployments/console.json", "utf8"));
    const initial = await state();
    const result: TestnetState = {
      ...initial,
      commitment: previous.commitment,
      payer: previous.payer,
      wallet: previous.wallet,
      phase: "complete",
      steps: Object.entries(previous.receipts).map(([action]) => ({
        action: action as TestnetState["steps"][number]["action"],
        hash: previous.receipts[action].hash,
        status: "SUCCESS",
        ledger: String(previous.receipts[action].ledger),
        fee: previous.receipts[action].feeStroops,
      })),
    };
    expect(previous.commitment).not.toBe(commitment);
    await page.route(`${vault}/testnet`, (route) => route.fulfill({ json: result }));
    await page.reload();
    await expect(btn("Create and fund")).toBeEnabled();
    await expect(page.getByRole("heading", { name: "Payment confirmed" })).toHaveCount(0);
    await page.getByText("Previous signer’s activity").click();
    await expect(btn("Download previous proof")).toBeVisible();
    await shot("previous-signer");
    result.phase = "funded";
    result.commitment = commitment;
    result.steps = result.steps.filter((s) => ["deploy", "fund"].includes(s.action));
    await page.reload();
    await expect(btn("Approve with your mind")).toBeVisible();
    const snapshot = await account();
    expect(
      (
        await request.post(`${vault}/lock`, { headers, data: { revision: snapshot.revision } })
      ).ok(),
    ).toBeTruthy();
    await expect(btn("Unlock with EEG")).toBeVisible();
    await btn("Unlock with EEG").click();
    await btn("Unlock vault").click();
    await btn("Return to testnet").click({ timeout: 90000 });
    await expect(btn("Approve with your mind")).toBeEnabled();
    await expect(page.getByLabel("Payment reading")).toHaveValue("5");
    expect(writes).toEqual([]);
    expect(errors).toEqual([]);
    return;
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  const waitFor = async (phase: string) => {
    await expect
      .poll(async () => (await state()).phase, { timeout: 195000, intervals: [500, 1000, 2000] })
      .toMatch(new RegExp(`^(${phase}|failed)$`));
    const result = await state();
    console.log(
      result.phase,
      result.steps.map((row) => [row.action, row.status, row.hash]),
    );
    expect(result.phase).toBe(phase);
    expect(result.commitment).toBe(commitment);
    return result;
  };
  await btn("Create and fund").click();
  await expect(page.getByRole("heading", { name: "Creating your account" })).toBeVisible();
  await shot("deploying");
  await page.reload();
  const ready = await waitFor("funded");
  expect(ready.steps.map((s) => s.action)).toEqual(["Friendbot", "deploy", "fund"]);
  expect(writes).toEqual([`${vault}/testnet/create`]);
  await expect(page.getByRole("heading", { name: "Return 1 XLM?" })).toBeVisible({
    timeout: 12000,
  });
  if (!(await btn("Approve with your mind").isVisible())) {
    await page.getByRole("button", { name: /^(Refresh unlock|Unlock with EEG)$/ }).click();
    await btn("Unlock vault").click();
    await btn("Return to testnet").click({ timeout: 90000 });
  }
  await expect(page.getByLabel("Payment reading")).toHaveValue("5");
  await expect(page.locator(".stellar-ticket")).toContainText(ready.payer ?? "missing");
  await shot("review");
  await btn("Approve with your mind").click();
  await expect(page.getByRole("heading", { name: "Verifying both readings" })).toBeVisible();
  await shot("signing");
  const finished = await waitFor("complete");
  await expect(page.getByRole("heading", { name: "Payment confirmed" })).toBeVisible({
    timeout: 12000,
  });
  expect(finished.steps.map((s) => s.action)).toEqual([
    "Friendbot",
    "deploy",
    "fund",
    "heartbeat",
    "payment",
  ]);
  for (const step of finished.steps) {
    expect(step.status).toBe("SUCCESS");
    expect(step.hash).toMatch(/^[a-f0-9]{64}$/);
    expect(await page.locator(`a[href$="${step.hash}"]`).count()).toBeGreaterThan(0);
  }
  expect(writes).toEqual([`${vault}/testnet/create`, `${vault}/testnet/pay`]);
  const after = await account();
  expect(after.unlockedUntil).toBeNull();
  expect(after.account?.balances.XLM).toBe("500.00");
  expect(after.account?.history).toHaveLength(0);
  await shot("confirmed");
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    btn("Download proof").click(),
  ]);
  const path = ".cache/stellar-ui/receipt.json";
  await download.saveAs(path);
  const receipt = JSON.parse(readFileSync(path, "utf8"));
  expect(receipt.commitment).toBe(commitment);
  expect(receipt.wallet).toBe(finished.wallet);
  expect(receipt.receipts.payment.hash).toBe(finished.steps.at(-1)?.hash);
  expect(Object.keys(receipt.envelopes)).toHaveLength(4);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await expect(btn("Download proof")).toBeVisible();
  await shot("mobile-confirmed");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  expect(errors).toEqual([]);
});

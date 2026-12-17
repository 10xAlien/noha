import { readdirSync, readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import type { TestnetState, VaultSnapshot } from "../packages/protocol/index";
import { engineUrl, localUrl } from "./loopback";
import { completeOnboarding } from "./onboarding";

test("landing page, enrollment, recovery and Stellar testnet review", async ({ page, request }) => {
  test.setTimeout(600000);
  const btn = (name: string) => page.getByRole("button", { name, exact: true });
  const muse = process.env.NOHA_MUSE === "1";
  const submit = process.env.NOHA_E2E === "stellar";
  const minute = muse ? "2" : "5";
  const amount = process.env.NOHA_TESTNET_AMOUNT ?? "1.00";
  const recipient = process.env.NOHA_TESTNET_RECIPIENT ?? null;
  const vault = `${engineUrl}/vault`;
  const headers = { origin: localUrl, "X-Noha-Vault": "1" };
  const state = async (): Promise<TestnetState> =>
    (await request.get(`${vault}/testnet`, { headers })).json();
  const account = async (): Promise<VaultSnapshot> =>
    (await request.get(vault, { headers })).json();
  await expect
    .poll(
      () =>
        request.get(`${engineUrl}/health`).then(
          (r) => r.ok(),
          () => false,
        ),
      { timeout: 120_000 },
    )
    .toBe(true);
  expect(await account()).toMatchObject({
    mode: "replay",
    local: false,
    persistent: false,
    testnet: true,
    owner: null,
    muse,
    ...(muse ? { museProfile: process.env.NOHA_MUSE_V4 === "1" ? "v4.2" : "v3.1" } : {}),
  });
  if (!submit) await page.route(`${vault}/testnet/*`, (route) => route.abort());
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
  const commitment = await completeOnboarding(page, muse);
  const enrolled = await account();
  expect(enrolled.lastProof).toMatchObject({ kind: "unlock", commitment, minute: muse ? 1 : 4 });
  const journal = ".cache/replay-transactions";
  const digest = enrolled.lastProof?.digest;
  const run = readdirSync(journal).find(
    (name) =>
      digest && name.endsWith(".md") && readFileSync(`${journal}/${name}`, "utf8").includes(digest),
  );
  if (!run) throw Error("No local unlock journal");
  console.log(`Local authorization journal: ${journal}/${run}`);
  if (muse) {
    await expect(page.locator(".topbar")).toContainText(
      `Muse 2 ${enrolled.museProfile} · Local signing and Stellar testnet`,
    );
    await expect(page.locator(".topbar")).not.toContainText("Local signatures only");
  }
  await shot("console");
  await btn("Open Stellar testnet").click();
  await expect(btn("Create and fund")).toBeEnabled();
  expect((await state()).phase).toBe("idle");
  expect(writes).toEqual([]);
  const deposit = page.getByLabel("Deposit (test XLM)");
  const destination = page.getByLabel("Payment recipient");
  const address = page.getByLabel("Existing Stellar testnet account");
  await expect(deposit).toHaveValue("1.00");
  await expect(destination).toHaveValue("payer");
  if (submit) {
    await deposit.fill(amount);
    if (recipient) {
      await destination.selectOption("custom");
      await address.fill(recipient);
    }
    await expect(btn("Create and fund")).toBeEnabled();
  }
  await shot("create");
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("mobile-create");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  if (!submit) {
    const previous = JSON.parse(readFileSync("deployments/console.json", "utf8"));
    for (const invalid of ["0", "0.001", "1.01", "1e0", "-1"]) {
      await deposit.fill(invalid);
      await expect(btn("Create and fund")).toBeDisabled();
    }
    await deposit.fill("0.25");
    await destination.selectOption("custom");
    await expect(btn("Create and fund")).toBeDisabled();
    await address.fill(`G${"A".repeat(55)}`);
    await expect(btn("Create and fund")).toBeDisabled();
    await address.fill(previous.payer);
    await expect(btn("Create and fund")).toBeEnabled();
    await expect(page.locator(".stellar-ticket")).toContainText(previous.payer);
    await shot("custom-address");
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
    await btn("Local wallet").click();
    await expect(page.getByText("500.00", { exact: false }).first()).toBeVisible();
    await btn("Open Stellar testnet").click();
    await expect(btn("Create and fund")).toBeEnabled();
    // A prior signer’s public ledger may still exist after a fresh enrollment.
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
    result.amount = "0.25";
    result.recipient = previous.payer;
    result.steps = result.steps.filter((s) => ["deploy", "fund"].includes(s.action));
    await page.reload();
    await expect(btn("Approve with your mind")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Send 0.25 XLM?" })).toBeVisible();
    await expect(deposit).toHaveCount(0);
    await expect(page.locator(".stellar-ticket")).toContainText(previous.payer);
    await shot("custom-review");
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
    await expect(page.getByLabel("Payment reading")).toHaveValue(minute);
    if (muse)
      await expect(page.getByLabel("Payment reading").locator("option")).toHaveText([
        "Visit 4 · B",
      ]);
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
  expect(ready).toMatchObject({ amount, recipient });
  expect(writes).toEqual([`${vault}/testnet/create`]);
  const title = `${recipient ? "Send" : "Return"} ${amount === "1.00" ? "1" : amount} XLM?`;
  await expect(page.getByRole("heading", { name: title })).toBeVisible({
    timeout: 12000,
  });
  if (!(await btn("Approve with your mind").isVisible())) {
    await page.getByRole("button", { name: /^(Refresh unlock|Unlock with EEG)$/ }).click();
    await btn("Unlock vault").click();
    await btn("Return to testnet").click({ timeout: 90000 });
  }
  await expect(page.getByLabel("Payment reading")).toHaveValue(minute);
  await expect(page.locator(".stellar-ticket")).toContainText(
    recipient ?? ready.payer ?? "missing",
  );
  await expect(page.locator(".stellar-ticket")).toContainText(`${amount} test XLM`);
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
  expect(receipt.transfer).toEqual({ amount, recipient: recipient ?? finished.payer });
  expect(receipt.receipts.payment.hash).toBe(finished.steps.at(-1)?.hash);
  expect(Object.keys(receipt.envelopes)).toHaveLength(4);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await expect(btn("Download proof")).toBeVisible();
  await shot("mobile-confirmed");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  expect(errors).toEqual([]);
});

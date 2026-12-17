import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import type { VaultSnapshot } from "../packages/protocol/index";
import { completeOnboarding } from "./onboarding";

// Opt in against a fresh connected demo. The only recipient is the demo's testnet payer.
test.skip(process.env.NOHA_DEMO_PAYMENT !== "1", "Requires NOHA_DEMO_PAYMENT=1");
test.describe.configure({ mode: "serial" });

test("public Muse replay authorizes a Stellar testnet heartbeat and payment", async ({ page }) => {
  test.setTimeout(720_000);
  const btn = (name: string) => page.getByRole("button", { name, exact: true });
  const errors: string[] = [];
  const writes: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (req) => {
    if (req.method() === "POST" && req.url().includes("/vault/testnet/"))
      writes.push(new URL(req.url()).pathname);
  });
  const [initial] = await Promise.all([
    page.waitForResponse(
      (res) => res.url().endsWith("/vault") && res.request().method() === "GET",
      { timeout: 30_000 },
    ),
    page.goto("/"),
  ]);
  const vault: VaultSnapshot = await initial.json();
  expect(vault).toMatchObject({
    mode: "replay",
    muse: true,
    museProfile: "v3.1",
    testnet: true,
    persistent: false,
    owner: null,
  });
  await expect(page.locator(".topbar .mode")).toContainText("REPLAYED");
  await btn("Authentication").click();
  await completeOnboarding(page, true);
  await btn("Open Stellar testnet").click();
  await expect(btn("Create and fund")).toBeEnabled();
  const ledger = page.locator(".stellar-ledger li");
  await expect(ledger).toHaveCount(4);
  await expect(btn("awake")).toHaveAttribute("aria-pressed", "true");
  const amount = "0.25";
  await page.getByLabel("Deposit (test XLM)").fill(amount);
  await expect(page.getByLabel("Payment recipient")).toHaveValue("payer");
  expect(writes).toEqual([]);
  const title = page.locator(".stellar-main header h2");
  const waitFor = async (heading: string) => {
    await expect(title).toHaveText(
      new RegExp(`^(${heading.replace(/[.?]/g, "\\$&")}|Testnet run stopped|Payment recorded)$`),
      { timeout: 180_000 },
    );
    expect(await title.innerText(), await page.locator(".stellar-main header").innerText()).toBe(
      heading,
    );
  };
  await btn("Create and fund").click();
  await waitFor("Return 0.25 XLM?");
  const ticket = page.locator(".stellar-ticket");
  await expect(ticket).toContainText("Return to fee payer");
  await expect(ticket).toContainText("0.25 test XLM");
  const approve = btn("Approve with your mind");
  const reUnlock = async () => {
    if (await approve.isVisible()) return;
    await page
      .getByRole("button", { name: /^(Refresh unlock|Unlock with EEG)$/ })
      .click({ timeout: 10_000 });
    await btn("Unlock vault").click();
    await btn("Return to testnet").click({ timeout: 90_000 });
    await expect(approve).toBeEnabled();
  };
  await reUnlock();
  // Funding permits the automatic heartbeat, before any payment approval.
  const heartbeat = page.locator(".testnet-beat a");
  await expect(heartbeat).toHaveAttribute("title", /^[0-9a-f]{64}$/, { timeout: 90_000 });
  expect(writes).toEqual(["/vault/testnet/create"]);
  console.log("Automatic heartbeat", await heartbeat.getAttribute("href"));
  await reUnlock();
  await expect(page.getByLabel("Payment reading")).toHaveValue("2");
  await expect(ticket).toContainText("Visit 4 · A");
  await expect(ticket).toContainText("Visit 4 · B");
  await approve.click();
  await waitFor("Payment confirmed");
  expect(writes).toEqual(["/vault/testnet/create", "/vault/testnet/pay"]);
  expect(errors).toEqual([]);
});

// Rerun only this check with --grep receipts to inspect a completed run without spending.
test("download and open all payment receipts on Stellar Expert", async ({ page, context }) => {
  await page.route("**/vault/**", (route) =>
    route.request().method() === "POST" ? route.abort() : route.continue(),
  );
  await page.goto("/?view=testnet");
  await expect(page.locator(".topbar .mode")).toContainText("REPLAYED");
  await expect(page.getByRole("heading", { name: "Payment confirmed" })).toBeVisible({
    timeout: 30_000,
  });
  const ledger = page.locator(".stellar-ledger li");
  await expect(ledger).toHaveCount(4);
  const [file] = await Promise.all([
    page.waitForEvent("download", { timeout: 20_000 }),
    page.getByRole("button", { name: "Download proof" }).click(),
  ]);
  const proof = JSON.parse(await readFile(await file.path(), "utf8"));
  expect(proof).toMatchObject({
    network: "testnet",
    commitment: expect.stringMatching(/^[0-9a-f]{64}$/),
    wallet: expect.stringMatching(/^C[A-Z2-7]{55}$/),
    payer: expect.stringMatching(/^G[A-Z2-7]{55}$/),
    transfer: { amount: "0.25", recipient: proof.payer },
  });
  await page.getByText("Account details", { exact: true }).click();
  await expect(page.locator(".stellar-accounts")).toContainText(proof.commitment);
  await expect(page.locator(".stellar-accounts")).toContainText(proof.wallet);
  console.log("Contract", proof.wallet);
  const actions = ["deploy", "fund", "heartbeat", "payment"];
  for (const [index, action] of actions.entries()) {
    const receipt = proof.receipts[action];
    expect(receipt.status).toBe("SUCCESS");
    expect(receipt.hash).toMatch(/^[0-9a-f]{64}$/);
    expect(proof.envelopes[receipt.hash]).toBeTruthy();
    const row = ledger.nth(index);
    await expect(row).toHaveAttribute("data-state", "done");
    const url = `https://stellar.expert/explorer/testnet/tx/${receipt.hash}`;
    await expect(row.getByRole("link")).toHaveAttribute("href", url);
  }
  for (const receipt of [...Object.values(proof.receipts), ...proof.priorHeartbeats]) {
    const hash = receipt.hash;
    expect(receipt.status).toBe("SUCCESS");
    expect(hash).toMatch(/^[0-9a-f]{64}$/);
    expect(proof.envelopes[hash]).toBeTruthy();
    const url = `https://stellar.expert/explorer/testnet/tx/${hash}`;
    const explorer = await context.newPage();
    try {
      await expect(async () => {
        const response = await explorer.goto(url, { waitUntil: "commit", timeout: 20_000 });
        expect(response?.ok(), url).toBe(true);
        await expect(explorer.locator("body"), url).toContainText(hash.slice(0, 6), {
          timeout: 25_000,
        });
      }).toPass({ timeout: 135_000, intervals: [1500, 5000] });
      console.log("Verified", url);
    } finally {
      await explorer.close();
    }
  }
});

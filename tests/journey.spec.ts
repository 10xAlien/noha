import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import type { Attack } from "../packages/protocol/index";
import { checkBalance, externalDeposit, verifyTx } from "./journey-chain";

const scenarios = [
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

test("The same replay wallet can receive, pay, reopen, enforce policies and recover", async ({
  page,
  baseURL,
}) => {
  const errors: string[] = [];
  const ws: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (message) => {
    if (message.type() !== "error") return;
    const text = message.text();
    // The app repeats dropped requests itself. Everything else, such as a CSP violation, fails.
    if (text.startsWith("Failed to load resource: net::"))
      console.log(text, message.location().url);
    else errors.push(text);
  });
  page.on("websocket", (socket) => ws.push(socket.url()));
  const button = (name: string) => page.getByRole("button", { name, exact: true });
  const nav = (name: string) =>
    page
      .getByRole("navigation", { name: "Account" })
      .getByRole("button", { name, exact: true })
      .click();
  const alert = page.locator(".notices [role=alert]");
  const address = page.getByTestId("wallet-address");
  const last = page.getByTestId("last-receipt");
  const balance = page.getByTestId("balance");
  const output = (hash: string) => page.locator(`li[data-hash="${hash}"]`);
  const explorer = (hash: string) => `https://stellar.expert/explorer/testnet/tx/${hash}`;
  async function finish(label: string, timeout = 180000) {
    await expect(last.or(alert)).toBeVisible({ timeout });
    await expect(alert, await alert.allTextContents().then((v) => v.join())).toHaveCount(0);
    await expect(last).toContainText(label);
    const hash = await last.locator("a").getAttribute("title");
    expect(hash).toMatch(/^[0-9a-f]{64}$/);
    await expect(last.locator("a")).toHaveAttribute("href", explorer(String(hash)));
    console.log(label, hash);
    return String(hash);
  }
  async function unlock(visit: string) {
    await page.getByLabel("Return visit").selectOption(visit);
    await button("Unlock").click();
  }
  const response = await page.goto("/?view=onboarding");
  expect(response?.headers()["content-security-policy"]).toContain("script-src 'self';");
  await expect(page.getByText("Replayed EEG · public dataset", { exact: true })).toBeVisible();
  await page.getByRole("combobox", { name: "Participant", exact: true }).selectOption("5");
  await expect(page.getByLabel("Enrollment visit")).toHaveValue("2");
  await button("Enroll").click();
  await unlock("4");
  await button("Create and fund").click();
  const deposit = await finish("Friendbot deposit");
  const wallet = await address.innerText();
  expect(wallet).toMatch(/^C[A-Z2-7]{55}$/);
  console.log(baseURL, "wallet", wallet);
  await expect(balance).toHaveText("10.00");
  await verifyTx(deposit, "SUCCESS", wallet);
  const create = page.locator("li").filter({ hasText: "Create smart account" });
  const hash = await create.getAttribute("data-hash");
  console.log("Deploy", hash);
  await verifyTx(String(hash), "SUCCESS", wallet);
  await checkBalance(wallet, 100_000_000n);
  await nav("Receive");
  await expect(address).toHaveText(wallet);
  await expect(page.locator(".qr svg")).toBeVisible();
  await expect(button("Copy address")).toBeEnabled();
  await expect(button("Fund with Friendbot")).toBeEnabled();
  const incoming = await externalDeposit(wallet);
  console.log("Independent deposit", incoming.hash);
  await nav("Wallet");
  await expect(balance).toHaveText("11.25", { timeout: 90000 });
  await expect(output(incoming.hash)).toContainText("1.25 XLM");
  await checkBalance(wallet, 112_500_000n);
  await nav("Send");
  await page.getByLabel("Recipient address").fill(incoming.address);
  await page.getByLabel("Amount in XLM").fill("0.25");
  await button("Review payment").click();
  await expect(page.getByText(incoming.address, { exact: true })).toBeVisible();
  await button("Approve with EEG").click();
  const payment = await finish("Send XLM");
  await verifyTx(payment, "SUCCESS", wallet, {
    from: wallet,
    to: incoming.address,
    stroops: 2_500_000n,
  });
  await expect(output(payment)).toContainText("-0.25 XLM");
  await expect(output(incoming.hash).locator("a")).toHaveAttribute("href", explorer(incoming.hash));
  const heartbeat = await page
    .locator("li")
    .filter({ hasText: "Heartbeat" })
    .first()
    .getAttribute("data-hash");
  await verifyTx(String(heartbeat), "SUCCESS", wallet);
  console.log("Heartbeat", heartbeat);
  await nav("Wallet");
  await expect(balance).toHaveText("11.00");
  await checkBalance(wallet, 110_000_000n);
  await button("Sign out").click();
  await expect(button("Unlock")).toBeVisible();
  await page.reload();
  await unlock("5");
  await expect(address).toHaveText(wallet);
  await expect(balance).toHaveText("11.00");
  await nav("History");
  await expect(output(payment)).toContainText("-0.25 XLM");
  await nav("Attack Lab");
  await expect(page.locator("[data-scenario]")).toHaveCount(scenarios.length);
  const hashes = new Set<string>();
  for (const scenario of scenarios) {
    await test.step(scenario, async () => {
      await page.locator(`[data-scenario="${scenario}"]`).click();
      await button("Run attack").click();
      const tx = await finish(`Attack Lab · ${scenario} · FAILED`, 300000);
      const record = page.getByTestId(`receipt-${scenario}`);
      await expect(record).toContainText("Blocked on chain");
      await expect(record.locator("a")).toHaveAttribute("href", explorer(tx));
      await verifyTx(tx, "FAILED", wallet);
      hashes.add(tx);
    });
  }
  expect(hashes.size).toBe(10);
  await checkBalance(wallet, 110_000_000n);
  await nav("Agent guardrails");
  await button("Pay as agent").click();
  await verifyTx(await finish("Agent payment"), "SUCCESS", wallet);
  await expect(page.getByText("0.10 / 2.00 XLM")).toBeVisible();
  await button("Revoke agent").click();
  await button("Revoke permanently").click();
  await verifyTx(await finish("Revoke agent"), "SUCCESS", wallet);
  await expect(button("Pay as agent")).toBeDisabled();
  await checkBalance(wallet, 109_000_000n);
  await nav("Transparency");
  await expect(page.getByText(wallet, { exact: true })).toBeVisible();
  await nav("Security");
  // Keep the recovery code in this process. Never attach it to the test report.
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    button("Export backup").click(),
  ]);
  const code = await page.getByTestId("recovery-code").innerText();
  const bytes = await readFile(await download.path());
  expect(bytes.includes(wallet) || bytes.includes(code)).toBe(false);
  await button("Reset demo data").click();
  await button("Erase local data").click();
  await button("Restore backup").click();
  await page
    .getByLabel("Encrypted backup")
    .setInputFiles({ name: "wallet.json", mimeType: "application/json", buffer: bytes });
  await page.getByLabel("Recovery code").fill(code);
  await button("Restore wallet").click();
  await unlock("4");
  await expect(address).toHaveText(wallet);
  await expect(balance).toHaveText("10.90");
  await nav("History");
  for (const id of hashes) await expect(output(id)).toContainText("FAILED");
  await button("Judge Mode").click();
  const dialog = page.getByRole("dialog", { name: "Judge Mode" });
  for (let i = 1; i <= 11; i++) {
    await expect(dialog).toContainText(`Step ${i} of 11`);
    await button(i === 11 ? "Finish tour" : "Next").click();
  }
  await button("Sign out").click();
  await page.goto("/?network=mainnet");
  await expect(page.getByText(/Only Stellar testnet is supported/)).toBeVisible();
  await expect(button("Unlock")).toHaveCount(0);
  expect(ws).toEqual([]);
  expect(errors).toEqual([]);
});

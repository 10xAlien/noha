import { readFile } from "node:fs/promises";
import { expect, type Locator, test } from "@playwright/test";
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
  const shell = page.locator(".noha");
  const button = (name: string) =>
    shell.getByRole("button", { name, exact: true }).filter({ visible: true });
  const visit = async (name: string) => {
    await shell
      .getByRole("navigation", { name: "Account" })
      .getByRole("button", { name, exact: true })
      .click();
    // The screen before this one stays on the page until it is swept away.
    await expect(shell).not.toHaveClass(/moving/);
  };
  const alert = shell.getByRole("alert");
  const address = page.getByTestId("wallet-address");
  const balance = page.getByTestId("balance");
  const row = (hash: string) => page.locator(`tr[data-hash="${hash}"]`);
  const explorer = (hash: string) => `https://stellar.expert/explorer/testnet/tx/${hash}`;
  const grouped = (text: string) => text.replace(/(.{4})(?=.)/g, "$1 ");
  /** Wait for a step to end. A failure shows its reason here, not a timeout. */
  async function finish(done: Locator, timeout = 180_000) {
    await expect(done.or(alert).first()).toBeVisible({ timeout });
    await expect(alert, (await alert.allTextContents()).join()).toHaveCount(0);
  }
  /** The newest receipt of this kind and amount in History. */
  async function receipt(kind: string, amount = "") {
    await visit("History");
    const name = page.getByRole("rowheader", { name: kind, exact: true });
    const newest = page.locator("tr[data-hash]").filter({ has: name, hasText: amount }).first();
    const hash = String(await newest.getAttribute("data-hash"));
    expect(hash).toMatch(/^[0-9a-f]{64}$/);
    await expect(newest.getByRole("link")).toHaveAttribute("href", explorer(hash));
    console.log(kind, hash);
    return hash;
  }
  async function unlock(visit: string) {
    await button(`Visit ${visit}`).click();
    await button("Unlock").click();
  }
  const response = await page.goto("/?view=onboarding");
  expect(response?.headers()["content-security-policy"]).toContain("script-src 'self';");
  await button("Participant 5").click();
  await expect(button("Visit 2")).toBeDisabled();
  await button("Enroll").click();
  await unlock("4");
  await button("Create and fund").click();
  await finish(button("Send"));
  await expect(balance).toHaveText("10.00");
  const wallet = String(await address.getAttribute("title"));
  expect(wallet).toMatch(/^C[A-Z2-7]{55}$/);
  console.log(baseURL, "wallet", wallet);
  await verifyTx(await receipt("Received", "+10.00"), "SUCCESS", wallet);
  await verifyTx(await receipt("Account created"), "SUCCESS", wallet);
  await checkBalance(wallet, 100_000_000n);
  await visit("Receive");
  await expect(address).toHaveText(grouped(wallet));
  await expect(page.getByRole("img", { name: "QR code for this address" })).toBeVisible();
  await expect(button("Copy address")).toBeEnabled();
  await expect(button("Fund with Friendbot")).toBeEnabled();
  const incoming = await externalDeposit(wallet);
  console.log("Independent deposit", incoming.hash);
  await visit("Wallet");
  await expect(balance).toHaveText("11.25", { timeout: 90000 });
  await expect(row(incoming.hash)).toContainText("+1.25");
  await checkBalance(wallet, 112_500_000n);
  await visit("Send");
  await page.getByLabel("Recipient address").fill(incoming.address);
  await page.getByLabel("Amount in XLM").fill("0.25");
  await button("Review payment").click();
  await expect(shell.getByRole("definition").first()).toHaveText(grouped(incoming.address));
  await button("Approve with EEG").click();
  await finish(button("Done"));
  const payment = String(await page.locator("p[data-hash]").getAttribute("data-hash"));
  await verifyTx(payment, "SUCCESS", wallet, {
    from: wallet,
    to: incoming.address,
    stroops: 2_500_000n,
  });
  await button("Done").click();
  await expect(balance).toHaveText("11.00");
  await checkBalance(wallet, 110_000_000n);
  await verifyTx(await receipt("Heartbeat"), "SUCCESS", wallet);
  await expect(row(payment)).toContainText("−0.25");
  await expect(row(incoming.hash).getByRole("link")).toHaveAttribute(
    "href",
    explorer(incoming.hash),
  );
  await button("Sign out").click();
  await expect(button("Unlock")).toBeVisible();
  await page.goto("/?view=wallet");
  await unlock("5");
  await expect(address).toHaveAttribute("title", wallet);
  await expect(balance).toHaveText("11.00");
  await visit("History");
  await expect(row(payment)).toContainText("−0.25");
  await visit("Attack Lab");
  await expect(page.locator("tr[data-scenario]")).toHaveCount(scenarios.length);
  const hashes = new Set<string>();
  for (const scenario of scenarios) {
    await test.step(scenario, async () => {
      await page.locator(`tr[data-scenario="${scenario}"]`).getByRole("button").click();
      const record = page.getByTestId(`receipt-${scenario}`);
      await finish(record, 300_000);
      await expect(record).toHaveText("Refused");
      const tx = String((await record.getAttribute("href"))?.split("/").at(-1));
      await expect(record).toHaveAttribute("href", explorer(tx));
      console.log(scenario, tx);
      await verifyTx(tx, "FAILED", wallet);
      hashes.add(tx);
    });
  }
  expect(hashes.size).toBe(10);
  await checkBalance(wallet, 110_000_000n);
  await visit("Agent guardrails");
  await button("Pay as agent").click();
  await finish(page.getByText("0.10 of 2.00 XLM spent."));
  await verifyTx(await receipt("Sent", "−0.10"), "SUCCESS", wallet);
  await visit("Agent guardrails");
  await button("Revoke agent").click();
  await button("Revoke permanently").click();
  await finish(page.getByText("Agent revoked"));
  await expect(button("Pay as agent")).toHaveCount(0);
  await verifyTx(await receipt("Revoke agent"), "SUCCESS", wallet);
  await checkBalance(wallet, 109_000_000n);
  await visit("Transparency");
  await expect(page.getByText("Participant 5, Visit 5, 8 days after enrollment")).toBeVisible();
  await visit("Security");
  await expect(page.getByText(wallet, { exact: true })).toBeVisible();
  // Keep the recovery code in this process. Never attach it to the test report.
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    button("Export backup").click(),
  ]);
  const code = (await page.getByTestId("recovery-code").innerText()).replace(/\s/g, "");
  const bytes = await readFile(await download.path());
  expect(bytes.includes(wallet) || bytes.includes(code)).toBe(false);
  await button("I’ve written it down").click();
  await button("Reset demo data").click();
  await button("Erase local data").click();
  await button("Restore backup").click();
  await page
    .getByLabel("Backup file")
    .setInputFiles({ name: "wallet.json", mimeType: "application/json", buffer: bytes });
  await page.getByRole("textbox", { name: "Recovery code" }).fill(code);
  await button("Restore wallet").click();
  await unlock("4");
  await expect(address).toHaveAttribute("title", wallet);
  await expect(balance).toHaveText("10.90");
  await visit("History");
  for (const id of hashes) await expect(row(id)).toContainText("Refused");
  await button("Judge Mode").click();
  const guide = page.getByRole("dialog", { name: "Judge Mode" });
  while (await guide.getByRole("button", { name: "Back" }).isVisible())
    await guide.getByRole("button", { name: "Back" }).click();
  for (let i = 1; i <= 11; i++) {
    await expect(guide).toContainText(`Step ${i} of 11`);
    await guide.getByRole("button", { name: i === 11 ? "Finish tour" : "Next" }).click();
  }
  await button("Sign out").click();
  await page.goto("/?network=mainnet");
  await expect(page.getByText(/Only Stellar testnet is supported/)).toBeVisible();
  await expect(button("Unlock")).toHaveCount(0);
  expect(ws).toEqual([]);
  expect(errors).toEqual([]);
});

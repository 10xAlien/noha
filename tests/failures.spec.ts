/** Break Stellar under the built wallet. Every failure must explain itself and leave a way on. */
import { expect, test } from "@playwright/test";
import { Keypair, xdr } from "@stellar/stellar-sdk";
import { hurry, origin, serveWallet } from "./built-wallet";
import { FakeTestnet } from "./fake-testnet";

test("the wallet survives archived code, outages, refusals and a testnet reset", async ({
  page,
}) => {
  const chain = new FakeTestnet({ archived: true });
  const problems = await serveWallet(page, chain);
  await hurry(page);

  const shell = page.locator(".noha");
  const button = (name: string) =>
    shell.getByRole("button", { name, exact: true }).filter({ visible: true });
  const visit = (name: string) =>
    shell
      .getByRole("navigation", { name: "Account" })
      .getByRole("button", { name, exact: true })
      .click();
  const alert = shell.getByRole("alert");
  const balance = page.getByTestId("balance");
  const address = page.getByTestId("wallet-address");
  const busy = () => xdr.TransactionResultResult.txInsufficientFee();
  async function fails(sentence: string | RegExp, code: string) {
    await expect(alert).toContainText(sentence, { timeout: 60_000 });
    await expect(page.getByTestId("error-code")).toHaveText(code);
    if (!process.env.NOHA_SCREENSHOTS) return;
    for (const [name, width] of Object.entries({ desktop: 1360, phone: 390 })) {
      await page.setViewportSize({ width, height: 844 });
      await page.waitForTimeout(1000);
      await page.screenshot({ path: `.cache/ui/${name} ${code.replace(/\W+/g, "-")}.png` });
    }
    await page.setViewportSize({ width: 1360, height: 900 });
  }

  await test.step("the recording does not load", async () => {
    await page.route("**/evidence/**", (route) => route.abort());
    await page.goto(`${origin}/?view=onboarding`);
    await button("Enroll").click();
    await expect(alert).toContainText("Replay unavailable. Check your connection and try again.");
    await page.unroute("**/evidence/**");
    await button("Enroll").click();
    await button("Unlock").click();
  });

  await test.step("Friendbot is down, and testnet archived the contract code", async () => {
    chain.friendbot = false;
    await button("Create and fund").click();
    await fails("Your account plan is saved.", "Friendbot · HTTP 503");
    chain.friendbot = true;
    await button("Try again").click();
    await expect(balance).toHaveText("10.00", { timeout: 60_000 });
    await expect(alert).toHaveCount(0);
  });
  const wallet = String(await address.getAttribute("title"));
  await visit("Receive");

  await test.step("the RPC is down", async () => {
    chain.intercept = (method) =>
      method.startsWith("/") ? undefined : new Response("upstream", { status: 503 });
    await button("Fund with Friendbot").click();
    await fails("Stellar testnet is not answering.", "Stellar RPC · HTTP 503");
    chain.intercept = undefined;
    await button("Try again").click();
    await expect.poll(() => chain.balances.get(wallet), { timeout: 60_000 }).toBe(200_000_000n);
    await expect(alert).toHaveCount(0);
  });

  await test.step("Stellar refuses the fee twice", async () => {
    chain.refuse = busy;
    await button("Fund with Friendbot").click();
    await fails("Testnet is busy", "Friendbot deposit · txINSUFFICIENT_FEE");
    chain.refuse = undefined;
    await button("Try again").click();
    await expect.poll(() => chain.balances.get(wallet), { timeout: 60_000 }).toBe(300_000_000n);
    await visit("Wallet");
    await expect(balance).toHaveText("30.00", { timeout: 60_000 });
  });

  await test.step("a payment that fails moves nothing and still shows who it pays", async () => {
    const shop = Keypair.random().publicKey();
    await visit("Send");
    await page.getByLabel("Amount in XLM").fill("0.25");
    await page.getByLabel("Recipient address").fill(shop);
    await button("Review payment").click();
    await button("Approve with EEG").click();
    await expect(alert).toContainText("Activate that G address", { timeout: 60_000 });
    chain.accounts.set(shop, 0n);
    chain.refuse = busy;
    await button("Approve with EEG").click();
    await fails("Testnet is busy", "Heartbeat · txINSUFFICIENT_FEE");
    await expect(shell.getByRole("definition")).toHaveAttribute("title", shop);
    expect(chain.balances.get(wallet)).toBe(300_000_000n);
    chain.refuse = undefined;
    await button("Try again").click();
    await expect(button("Done")).toBeVisible({ timeout: 60_000 });
    expect(chain.balances.get(wallet)).toBe(297_500_000n);
    await button("Done").click();
    await expect(balance).toHaveText("29.75");
  });

  await test.step("testnet is reset", async () => {
    chain.reset();
    await expect(shell).toContainText("Stellar reset its testnet", { timeout: 60_000 });
    await button("Resume setup").click();
    await expect(balance).toHaveText("10.00", { timeout: 60_000 });
    await expect(address).toHaveAttribute("title", wallet);
  });
  expect(problems).toEqual([]);
});

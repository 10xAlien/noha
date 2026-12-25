/** Break Stellar under the built wallet. Every failure must explain itself and leave a way on. */
import { readFile } from "node:fs/promises";
import { extname, join } from "node:path";
import { expect, test } from "@playwright/test";
import { xdr } from "@stellar/stellar-sdk";
import { FakeTestnet } from "./fake-testnet";

const origin = "https://wallet.test";
const types: Record<string, string> = {
  ".css": "text/css",
  ".html": "text/html",
  ".js": "text/javascript",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".wasm": "application/wasm",
  ".woff2": "font/woff2",
};

test("the wallet survives archived code, outages, refusals and a testnet reset", async ({
  page,
}) => {
  const chain = new FakeTestnet({ archived: true });
  const problems: string[] = [];
  page.on("pageerror", (error) => problems.push(error.message));
  page.on("console", (message) => {
    if (message.text().includes("Content Security Policy")) problems.push(message.text());
  });
  // Shorten every pause in the page, so retries keep their order without the real waiting.
  await page.addInitScript(() => {
    const wait = window.setTimeout.bind(window);
    window.setTimeout = ((done: () => void, ms = 0) => wait(done, ms / 20)) as typeof setTimeout;
  });
  const { headers } = JSON.parse(await readFile("vercel.json", "utf8"));
  const policy = Object.fromEntries(
    headers[0].headers.map(({ key, value }: { key: string; value: string }) => [key, value]),
  );
  await page.route(`${origin}/**`, async (route) => {
    const { pathname } = new URL(route.request().url());
    const path = join("dist/wallet", pathname, extname(pathname) ? "" : "index.html");
    const body = await readFile(path).catch(() => undefined);
    await route.fulfill({
      status: body ? 200 : 404,
      body: body ?? "",
      headers: { ...policy, "Content-Type": types[extname(path)] ?? "application/octet-stream" },
    });
  });
  await page.route(/^https:\/\/[a-z-]+\.stellar\.org\//, async (route) => {
    const request = route.request();
    const body = request.postData() ?? undefined;
    const response = await chain
      .fetch(request.url(), { method: request.method(), body })
      .catch(() => undefined);
    if (!response) return route.abort();
    await route.fulfill({
      status: response.status,
      body: await response.text(),
      headers: { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json" },
    });
  });

  const button = (name: string) => page.getByRole("button", { name, exact: true });
  const alert = page.locator(".notices [role=alert]");
  const receipt = page.getByTestId("last-receipt");
  const address = page.getByTestId("wallet-address");
  async function fails(sentence: string | RegExp, code: string) {
    await expect(alert).toContainText(sentence, { timeout: 60_000 });
    await expect(page.getByTestId("error-code")).toHaveText(code);
    if (!process.env.NOHA_SCREENSHOTS) return;
    for (const [name, width] of Object.entries({ desktop: 1360, phone: 390 })) {
      await page.setViewportSize({ width, height: 844 });
      await page.screenshot({ path: `.cache/ui/${name} ${code.replace(/\W+/g, "-")}.png` });
    }
    await page.setViewportSize({ width: 1360, height: 900 });
  }
  async function recovers(name = "Try again") {
    await button(name).click();
    await expect(receipt).toContainText("Friendbot deposit · SUCCESS", { timeout: 60_000 });
  }

  await page.goto(`${origin}/?view=onboarding`);
  await page.getByRole("combobox", { name: "Participant", exact: true }).selectOption("5");
  await button("Enroll").click();
  await page.getByLabel("Return visit").selectOption("4");
  await button("Unlock").click();

  await test.step("Friendbot is down, and testnet archived the contract code", async () => {
    chain.friendbot = false;
    await button("Create and fund").click();
    await fails("Your account plan is saved.", "Friendbot · HTTP 503");
    chain.friendbot = true;
    await recovers();
  });
  const wallet = await address.innerText();
  await page
    .getByRole("navigation", { name: "Account" })
    .getByRole("button", { name: "Receive", exact: true })
    .click();

  await test.step("the RPC is down", async () => {
    chain.intercept = (method) =>
      method.startsWith("/") ? undefined : new Response("upstream", { status: 503 });
    await button("Fund with Friendbot").click();
    await fails("Stellar testnet is not answering.", "Stellar RPC · HTTP 503");
    chain.intercept = undefined;
    await recovers();
  });

  await test.step("Stellar refuses the fee twice", async () => {
    chain.refuse = () => xdr.TransactionResultResult.txInsufficientFee();
    await button("Fund with Friendbot").click();
    await fails("Testnet is busy", "Friendbot deposit · txINSUFFICIENT_FEE");
    chain.refuse = undefined;
    await recovers();
  });

  await test.step("testnet is reset", async () => {
    chain.reset();
    await expect(page.getByText("Stellar reset its testnet")).toBeVisible({ timeout: 60_000 });
    await recovers("Resume setup");
    await expect(address).toHaveText(wallet);
  });
  expect(problems).toEqual([]);
});

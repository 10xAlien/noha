import { expect, type Page } from "@playwright/test";
import { engineUrl as server, webUrl } from "./loopback";
import { test } from "./mock-session";

const web = `${webUrl}/`;

const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });
test.beforeEach(async ({ request }) => {
  expect((await request.post(`${server}/mock/reset`)).ok()).toBe(true);
});
test("awareness and contact changes demand a fresh challenge", async ({ page }) => {
  await page.goto(web);
  await expect(page.getByText("MOCK", { exact: true })).toBeVisible();
  await expect(page.locator(".trace")).toHaveCount(4);
  await button(page, "Unlock").click();
  const panel = page.getByRole("dialog", { name: "Presence" });
  await panel.getByRole("button", { name: "drowsy" }).click();
  await expect(panel.getByRole("button", { name: "Unlock" })).toBeDisabled();
  await expect(page.locator(".pill")).toContainText("drowsy");
  await panel.getByRole("button", { name: "asleep" }).click();
  await expect(page.locator(".pill")).toContainText("Locked");
  await panel.getByRole("button", { name: "awake" }).click();
  await expect(page.locator(".pill")).toContainText("Acquiring");
  await panel.getByRole("button", { name: "Unlock" }).click();
  await expect(panel.getByText("Present", { exact: true })).toBeVisible();
  await page.keyboard.press("Escape");
  await button(page, "Remove headset").click();
  await expect(page.locator(".pill")).toContainText("headset off");
  await expect(page.getByText("No contact")).toHaveCount(4);
});
test("mock approval records one payment and refuses a mid-flow lock", async ({ page, request }) => {
  await request.post(`${server}/liveness/challenge`);
  await page.goto(`${web}?view=send`);
  const before = await (await request.get(`${server}/account`)).json();
  await button(page, "Review").click();
  await button(page, "Approve with your mind").click();
  await page.getByText("Blink on cue", { exact: true }).waitFor();
  await request.post(`${server}/mock/alertness`, { data: { state: "asleep" } });
  await expect(page.getByRole("heading", { name: "Not sent" })).toBeVisible();
  await button(page, "Close").click();
  expect((await (await request.get(`${server}/account`)).json()).history).toEqual(before.history);
  await request.post(`${server}/mock/alertness`, { data: { state: "awake" } });
  await request.post(`${server}/liveness/challenge`);
  await button(page, "Review").click();
  await button(page, "Approve with your mind").click();
  await expect(page.getByRole("heading", { name: "Signing with your mind key" })).toBeVisible();
  await expect(page.locator(".step-Sign .mindprint polygon")).toHaveCount(4);
  await expect(page.locator(".step-Sign .sign-figure")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("heading", { name: "Sent to Ada" })).toBeVisible();
  await button(page, "Done").click();
  const after = await (await request.get(`${server}/account`)).json();
  expect(after.history.length).toBe(before.history.length + 1);
  expect(after.balances.XLM).toBe("1215.00");
  expect(after.spentToday).toBe("71.00");
});
test("all ten local controls return their own result, transport failure stays distinct", async ({
  page,
}) => {
  await page.goto(`${web}?view=attacks`);
  const checks = page.locator(".case-list button");
  await expect(checks).toHaveCount(10);
  for (const check of await checks.all()) {
    await check.click();
    await button(page, "Run attack").click();
    await expect(check).toContainText("Blocked");
    await expect(page.locator(".outcome")).toContainText("Blocked by the local check");
  }
  await expect(page.getByText("Simulated fee-payer compromise")).toBeVisible();
  await page.route("**/attacks/*/run", (route) => route.abort());
  await button(page, "Run again").click();
  await expect(page.getByText("Check unavailable")).toBeVisible();
  await expect(page.locator(".outcome")).toHaveCount(0);
});
for (const width of [1440, 390]) {
  test(`Judge mode is keyboard navigable and preserves the wallet at ${width}`, async ({
    page,
    request,
  }) => {
    await page.setViewportSize({ width, height: 844 });
    const before = await (await request.get(`${server}/account`)).json();
    await page.goto(web);
    await expect(page.getByText("MOCK", { exact: true })).toBeVisible();
    await expect(page.locator(".mode")).toContainText("Local");
    if (width === 390) await button(page, "More").click();
    await button(page, "Judge mode").click();
    const guide = page.getByRole("dialog", { name: "Judge mode" });
    await page.keyboard.press("ArrowRight");
    await expect(guide).toContainText("Choose a source");
    await page.keyboard.press("r");
    for (let step = 1; step <= 11; step++) {
      await expect(guide).toContainText(`Step ${step} of 11`);
      await expect(guide.getByRole("progressbar")).toHaveAttribute("value", String(step));
      if (step === 6) await expect(guide).toContainText("simulates a blink response");
      if (step === 9) await expect(guide).toContainText("mock credential");
      await page.keyboard.press("ArrowRight");
    }
    await expect(guide).toHaveCount(0);
    expect((await (await request.get(`${server}/account`)).json()).history).toEqual(before.history);
  });
}

test("tour resumes after opening setup and the source stays visible inside dialogs", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(web);
  await button(page, "More").click();
  await expect(page.locator("dialog .dialog-mode")).toBeInViewport();
  await button(page, "Judge mode").click();
  const tour = page.getByRole("dialog", { name: "Judge mode" });
  await tour.getByRole("button", { name: "Next" }).click();
  await tour.getByRole("button", { name: "Open setup" }).click();
  await page.evaluate(() => scrollTo(0, document.documentElement.scrollHeight));
  await expect(page.locator(".id-header .mode")).toBeInViewport();
  await button(page, "Resume tour · 3/11").click();
  await expect(tour).toContainText("Step 3 of 11");
  await page.keyboard.press("Escape");
  await page.locator(".pill").click();
  await expect(page.locator("dialog .dialog-mode")).toBeInViewport();
});

test("testnet lab shows even a failed receipt, preserves an unconfirmed hash and rejects malformed hashes", async ({
  page,
}) => {
  await page.routeWebSocket("**/ws?history=1", (socket) => {
    socket.send(
      JSON.stringify({
        type: "system.mode",
        mode: "replay",
        ts: Date.now(),
        data: { mode: "replay", labels: ["REPLAYED"] },
      }),
    );
  });
  await page.route(`${server}/vault`, (route) =>
    route.fulfill({ json: { mode: "replay", testnet: true, revision: "public-test" } }),
  );
  let calls = 0;
  await page.route(`${server}/vault/attacks/*`, (route) => {
    const scenario = route.request().url().split("/").at(-1);
    calls++;
    return route.fulfill({
      json: {
        scenario,
        step: "finish",
        status: calls === 2 ? "error" : "blocked",
        detail: calls === 2 ? "Submission unconfirmed." : "Stellar recorded FAILED.",
        runId: `test-${calls}`,
        hash: calls > 2 ? "invalid" : String(calls).repeat(64),
      },
    });
  });
  await page.goto(`${web}?view=attacks`);
  await expect(page.getByText("10 testnet checks")).toBeVisible();
  await page.locator('[data-scenario="fee_payer"]').click();
  await expect(page.getByText("Simulated fee-payer compromise")).toBeVisible();
  await button(page, "Run attack").click();
  const outcome = page.locator(".outcome");
  await expect(outcome).toContainText("Blocked on chain");
  await expect(outcome.locator("a")).toHaveAttribute(
    "href",
    `https://stellar.expert/explorer/testnet/tx/${"1".repeat(64)}`,
  );
  await button(page, "Run again").click();
  await expect(outcome).toContainText("Submission unconfirmed.");
  await expect(outcome.locator("a code")).toHaveText("2".repeat(64));
  await page.getByText("Earlier attempts").click();
  await expect(page.locator("details code")).toHaveText("1".repeat(64));
  await button(page, "Try again").click();
  await expect(outcome).toContainText("Lost the engine response");
  await expect(outcome.locator("a")).toHaveCount(0);
  expect(calls).toBe(3);
});

import { expect, test } from "@playwright/test";
import { engineUrl, webUrl } from "./loopback";

test("live UI waits for consent and stops on signal loss", async ({ page }) => {
  const actions: string[] = [];
  let phase = "scanning";
  let alertness = "drowsy";
  await page.route(`${engineUrl}/live`, async (route) => {
    const { action } = route.request().postDataJSON();
    actions.push(action);
    if (action === "enroll") phase = "enrolled";
    if (action === "approve") phase = "blink";
    await route.fulfill({
      json: {
        phase,
        alertness,
        contact: { AF7: true, AF8: true, TP9: true, TP10: true },
        progress: 0.5,
        cue: 2,
        slot: 1,
        pending: phase === "blink",
      },
    });
  });
  await page.goto(`${webUrl}/live`);
  const connect = page.getByRole("button", { name: "Connect headset" });
  await page.getByLabel("Local stream name").fill("synthetic");
  await expect(connect).toBeDisabled();
  expect(actions).toHaveLength(0);
  if (process.env.NOHA_SCREENSHOTS) await page.screenshot({ path: ".cache/ui/live.png" });
  await page.getByRole("checkbox").check();
  await connect.click();
  const enroll = page.getByRole("button", { name: /Enroll for/ });
  await expect(enroll).toBeDisabled();
  alertness = "awake";
  await enroll.click();
  const approve = page.getByRole("button", { name: "Approve with your mind" });
  await expect(approve).toBeEnabled();
  alertness = "asleep";
  await expect(approve).toBeDisabled();
  alertness = "awake";
  await approve.click();
  await expect(page.getByText("Blink twice")).toBeVisible();
  phase = "locked";
  await expect(page.getByText("Session locked")).toBeVisible();
  await expect(approve).toBeDisabled();
  await page.getByRole("button", { name: "Stop and clear" }).click();
  await expect.poll(() => actions.includes("stop")).toBeTruthy();
  await expect(connect).toBeDisabled();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  if (process.env.NOHA_SCREENSHOTS)
    await page.screenshot({ path: ".cache/ui/live-mobile.png", fullPage: true });
});

test("live review confirms once and leaving the next review cancels it", async ({ page }) => {
  const actions: string[] = [];
  const digest = "a7".repeat(32);
  let phase = "off";
  let receipt: string | null = null;
  await page.route(`${engineUrl}/live`, async (route) => {
    const body = route.request().postDataJSON();
    const { action } = body;
    if (action !== "status") actions.push(action);
    if (action === "connect") {
      expect(body).toEqual({ action, consent: true, name: "synthetic" });
      phase = "scanning";
    } else if (action === "enroll") {
      phase = "enrolled";
    } else if (action === "approve") {
      expect(body).toEqual({ action });
      receipt = null;
      phase = "checking";
    } else if (action === "confirm") {
      expect(body).toEqual({ action });
      expect(phase).toBe("verified");
      receipt = digest;
      phase = "enrolled";
    } else if (action === "stop") {
      phase = "off";
    }
    await route.fulfill({
      json: {
        phase,
        alertness: "awake",
        contact: { AF7: true, AF8: true, TP9: true, TP10: true },
        progress: 1,
        pending: ["checking", "blink", "verified"].includes(phase),
        cue: phase === "blink" ? 1 : null,
        slot: phase === "blink" ? 3 : null,
        expiresIn: phase === "verified" ? 60 : 0,
        retryAfter: 0,
        receipt,
      },
    });
  });
  await page.goto(`${webUrl}/live`);
  await page.getByLabel("Local stream name").fill("synthetic");
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Connect headset" }).click();
  await page.getByRole("button", { name: /Enroll for/ }).click();
  const approve = page.getByRole("button", { name: "Approve with your mind" });
  const confirm = page.getByRole("button", { name: "Sign 1.00 local XLM" });
  const review = async () => {
    await approve.click();
    await expect(page.getByText("Hold still with your eyes open")).toBeVisible();
    await expect(confirm).toHaveCount(0);
    phase = "blink";
    await expect(page.getByText("Blink once")).toBeVisible();
    phase = "verified";
    await expect(confirm).toBeEnabled();
    await expect(page.getByText(digest)).toHaveCount(0);
  };

  await review();
  expect(actions).toEqual(["connect", "enroll", "approve"]);
  await confirm.click();
  await expect(page.getByText(digest)).toBeVisible();
  await expect(confirm).toHaveCount(0);
  await review();
  // Dispatch pagehide while the request interceptor is still attached, then close the tab.
  await page.evaluate(() => window.dispatchEvent(new PageTransitionEvent("pagehide")));
  await expect.poll(() => actions.at(-1)).toBe("stop");
  await expect(confirm).toHaveCount(0);
  await page.close();
  expect(actions).toEqual(["connect", "enroll", "approve", "confirm", "approve", "stop"]);
});

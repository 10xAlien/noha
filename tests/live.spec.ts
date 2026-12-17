import { expect, test } from "@playwright/test";
import { engineUrl, webUrl } from "./loopback";

const adaOrder = {
  scope: "offline-headset-v2",
  commitment: "4b".repeat(32),
  party: "Ada",
  recipient: "GBP7H5KFQCF7ID6NCYR7UIO42X7B5C6QR56Q6YMV6ZBXO3LSAOCQFKB3",
  asset: "XLM",
  stroops: 10_000_000,
};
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
        payment: adaOrder,
        commitment: adaOrder.commitment,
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
  const current = page
    .getByRole("list", { name: "Headset session progress" })
    .locator("[aria-current=step]");
  await expect(current).toContainText("Connect");
  await expect(page.locator("header .tag")).toHaveText("OFFLINE");
  await expect(
    page.getByRole("list", { name: "Electrode positions" }).getByRole("listitem"),
  ).toHaveCount(4);
  await expect(page.getByRole("figure", { name: "Recent electrode contact" })).toHaveCount(0);
  await page.getByLabel("Local stream name").fill("synthetic");
  await expect(connect).toBeDisabled();
  expect(actions).toHaveLength(0);
  if (process.env.NOHA_SCREENSHOTS) await page.screenshot({ path: ".cache/ui/live.png" });
  await page.getByRole("checkbox").check();
  await connect.click();
  const enroll = page.getByRole("button", { name: /Enroll for/ });
  await expect(page.getByRole("heading", { name: "Enrollment paused" })).toBeVisible();
  await expect(page.locator("header .tag")).toHaveText("LIVE · Local LSL");
  await expect(enroll).toBeDisabled();
  alertness = "awake";
  await expect(page.getByRole("heading", { name: "Ready to enroll" })).toBeVisible();
  await enroll.click();
  const approve = page.getByRole("button", { name: "Approve with your mind" });
  await expect(approve).toBeEnabled();
  alertness = "asleep";
  await expect(approve).toBeDisabled();
  alertness = "awake";
  await approve.click();
  await expect(page.getByText("Blink twice")).toBeVisible();
  await expect(current).toContainText("Review");
  phase = "locked";
  await expect(page.getByText("Session locked")).toBeVisible();
  await expect(page.locator("header .tag")).toHaveText("OFFLINE");
  await expect(page.getByRole("figure", { name: "Recent electrode contact" })).toHaveCount(0);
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
  let proofId = "";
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
      expect(body).toEqual({ action, payment: { recipient: "Ada", amount: "1.00" } });
      proofId = actions.length === 3 ? digest : "c2".repeat(32);
      receipt = null;
      phase = "checking";
    } else if (action === "confirm") {
      expect(body).toEqual({ action, proofId });
      expect(phase).toBe("verified");
      receipt = digest;
      phase = "enrolled";
    } else if (action === "stop") {
      phase = "off";
    }
    await route.fulfill({
      json: {
        phase,
        payment: adaOrder,
        commitment: adaOrder.commitment,
        alertness: "awake",
        contact: { AF7: true, AF8: true, TP9: true, TP10: true },
        progress: 1,
        pending: ["checking", "blink", "verified"].includes(phase),
        cue: phase === "blink" ? 1 : null,
        slot: phase === "blink" ? 3 : null,
        expiresIn: phase === "verified" ? 60 : 0,
        proofId: phase === "verified" ? proofId : null,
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

test("live contact and wake guidance follows the affected sensors and blocks stale reviews", async ({
  page,
}) => {
  const requests: string[] = [];
  const state = {
    phase: "scanning",
    payment: adaOrder,
    commitment: adaOrder.commitment,
    contact: { AF7: true, AF8: true, TP9: false, TP10: true },
    alertness: "unknown",
    retryAfter: 0,
    progress: 0,
    pending: false,
    expiresIn: 0,
    proofId: "",
  };
  await page.route(`${engineUrl}/live`, async (route) => {
    const body = route.request().postDataJSON();
    if (body.action !== "status") requests.push(body.action);
    if (body.action === "enroll") {
      expect(body).toEqual({ action: "enroll" });
      state.phase = "enrolled";
    }
    if (body.action === "approve") {
      state.phase = "verified";
      state.pending = true;
      state.expiresIn = 10;
    }
    if (body.action === "confirm") {
      await route.fulfill({ json: { ...state, receipt: "00".repeat(32) } });
      return;
    }
    await route.fulfill({ json: state });
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${webUrl}/live`);
  await page.getByLabel("Local stream name").fill("local");
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Connect headset" }).click();
  const enroll = page.getByRole("button", { name: /Enroll for/ });
  await expect(page.getByText("3 of 4 ready")).toBeVisible();
  const contacts = page.getByRole("list", { name: "Electrode positions" });
  await expect(contacts.getByRole("listitem").filter({ hasText: "TP9" })).toHaveAttribute(
    "data-ok",
    "false",
  );
  const history = page.getByRole("figure", { name: "Recent electrode contact" });
  await expect(history).toBeVisible();
  await expect(history.locator('i[data-ok="false"]').first()).toBeAttached();
  await expect(history.locator('i[data-ok="true"]').first()).toBeAttached();
  if (process.env.NOHA_SCREENSHOTS === "1")
    await page.screenshot({ path: ".cache/ui/live-fit-mobile.png", fullPage: true });
  await expect(page.getByText("Check TP9")).toBeVisible();
  await expect(page.getByText(/Move hair away from the ear sensors/)).toBeVisible();
  await expect(enroll).toBeDisabled();
  state.contact.TP9 = true;
  state.contact.AF8 = false;
  await expect(page.getByText("Check AF8")).toBeVisible();
  await expect(contacts.getByRole("listitem").filter({ hasText: "TP9" })).toHaveAttribute(
    "data-ok",
    "true",
  );
  await expect(page.getByText(/Move hair away from the forehead sensors/)).toBeVisible();
  state.contact.AF8 = true;
  await enroll.click();
  const approve = page.getByRole("button", { name: "Approve with your mind" });
  await expect(approve).toBeDisabled();
  state.alertness = "drowsy";
  await expect(page.getByText(/Approval paused/)).toBeVisible();
  await expect(approve).toBeDisabled();
  state.alertness = "asleep";
  await expect(page.getByText(/Signing blocked/)).toBeVisible();
  await expect(approve).toBeDisabled();
  state.alertness = "awake";
  state.retryAfter = 8;
  await expect(page.getByText("Try again in 8s.")).toBeVisible();
  await expect(approve).toBeDisabled();
  state.retryAfter = 0;
  await approve.click();
  const confirm = page.getByRole("button", { name: "Sign 1.00 local XLM" });
  await expect(confirm).toBeDisabled();
  state.proofId = "a1".repeat(32);
  await expect(confirm).toBeEnabled();
  state.expiresIn = 0;
  await expect(confirm).toBeDisabled();
  expect(requests).toEqual(["connect", "enroll", "approve"]);
  state.proofId = "3c".repeat(32);
  state.expiresIn = 30;
  await confirm.click();
  await expect(page.getByRole("alert").filter({ hasText: /\S/ })).toContainText(
    "receipt did not match",
  );
  await expect(page.getByText(/Signature verified/)).toHaveCount(0);
  await expect.poll(() => requests.at(-1)).toBe("stop");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

test("persistent enrollment needs consent and a saved vault needs a new unlock", async ({
  page,
}) => {
  const calls: string[] = [];
  const state = {
    phase: "scanning",
    persistent: true,
    enrolled: false,
    unlocked: false,
    unlockExpiresIn: 60,
    commitment: "a1".repeat(32),
    pending: false,
    alertness: "awake",
    progress: 0.5,
    contact: { AF7: true, AF8: true, TP9: true, TP10: true },
  };
  await page.route(`${engineUrl}/live`, async (route) => {
    const body = route.request().postDataJSON();
    const { action } = body;
    if (action !== "status") calls.push(action);
    if (action === "enroll") {
      expect(body).toEqual({ action, save: true });
      state.phase = "enrolled";
      state.enrolled = true;
      state.unlocked = true;
    } else if (action === "stop") {
      state.phase = "scanning";
      state.unlocked = false;
    } else if (action === "unlock") {
      expect(body).toEqual({ action });
      state.phase = "checking";
    }
    await route.fulfill({ json: state });
  });
  await page.goto(`${webUrl}/live`);
  const connect = async () => {
    await page.getByLabel("Local stream name").fill("saved");
    await page.getByRole("checkbox", { name: /I consent/ }).check();
    await page.getByRole("button", { name: "Connect headset" }).click();
  };
  await connect();
  const enroll = page.getByRole("button", { name: /Enroll for/ });
  const approve = page.getByRole("button", { name: "Approve with your mind" });
  await expect(enroll).toBeDisabled();
  await page.getByRole("checkbox", { name: /Save an encrypted enrollment/ }).check();
  await enroll.click();
  await expect(approve).toBeEnabled();
  await page.getByText("Saved signer commitment").click();
  await expect(page.getByText(state.commitment)).toBeVisible();
  await expect(page.getByText("Start one approval within 60s.")).toBeVisible();
  await page.getByRole("button", { name: "Stop and clear" }).click();
  await expect.poll(() => calls.at(-1)).toBe("stop");
  await connect();
  await expect(page.getByRole("progressbar", { name: "Fresh signal check" })).toHaveAttribute(
    "value",
    "0.5",
  );
  await expect(page.getByText("30s left", { exact: true })).toBeVisible();
  await expect(enroll).toHaveCount(0);
  state.progress = 1;
  state.alertness = "drowsy";
  await expect(page.getByText("Checking wakefulness", { exact: true })).toBeVisible();
  await expect(approve).toBeDisabled();
  state.progress = 0.5;
  state.alertness = "awake";
  state.phase = "enrolled";
  await expect(approve).toBeDisabled();
  await page.getByRole("button", { name: "Unlock with EEG" }).click();
  await expect(page.getByText("Hold still with your eyes open")).toBeVisible();
  await expect(page.getByText("Unlock reading")).toBeVisible();
  await expect(page.getByText("10s left", { exact: true })).toBeVisible();
  await expect(approve).toBeDisabled();
  state.unlocked = true;
  state.phase = "enrolled";
  await expect(approve).toBeEnabled();
  state.unlocked = false;
  state.alertness = "drowsy";
  await expect(page.getByRole("button", { name: "Unlock with EEG" })).toBeDisabled();
  await expect(approve).toBeDisabled();
  expect(calls).toEqual(["connect", "enroll", "stop", "connect", "unlock"]);
});

test("mobile headset guidance shows real capture progress and a recovery action", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  const state = {
    phase: "scanning",
    alertness: "unknown",
    contact: { AF7: true, AF8: true, TP9: true, TP10: true },
    progress: 0,
    slot: 0,
    cue: 0,
    pending: false,
    reason: "",
  };
  await page.route(`${engineUrl}/live`, async (route) => {
    const { action } = route.request().postDataJSON();
    if (action === "enroll") Object.assign(state, { phase: "enrolling", progress: 0.25 });
    if (action === "approve")
      Object.assign(state, { phase: "checking", pending: true, progress: 0.75 });
    await route.fulfill({ json: state });
  });
  await page.goto(`${webUrl}/live`);
  await page.getByLabel("Local stream name").fill("synthetic");
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Connect headset" }).click();
  await page.getByRole("button", { name: /Enroll for/ }).click();
  await expect(page.getByText("45s left")).toBeInViewport();
  await expect(page.getByRole("progressbar", { name: "Capture progress" })).toHaveAttribute(
    "value",
    "0.25",
  );
  Object.assign(state, { phase: "enrolled", alertness: "awake", progress: 1 });
  await page.getByRole("button", { name: "Approve with your mind" }).click();
  await expect(page.getByText("Approval reading")).toBeVisible();
  await expect(page.getByText("5s left", { exact: true })).toBeInViewport();
  Object.assign(state, { phase: "blink", slot: 2, cue: 1, progress: 0.5 });
  await expect(page.getByText("Cue 2 / 3")).toBeInViewport();
  await expect(page.getByText("Blink once")).toBeInViewport();
  if (process.env.NOHA_SCREENSHOTS === "1")
    await page.screenshot({ path: ".cache/ui/live-blink-mobile.png", fullPage: true });
  Object.assign(state, {
    phase: "locked",
    pending: false,
    reason: "EEG stopped. Reconnect the headset.",
  });
  await expect(page.getByRole("alert").filter({ hasText: "EEG stopped" })).toContainText(
    "Restart the local EEG publisher",
  );
  await expect(page.getByRole("figure", { name: "Recent electrode contact" })).toHaveCount(0);
  await page.getByRole("button", { name: "Clear and reconnect" }).click();
  await expect(page.getByRole("checkbox")).not.toBeChecked();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

test("headset checks a chosen transfer, locks its fields and refuses a changed review", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  let phase = "scanning";
  let mismatch = true;
  let receipt: string | null = null;
  const digest = "3d".repeat(32);
  const payment = {
    ...adaOrder,
    party: "Leo",
    recipient: "GA2OEIQ4MZJWE5JZW2NPOOIKCHJY3ZXBNPNZ5D5MEROPQ4HDHIW2GOFV",
    stroops: 252500000,
  };
  await page.route(`${engineUrl}/live`, async (route) => {
    const body = route.request().postDataJSON();
    if (body.action === "enroll") phase = "enrolled";
    if (body.action === "approve") {
      expect(body.payment).toEqual({ recipient: "Leo", amount: "25.25" });
      phase = "verified";
    }
    if (body.action === "confirm") {
      expect(body).toEqual({ action: "confirm", proofId: digest });
      receipt = digest;
      phase = "enrolled";
    }
    await route.fulfill({
      json: {
        phase,
        contact: { AF7: true, AF8: true, TP9: true, TP10: true },
        alertness: "awake",
        commitment: payment.commitment,
        availableStroops: receipt ? 747500000 : 1000000000,
        payment: mismatch ? { ...payment, recipient: adaOrder.recipient } : payment,
        pending: phase === "verified",
        proofId: digest,
        expiresIn: 20,
        receipt,
        signedReceipt: receipt ? { digest, instruction: payment } : null,
      },
    });
  });
  await page.goto(`${webUrl}/live`);
  await page.getByLabel("Local stream name").fill("synthetic");
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Connect headset" }).click();
  await page.getByRole("button", { name: /Enroll for/ }).click();
  const approve = page.getByRole("button", { name: "Approve with your mind" });
  await page.getByLabel("Recipient").fill("Leo");
  await page.getByLabel("Amount (XLM)").fill("100.01");
  await expect(approve).toBeDisabled();
  await page.getByLabel("Amount (XLM)").fill("25.25");
  await approve.click();
  await expect(page.getByLabel("Amount (XLM)")).toHaveCount(0);
  const sign = page.getByRole("button", { name: "Sign 25.25 local XLM" });
  await expect(sign).toBeDisabled();
  await expect(page.getByText(/details changed/)).toBeVisible();
  mismatch = false;
  await expect(sign).toBeEnabled();
  await expect(page.getByText(payment.recipient)).toBeVisible();
  if (process.env.NOHA_SCREENSHOTS)
    await page.screenshot({ path: ".cache/ui/headset-confirm.png", fullPage: true });
  await sign.click();
  await expect(page.getByText(/74.75 XLM left/)).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download receipt" }).click();
  expect((await download).suggestedFilename()).toBe("noha-3d3d3d3d3d3d.json");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

import { expect, test } from "@playwright/test";
import { engineUrl, localUrl, webUrl } from "./loopback";

for (const width of [1440, 390]) {
  test(`replay summaries stay distinct from the mock at ${width}px`, async ({ page }) => {
    test.setTimeout(180_000);
    await page.setViewportSize({ width, height: 890 });
    await page.goto(webUrl);
    await expect(page.getByText("REPLAYED", { exact: true })).toBeVisible({ timeout: 30000 });
    await expect(page.getByText(/T9\/T10 proxies/)).toBeVisible();
    await expect(page.locator(".bars .bar")).toHaveCount(5);
    const trial = page.locator(".trial");
    await expect(trial).toContainText("verified", { timeout: 130_000 });
    await expect(trial).toContainText("Simulated blink response · local only");
    await expect(trial).toContainText("Finished");
    await expect(page.locator(".pill")).toBeEnabled();
    await expect(page.getByRole("button", { name: "Enroll with EEG", exact: true })).toBeEnabled();
    await expect(page.locator(".spectrum polyline")).toHaveCount(4);
    await expect(page.locator(".trace").first()).toHaveAttribute(
      "aria-label",
      /raw signal unavailable/,
    );
    await expect(page.locator(".smart button")).toBeDisabled();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
      width,
    );
    if (process.env.NOHA_SCREENSHOTS === "1")
      await page.screenshot({ path: `test-results/replay-${width}.png`, fullPage: true });
  });
}
test("the replay tour distinguishes the vault from optional network signing", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(webUrl);
  await expect(page.locator(".vault-progress")).toBeVisible();
  await expect(page.locator(".smart")).toContainText("Simulated balance");
  await expect(page.locator(".beat-card")).toContainText("90 s · local unlock");
  const testnet = await page
    .getByRole("button", { name: "Stellar testnet", exact: true })
    .isVisible();
  await page.getByRole("button", { name: "Judge mode" }).click();
  const tour = page.getByRole("dialog", { name: "Judge mode" });
  for (let step = 1; step <= 9; step++) {
    await expect(tour).toContainText(`Step ${step} of 11`);
    if (step === 5) await expect(tour).toContainText(testnet ? "Create and fund" : "local wallet");
    if (step === 6)
      await expect(tour).toContainText(testnet ? "Approve with your mind" : "transfer stays local");
    if (step === 8)
      await expect(tour).toContainText(
        testnet ? "Two 90-second windows" : "The local signing window",
      );
    if (step === 9) await expect(tour).toContainText("encrypted local backup");
    await page.keyboard.press("ArrowRight");
  }
  await page.keyboard.press("Escape");
  await expect(tour).toHaveCount(0);
});

test("replay serves historical controls and keeps both visit studies separate", async ({
  page,
}) => {
  await page.goto(webUrl);
  const { steps, data } = await page.evaluate(async (base) => {
    const metrics = await fetch(`${base}/metrics`);
    if (!metrics.ok) throw new Error("Missing replay metrics");
    const data = await metrics.json();
    const steps = await new Promise<string[]>((resolve, reject) => {
      const ws = new WebSocket(`${base.replace("http:", "ws:")}/ws?evidence=1`);
      const rows: string[] = [];
      let labeled = false;
      ws.onmessage = ({ data }) => {
        const event = JSON.parse(data);
        if (event.mode !== "replay") return reject(new Error("Unexpected stream mode"));
        if (event.type === "system.mode") {
          labeled = event.data.labels.some((label: string) =>
            label.startsWith("Archived controls"),
          );
        } else if (event.type === "attack.step" && labeled) {
          rows.push(event.data.status);
        } else if (event.type === "eeg.quality") {
          resolve(rows);
          ws.close();
        } else reject(new Error("Unexpected evidence sequence"));
      };
      ws.onclose = () => reject(new Error("Archive stream ended early"));
    });
    return { steps, data };
  }, engineUrl);
  expect(steps).toHaveLength(10);
  expect(steps.filter((step) => step === "accepted")).toHaveLength(3);
  expect(steps.filter((step) => step === "blocked")).toHaveLength(7);
  expect(data.mode).toBe("replay");
  expect(data.measurements).toMatchObject({
    crossday_sealed_four_weighted_same_verified_min: 65,
    crossday_sealed_four_weighted_same_verified_max: 67,
    crossday_sealed_four_weighted_other_verified: 0,
    crossday_sealed_four_weighted_owners_all: 10,
    crossday_sealed_four_weighted_owners_both_final_min: 13,
    crossday_sealed_four_weighted_owners_both_final_max: 14,
    crossday_sealed_four_weighted_same_unusable: 1,
    crossday_sealed_four_weighted_other_unusable: 14,
    crossday_sealed_four_extended_same_verified_min: 62,
    crossday_sealed_four_extended_same_verified_max: 63,
    crossday_sealed_four_extended_other_verified: 0,
    crossday_sealed_four_extended_owners_both_final_min: 11,
    crossday_sealed_four_extended_owners_both_final_max: 12,
    crossday_sealed_four_extended_same_unusable: 1,
    crossday_sealed_four_extended_other_unusable: 14,
    crossday_sealed_four_margin_same_verified_min: 57,
    crossday_sealed_four_margin_same_verified_max: 58,
  });
  expect(data.measurements.crossday_sealed_four_mixed_same_verified_min).toBe(51);
  expect(data.measurements.crossday_sealed_four_mixed_other_verified).toBe(0);
  expect(data.measurements.external_longterm_four_joint_other_attempts).toBe(480);
  expect(data.measurements.external_holdout_four_joint_other_attempts).toBe(312);
  expect(data.measurements.external_holdout_four_joint_owners_all).toBe(6);
});

test("the console separates the historical control, lab cap and external site cohorts", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  async function capture(frame: string) {
    if (process.env.NOHA_SCREENSHOTS === "1")
      await page.screenshot({ path: `.cache/ui/built/${frame}-1440.png` });
  }
  await page.route("**/vault/attacks/*", (route) => route.abort());
  await page.goto(`${webUrl}/?view=attacks`);
  const online = (
    await (
      await page.request.get(`${engineUrl}/vault`, {
        headers: { origin: webUrl, "X-Noha-Vault": "1" },
      })
    ).json()
  ).testnet;
  if (online) await page.getByRole("button", { name: "View archive" }).click();
  await page.getByRole("button", { name: /Forged signature/ }).click();
  await page.getByRole("button", { name: "Read evidence" }).click();
  await expect(page.getByText("Blocked on chain · archived")).toBeVisible();
  await capture("attack-lab-4-blocked-on-chain");
  await page.getByRole("button", { name: /Impostor/ }).click();
  await page.getByRole("button", { name: "Read evidence" }).click();
  await expect(page.getByText(/1\/675 passed with the 61-channel lab cap/)).toContainText("0/675");
  await capture("attack-lab-5-got-through-capped");
  if (online) {
    await page.getByRole("button", { name: "Run on testnet" }).click();
    await expect(page.getByText("10 testnet checks")).toBeVisible();
    await page.getByRole("button", { name: "View archive" }).click();
  } else {
    await page.getByRole("button", { name: "Run fresh checks" }).click();
    await page.getByRole("button", { name: /Forged signature/ }).click();
    await page.getByRole("button", { name: "Run attack" }).click();
    await expect(page.getByText("Blocked by the local check")).toBeVisible();
    await expect(
      page.getByText("ML-DSA-44 verification rejected the altered test signature."),
    ).toBeVisible();
    await page.getByRole("button", { name: "View archive" }).click();
  }
  await expect(page.getByText("4 archived controls")).toBeVisible();
  await page.getByRole("button", { name: "Transparency" }).click();
  await expect(page.getByRole("table")).toContainText("31/45");
  const trial = (name: string) => page.getByRole("row").filter({ hasText: name });
  await expect(trial("Current public replay").getByRole("cell")).toHaveText([
    "65–67/75",
    "0/1,125",
    "10/15",
  ]);
  await expect(trial("Extended model")).toContainText("62–63/75");
  await expect(trial("Margin model")).toContainText("57–58/75");
  await expect(trial("Prior replay")).toContainText("51–52/75");
  await expect(page.getByText(/13–14\/15 passed both final readings/)).toContainText(
    "1 by owners, 14 by others",
  );
  await capture("transparency-1-overview");
  await page.getByRole("button", { name: "Other site" }).click();
  const rows = page.getByRole("row");
  await expect(rows.filter({ hasText: "Initial site transfer" })).toContainText("64–65/480");
  await expect(rows.filter({ hasText: "Reserved cohort" })).toContainText("0/312");
  const chart = page.getByRole("region", { name: "PhysioNet score comparison" });
  await expect(chart.getByRole("img", { name: /20-second receiver operating/ })).toBeVisible();
  await expect(chart).toContainText("14/48 · 29.17%");
  await expect(chart).toContainText("47/176 · 26.70%");
  await chart.getByRole("button", { name: "DET" }).click();
  await expect(chart.getByRole("button", { name: "DET" })).toHaveAttribute("aria-pressed", "true");
  await chart.getByRole("button", { name: "12 s" }).click();
  await expect(chart.getByRole("img", { name: /12-second detection error/ })).toBeVisible();
  await expect(chart).toContainText("22/80 · 27.50%");
  await expect(chart).toContainText("59/208 · 28.37%");
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await expect.poll(() => chart.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true);
    if (process.env.NOHA_SCREENSHOTS === "1") {
      // Keep the entire figure above the fixed tab bar for the isolated panel capture.
      const height = await chart.evaluate(
        (el) => Math.ceil(el.getBoundingClientRect().height) + 240,
      );
      await page.setViewportSize({ width, height });
      await chart.evaluate((el) => el.scrollIntoView({ behavior: "instant", block: "center" }));
      await chart.screenshot({ path: `.cache/ui/built/score-curves-${width}.png` });
    }
  }
  await chart.getByRole("button", { name: "60 s" }).click();
  await expect(chart).toContainText("One full minute gives one check per person.");
});

test("recovery checks file and code locally, and enrollment needs clean intervals across all channels", async ({
  page,
}) => {
  const attempts: string[] = [];
  const button = (name: string) => page.getByRole("button", { name, exact: true });
  await page.route(`${engineUrl}/vault/**`, async (route) => {
    const path = new URL(route.request().url()).pathname;
    attempts.push(path);
    if (path !== "/vault/preview") return route.abort();
    await route.fulfill({
      json: {
        mode: "replay",
        first: 18,
        second: 22,
        perChannel: { AF7: 23, AF8: 23, TP9: 22, TP10: 25 },
        required: 20,
        total: 30,
      },
    });
  });
  await page.goto(`${localUrl}/?view=authentication`);
  await button("Restore account").click();
  const code = page.getByLabel("Recovery code");
  const file = page.getByLabel("Backup file");
  const restore = button("Restore from file");
  const upload = (text: string) =>
    file.setInputFiles({
      name: "test.noha",
      mimeType: "application/octet-stream",
      buffer: Buffer.from(text),
    });
  await upload("");
  await code.fill("b".repeat(64));
  await expect(page.getByText(/This file is empty/)).toBeVisible();
  await expect(restore).toBeDisabled();
  await code.fill("b".repeat(65));
  await upload("example");
  await expect(page.getByText(/code is too long/)).toBeVisible();
  await expect(restore).toBeDisabled();
  await code.fill("g".repeat(64));
  await expect(page.getByText(/digits and the letters/)).toBeVisible();
  await expect(restore).toBeDisabled();
  await code.fill("b".repeat(64));
  await expect(restore).toBeEnabled();
  await button("Cancel").click();
  await button("Restore account").click();
  await expect(code).toHaveValue("");
  await expect(restore).toBeDisabled();
  await button("Cancel").click();
  await button("Get started").click();
  await button("Check signal").click();
  await expect(page.getByText("2 short")).toBeVisible();
  await expect(page.getByRole("alert").filter({ hasText: /\S/ })).toContainText(
    "clean on all four at once",
  );
  await expect(button("Continue")).toHaveCount(0);
  await button("Review source").click();
  await expect(button("Check signal")).toBeVisible();
  expect(attempts).toEqual(["/vault/preview"]);
});

test("enroll, reject another participant, restore, sign and verify both factors", async ({
  page,
  request,
}) => {
  test.setTimeout(420_000);
  const engine = `${engineUrl}/vault`;
  const web = localUrl;
  const headers = { origin: web, "X-Noha-Vault": "1" };
  const state = async () => (await request.get(engine, { headers })).json();
  const btn = (name: string) => page.getByRole("button", { name, exact: true });
  const dialog = page.getByRole("dialog");
  const click = (name: string) => dialog.getByRole("button", { name, exact: true }).click();
  const shot = async (name: string) => {
    if (process.env.NOHA_SCREENSHOTS === "1") {
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({ path: `.cache/crossday/${name}.png`, animations: "disabled" });
    }
  };
  const failure: string[] = [];
  page.on("pageerror", (error) => failure.push(error.message));
  page.on("request", (req) => {
    if (req.method() === "POST" && !req.url().startsWith(engine) && !req.url().startsWith(web))
      failure.push(req.url());
  });
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("WebAuthn.enable");
  await cdp.send("WebAuthn.addVirtualAuthenticator", {
    options: {
      protocol: "ctap2",
      transport: "internal",
      hasResidentKey: true,
      hasUserVerification: true,
      isUserVerified: true,
      automaticPresenceSimulation: true,
    },
  });
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(web);
  await expect(btn("Enroll with EEG")).toBeEnabled({ timeout: 30000 });
  await expect(page.locator(".spectrum polyline")).toHaveCount(4);
  await shot("start");
  // The presence pill keeps the compact vault controls available alongside guided authentication.
  await page.getByRole("button", { name: /Set up vault/ }).click();
  await expect(page.getByLabel("Enrollment recording")).toHaveValue("46");
  await shot("day1");
  await click("Enroll vault");
  await expect(btn("Unlock vault")).toBeEnabled({ timeout: 180000 });
  const enrolled = await state();
  expect(enrolled.account.balances.XLM).toBe("500.00");
  expect(enrolled.unlockedUntil).toBeNull();
  const signer = enrolled.account.credentialId;
  const pair = dialog.getByRole("group", { name: "Suggested reading pair" });
  await expect(pair).toContainText("Unlock with");
  await expect(pair).toContainText("Minute 4");
  await expect(pair).toContainText("Save for signing");
  await expect(pair).toContainText("Minute 5");
  await page.getByLabel("Return recording", { exact: true }).selectOption("45");
  await expect(pair).toHaveCount(0);
  await click("Unlock vault");
  await expect(dialog.getByRole("alert")).toContainText("did not unlock", { timeout: 120000 });
  await shot("refused");
  expect((await state()).unlockedUntil).toBeNull();
  await click("Select Participant 46");
  await expect(pair).toBeVisible();
  await expect(page.getByLabel("Return recording", { exact: true })).toHaveValue("46");
  await expect(dialog.getByRole("alert")).toHaveCount(0);
  expect((await state()).unlockedUntil).toBeNull();
  await page.reload();
  await page.getByRole("button", { name: /Vault locked/ }).click();
  await expect(page.getByLabel("Reading", { exact: true })).toHaveValue("4");
  await click("Unlock vault");
  await expect(dialog.getByRole("heading", { name: "Vault unlocked" })).toBeVisible({
    timeout: 120000,
  });
  const unlocked = await state();
  expect(unlocked.lastProof.commitment).toBe(signer);
  await shot("later");
  await click("Send");
  await btn("Review").click();
  await expect(page.getByLabel("Reading", { exact: true })).toHaveValue("5");
  await expect(dialog.locator('option[value="4"]')).toHaveCount(0);
  await shot("intent");
  await click("Approve with your mind");
  await expect(dialog.getByRole("heading", { name: "Signature verified" })).toBeVisible({
    timeout: 120000,
  });
  const paid = await state();
  expect(paid.account.balances.XLM).toBe("475.00");
  expect(paid.account.history).toHaveLength(1);
  expect(paid.lastProof.commitment).toBe(signer);
  expect(paid.lastProof.id).not.toBe(unlocked.lastProof.id);
  await shot("receipt");
  const download = async (label: string) => {
    const [receipt] = await Promise.all([
      page.waitForEvent("download"),
      dialog.getByRole("link", { name: "Download receipt" }).click(),
    ]);
    const path = `.cache/crossday/${label}.json`;
    await receipt.saveAs(path);
    const { execFileSync } = await import("node:child_process");
    const output = execFileSync(
      ".venv/bin/python",
      ["-m", "noha.receipt", path, "--commitment", signer],
      { encoding: "utf8", env: { ...process.env, PYTHONPATH: "services/neuro:." } },
    );
    expect(output).toContain("Verified local ML-DSA-44 transfer");
    return output;
  };
  expect(await download("verified-payment")).toContain(unlocked.lastProof.id);
  await click("Done");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${web}/?view=security`);
  // Re-downloading the file must never request a second, incompatible recovery code.
  let exports = 0;
  await page.route(`${engine}/export`, async (route) => {
    exports++;
    await route.fulfill({ json: { archive: "encrypted-fixture", code: "ac".repeat(32) } });
  });
  await btn("Export encrypted backup").click();
  const backup = async (action: string) => {
    const [file] = await Promise.all([page.waitForEvent("download"), click(action)]);
    const { readFileSync } = await import("node:fs");
    return readFileSync(await file.path(), "utf8");
  };
  expect(await backup("Download backup")).toBe("encrypted-fixture");
  await expect(btn("Done")).toBeDisabled();
  expect(await backup("Download again")).toBe("encrypted-fixture");
  expect(exports).toBe(1);
  await dialog.getByRole("checkbox").check();
  await click("Done");
  await page.unroute(`${engine}/export`);
  await btn("Restore backup").click();
  await shot("mobile-restore");
  await click("Restore backup");
  await expect(btn("Unlock vault")).toBeEnabled();
  expect((await state()).account.credentialId).toBe(signer);
  await click("Unlock vault");
  await expect(dialog.getByRole("heading", { name: "Vault unlocked" })).toBeVisible({
    timeout: 30000,
  });
  await shot("mobile-unlock");
  await page.keyboard.press("Escape");
  await page.setViewportSize({ width: 1440, height: 900 });
  await btn("Add passkey").click();
  await shot("passkey");
  await click("Add passkey");
  await expect(dialog).toHaveCount(0, { timeout: 12000 });
  const guarded = await state();
  expect(guarded.passkey).toBe(true);
  const missing = await request.post(`${engine}/sign`, {
    headers,
    data: { revision: guarded.revision, amount: "120.00", recipient: "Ada", person: 46, minute: 5 },
  });
  expect(missing.status()).toBe(403);
  expect((await state()).account.history).toHaveLength(1);
  await page.goto(`${web}/?view=send`);
  await page.getByLabel("You send").fill("120");
  await shot("passkey-needed");
  await btn("Review").click();
  await shot("dual-review");
  await click("Approve with your mind and passkey");
  await expect(dialog.getByRole("heading", { name: "Signature verified" })).toBeVisible({
    timeout: 30000,
  });
  await shot("dual-signed");
  expect(await download("verified-dual")).toContain("Verified WebAuthn assertion");
  const dual = await state();
  expect(dual.lastProof.passkey).toBe(true);
  expect(dual.account.balances.XLM).toBe("355.00");
  expect(dual.account.history).toHaveLength(2);
  await click("Done");
  await page.goto(`${web}/?view=security`);
  await btn("Reissue credential").click();
  await click("Reissue credential");
  await expect(btn("Unlock vault")).toBeEnabled({ timeout: 30000 });
  const reissued = await state();
  expect(reissued.account.credentialId).toBe(signer);
  expect(reissued.lastProof.kind).toBe("reissue");
  expect(reissued.passkey).toBe(true);
  expect(reissued.unlockedUntil).toBeNull();
  // Use a new disposable account for the 86 XLM order. The previous one has 55 XLM left.
  await page.keyboard.press("Escape");
  await page.goto(web);
  await page.getByRole("button", { name: /Vault locked/ }).click();
  await dialog.getByText("Manage vault", { exact: true }).click();
  await expect(dialog.getByRole("button", { name: "Replace vault" })).toBeDisabled();
  await expect(dialog).toContainText("Unlock with EEG to replace this vault.");
  await click("Unlock vault");
  await expect(dialog.getByRole("heading", { name: "Vault unlocked" })).toBeVisible({
    timeout: 30000,
  });
  await dialog.getByText("Manage vault", { exact: true }).click();
  await click("Replace vault");
  await click("Replace vault");
  await expect(btn("Unlock vault")).toBeEnabled({ timeout: 30000 });
  const replaced = await state();
  expect(replaced.account.credentialId).not.toBe(signer);
  expect(replaced.unlockedUntil).toBeNull();
  await page.keyboard.press("Escape");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${web}/?view=agents`);
  await btn("Unlock to approve").click();
  await click("Unlock vault");
  await click("Return to request");
  await btn("Approve with your mind").click();
  await shot("mobile-agent");
  await click("Approve with your mind");
  await expect(dialog.getByRole("heading", { name: "Signature verified" })).toBeVisible({
    timeout: 30000,
  });
  await shot("mobile-agent-signed");
  const agent = await state();
  expect(agent.account.balances.XLM).toBe("414.00");
  expect(agent.account.history[0].kind).toBe("agent");
  expect(agent.request).toBeNull();
  await click("Done");
  await expect(page.getByText("Nothing waiting")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(web);
  await btn("Manage vault").click();
  await click("Lock vault");
  await expect(btn("Unlock vault")).toBeEnabled();
  await page.keyboard.press("Escape");
  await expect(page.locator(".vault-progress .dial")).toHaveText("Local3/3Signed");
  await shot("signed-locked");
  await btn("View activity").click();
  await page.getByRole("button", { name: /Agent approval for Northwind Air/ }).click();
  await expect(dialog).toContainText(agent.lastProof.digest);
  await expect(dialog.getByRole("link", { name: /receipt/i })).toBeVisible();
  expect(failure).toEqual([]);
});

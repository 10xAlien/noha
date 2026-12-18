import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import type { LocalProof, VaultSnapshot } from "../packages/protocol/index";
import { engineUrl, localUrl } from "./loopback";

test("Public Muse replay rejects another participant and signs locally with separate return EEG", async ({
  page,
  request,
}, info) => {
  test.setTimeout(420_000);
  const vault = `${engineUrl}/vault`;
  const headers: Record<string, string> = { origin: localUrl, "X-Noha-Vault": "1" };
  const paired = process.env.NOHA_E2E === "unified";
  if (paired) {
    const key = process.env.NOHA_TEST_PAIR;
    if (!key) throw Error("Run make test-wallet-local");
    expect((await request.get(vault, { headers })).status()).toBe(403);
    headers["X-Noha-Pairing"] = key;
    await page.goto(`${localUrl}/?view=authentication#pair=${key}`);
    await expect(page.getByRole("link", { name: "Use a live headset" })).toBeVisible();
    await expect(page).toHaveURL(`${localUrl}/?view=authentication`);
    await page.getByRole("link", { name: "Use a live headset" }).click();
    await expect(page.getByRole("heading", { name: "Headset console" })).toBeVisible();
    await page.getByRole("link", { name: "Back to replay" }).click();
  }
  const state = async (): Promise<VaultSnapshot> => {
    const res = await request.get(vault, { headers });
    expect(res.ok()).toBe(true);
    return res.json();
  };
  const button = (name: string) => page.getByRole("button", { name, exact: true });
  const field = (name: string) => page.getByRole("combobox", { name, exact: true });
  const screen = (name: string) =>
    expect(page.getByRole("heading", { name, exact: true })).toBeVisible({ timeout: 180_000 });
  const journal = ".cache/replay-transactions";
  const before = new Set(existsSync(journal) ? readdirSync(journal) : []);
  const errors: string[] = [];
  const writes: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (req) => {
    if (req.method() === "POST") writes.push(req.url());
  });

  // The web server can be ready while the engine is still verifying the public archive.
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
  const fresh = await state();
  if (paired) expect(fresh).toMatchObject({ guarded: true, headset: true });
  const v7 = process.env.NOHA_MUSE_V7 === "1";
  const fieldModel = v7 || process.env.NOHA_MUSE_V6 === "1";
  const v5 = process.env.NOHA_MUSE_V5 === "1";
  expect(fresh).toMatchObject({
    mode: "replay",
    muse: true,
    local: false,
    owner: null,
    persistent: false,
    museProfile: v7
      ? "v7"
      : fieldModel
        ? "v6"
        : v5
          ? "v5"
          : process.env.NOHA_MUSE_V4 === "1"
            ? "v4.2"
            : "v3.1",
    testnet: false,
    passkey: false,
  });
  expect((await request.get(`${vault}/testnet`, { headers })).status()).toBe(404);
  const owner = Number(process.env.NOHA_TEST_WEARER ?? fresh.defaultPerson);
  const other = fieldModel ? (owner === 101 ? 117 : 101) : (owner % 12) + 1;
  const label = fieldModel ? "UNIVERSE · Muse S" : "HEROIC · Muse 2";
  const oneReturn = process.env.NOHA_TEST_VISIT;
  if (oneReturn && !["4", "5"].includes(oneReturn)) throw Error("Select Visit 4 or Visit 5");
  const visit = fieldModel ? "4" : (oneReturn ?? "4");
  const returnLabel = fieldModel ? "Field" : `Visit ${visit}`;
  const unlockSlot = visit === "4" ? 1 : 3;
  const signSlot = unlockSlot + 1;
  await page.setViewportSize({ width: 1440, height: 900 });
  const capture = async (step: string) => {
    if (process.env.NOHA_SCREENSHOTS === "1")
      await page.screenshot({
        path: `.cache/ui/${fieldModel ? "field" : "muse"}-${step}.png`,
        fullPage: step !== "landing",
      });
  };
  await page.goto(`${localUrl}/?view=transparency`);
  const singleDay = fieldModel || v5 || fresh.museProfile === "v4.2";
  const results = page.locator(".measures");
  await expect(results).toContainText(`${label} · ${fresh.museProfile}`);
  await expect(results).toContainText(
    fieldModel ? "Lab 1" : singleDay ? "only Visit 2" : "visits 2 and 3",
  );
  const filename = v7
    ? "muse-v7.json"
    : fieldModel
      ? "muse-v6-guard.json"
      : `muse-${fresh.museProfile}.json`;
  const archived = JSON.parse(readFileSync(`ml/metrics/${filename}`, "utf8"));
  if (fieldModel) {
    expect(fresh.people).toHaveLength(22);
    expect(fresh.people).not.toContain(103);
    expect(fresh.people).not.toContain(120);
    expect(archived.field.verified_pairs_every_run).toContain(owner);
    await expect(results).toContainText(`${archived.field.verified_pairs_every_run.length} of 22`);
    for (const key of ["lab", "field"]) {
      const count = v7 ? archived[key].wrong_usable : key === "lab" ? 840 : 882;
      await expect(results).toContainText(`0 of ${count}`);
    }
  } else {
    const { people_at_least_once, both_on_return_days } = archived.same_returns_every_run;
    await expect(results).toContainText(`${people_at_least_once} of ${archived.enrolled} wearers`);
    await expect(results).toContainText(
      `both checks passed on ${both_on_return_days} of ${archived.return_days} visits`,
      { ignoreCase: true },
    );
    await expect(results).toContainText("0 of 440 other-person attempts verified");
    const clips = Object.values<Record<string, { other_attempts: number }>>(archived.controls)
      .flatMap((group) => Object.entries(group))
      .reduce((n, [width, row]) => n + (width === "full" ? 0 : row.other_attempts), 0);
    expect(clips).toBeGreaterThan(0);
    await expect(results).toContainText(
      `0 of ${clips.toLocaleString("en-US")} other-person attempts`,
    );
  }
  const evidence = `/evidence/${filename}`;
  await expect(results.getByRole("link", { name: /measurements/ })).toHaveAttribute(
    "href",
    evidence,
  );
  const report = await request.get(`${localUrl}${evidence}`);
  expect(report.ok()).toBe(true);
  expect(await report.json()).toEqual(archived);
  if (singleDay && !fieldModel) {
    const secondVisit = archived.runs[0].visits["5"].readings.A.owner_attempts;
    await expect(results).toContainText(
      `${archived.same_returns_every_run.people_both_days} of ${secondVisit} wearers`,
    );
  }
  if (v5) {
    await expect(results).not.toContainText("Other cohorts");
    await expect(results).not.toContainText("Independent Muse S");
    await expect(results.locator('a[href*="muse-v4"], a[href*="independent"]')).toHaveCount(0);
    const transfer = results.getByRole("region", { name: "Muse S transfer" });
    const path = "/evidence/muse-v5-transfer.json";
    await expect(transfer.getByRole("link")).toHaveAttribute("href", path);
    expect(await (await request.get(localUrl + path)).json()).toEqual(
      JSON.parse(readFileSync("ml/metrics/muse-v5-transfer.json", "utf8")),
    );
    for (const count of [2, 4])
      await expect(transfer).toContainText(`${count} of 22 visits passed both checks`);
    const study = results.getByRole("region", { name: "One-wearer research" });
    const portable = JSON.parse(readFileSync("ml/metrics/muse-portable.json", "utf8"));
    const url = "/evidence/muse-portable.json";
    await expect(study.getByRole("link")).toHaveAttribute("href", url);
    expect(await (await request.get(localUrl + url)).json()).toEqual(portable);
    for (const label of ["Wild", "Lab"]) {
      const trial = portable.sites[`universe_${label.toLowerCase()}`].held_out;
      const row = study.locator(".fact").filter({ hasText: `Held-out ${label}` });
      await expect(row).toContainText(
        `${trial.same_returns_every_run.both_on_return_days} of ${trial.return_days} visits`,
      );
      await expect(row).toContainText(`${trial.enrolled} of ${trial.people} enrolled`);
      await expect(row).toContainText(
        `matched ${trial.runs[0].other.raw_matches} of ${trial.runs[0].other.usable_comparisons} usable comparisons`,
      );
      await expect(row).toContainText(
        `Wrong-person signatures per run · ${trial.runs[0].other.verified}`,
      );
    }
    expect(archived.verified_pairs_every_run).toContainEqual([Number(visit), owner]);
    if (!oneReturn) expect(archived.verified_pairs_every_run).toContainEqual([5, owner]);
  } else if (singleDay && !fieldModel) {
    for (const suffix of ["universe", "universe-extended", "universe-interleaved"]) {
      const path = `muse-v4.2-${suffix}.json`;
      const url = `/evidence/${path}`;
      await expect(results.locator(`a[href="${url}"]`)).toHaveCount(1);
      expect(await (await request.get(localUrl + url)).json()).toEqual(
        JSON.parse(readFileSync(`ml/metrics/${path}`, "utf8")),
      );
    }
    const independent = "/evidence/muse-v4.2-independent.json";
    await expect(
      results.getByRole("link", { name: "Download independent results" }),
    ).toHaveAttribute("href", independent);
    expect(await (await request.get(localUrl + independent)).json()).toEqual(
      JSON.parse(readFileSync("ml/metrics/muse-v4.2-independent.json", "utf8")),
    );
  }
  await capture(`transparency-${fresh.museProfile}`);
  const auth = page.getByRole("main", { name: "Authentication" });
  await page.goto(`${localUrl}/site`);
  const menu = page.getByRole("navigation", { name: "Main" });
  await expect(
    page.getByRole("navigation", { name: "Footer" }).getByRole("link", { name: "Authentication" }),
  ).toBeVisible();
  await capture("landing");
  await menu.getByRole("link", { name: "Get started" }).click();
  await expect(auth).toBeVisible();
  await screen("Your mind is the key.");
  await button("Go to console").click();
  await expect(button("Open setup")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("REPLAYED", { exact: true })).toBeVisible();
  await expect(page.locator(".liveness")).toContainText(`${label} ${fresh.museProfile}`);
  await expect(page.locator(".topbar")).toContainText("Local signatures only");
  await expect(page.locator(".trial")).toHaveCount(0);
  await expect(page.locator(".signal polyline")).toHaveCount(4);
  await capture("console");
  await button("Enroll with EEG").click();
  await expect(page).toHaveURL(`${localUrl}/?view=authentication`);
  await expect(auth).toBeVisible();
  await capture("authentication");
  await screen("Your mind is the key.");
  await button("Get started").click();
  await screen("Choose a signal source");
  await expect(field("Enrollment recording")).toHaveValue(String(fresh.defaultPerson));
  if (singleDay)
    await expect(auth).toContainText(
      fieldModel ? `Muse S ${fresh.museProfile}` : `Muse 2 ${fresh.museProfile}`,
    );
  if (v5) await expect(auth).toContainText("both return dates");
  if (v7 && fresh.defaultPerson === 117)
    await expect(auth).toContainText("both return dates, 1 and 3 days after enrollment");
  if (fieldModel) {
    await expect(auth).toContainText("Unlocked and signed with field EEG");
    await expect(button(`Participant ${fresh.defaultPerson}`)).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  }
  if (owner !== fresh.defaultPerson)
    await field("Enrollment recording").selectOption(String(owner));
  await expect(field("Enrollment recording").locator("option")).toHaveCount(fieldModel ? 22 : 12);
  await expect(
    page.getByText(fieldModel ? "Lab 1 · Recordings A and B" : "Visit 2 · Recordings A and B", {
      exact: false,
    }),
  ).toBeVisible();
  if (fieldModel) {
    await capture("participants");
    await expect(auth.getByRole("button", { name: /^Participant [0-9]+$/ })).toHaveCount(
      archived.field.verified_pairs_every_run.length,
    );
  }
  await button("Check signal").click();
  await screen("Check the signal");
  await expect(page.getByRole("progressbar", { name: /usable intervals/ })).toHaveCount(4);
  await button("Continue").click();
  await screen("Enroll your vault");
  await button("Enroll vault").click();
  await screen("Your backup is ready");
  const signer = await page.locator(".day-address").innerText();
  expect(signer).toMatch(/^[a-f0-9]{64}$/);
  const enrolled = await state();
  expect(enrolled.owner).toBe(owner);
  expect(enrolled.account?.credentialId).toBe(signer);
  await button("Continue").click();
  await screen("Unlock with a later recording");
  if (v5) {
    await expect(auth).toContainText(`Participant ${owner} passed both checks`);
    await expect(auth).toContainText(`in all ${archived.protocol.runs} runs`);
  }
  await capture("authentication-unlock");
  const reading = field("Reading");
  await expect(reading.locator("option")).toHaveText(
    v7 && enrolled.minutes.includes(3)
      ? ["Field · A", "Lab 2 · A"]
      : fieldModel
        ? ["Field · A"]
        : ["Visit 4 · A", "Visit 4 · B", "Visit 5 · A", "Visit 5 · B"].slice(
            0,
            enrolled.minutes.length,
          ),
  );
  await expect(reading).toHaveValue("1");
  await expect(page.locator(".id-body")).not.toContainText(/eyes open|minute|month apart/i);

  // A refusal advances the vault revision. Wait for the UI to refresh before retrying.
  await field("Return recording").selectOption(String(other));
  const [refusal] = await Promise.all([
    page.waitForResponse((r) => r.url() === `${vault}/unlock` && r.request().method() === "POST", {
      timeout: 120_000,
    }),
    page.waitForResponse(
      async (r) =>
        r.url() === vault &&
        r.request().method() === "GET" &&
        (await r.json()).revision !== enrolled.revision,
      { timeout: 120_000 },
    ),
    button("Unlock vault").click(),
  ]);
  expect(refusal.status()).toBe(403);
  expect(refusal.request().postDataJSON()).toMatchObject({ person: other, minute: 1 });
  await expect(page.getByRole("alert").filter({ hasText: "did not unlock" })).toContainText(
    "did not unlock",
  );
  expect(await state()).toMatchObject({ owner, unlockedUntil: null, lastProof: null });
  await field("Return recording").selectOption(String(owner));
  await reading.selectOption(String(unlockSlot));
  await button("Unlock vault").click();
  await screen("Your vault is unlocked");
  await expect(button("Add passkey")).toHaveCount(0);
  const unlocked = await state();
  expect(unlocked.unlockMinute).toBe(unlockSlot);
  const unlock = unlocked.lastProof;
  if (!unlock) throw Error("Missing unlock signature");
  expect(unlock).toMatchObject({
    commitment: signer,
    kind: "unlock",
    minute: unlockSlot,
    passkey: false,
  });

  async function verify(label: RegExp, proof: LocalProof) {
    const [file] = await Promise.all([
      page.waitForEvent("download", { timeout: 20000 }),
      page.getByRole("link", { name: label }).click(),
    ]);
    const path = info.outputPath(`${proof.kind}-${proof.minute}.json`);
    await file.saveAs(path);
    const output = execFileSync(
      ".venv/bin/python",
      ["-m", "noha.receipt", path, "--commitment", signer],
      {
        encoding: "utf8",
        env: { ...process.env, PYTHONPATH: "services/neuro:." },
      },
    );
    expect(output).toContain(`Verified local ML-DSA-44 ${proof.kind} · digest ${proof.digest}`);
    return output;
  }
  await button("Continue").click();
  await screen("You’re in.");
  await capture("authenticated");
  await verify(/Download the unlock receipt/, unlock);
  await button("Open the console").click();
  await expect(button("Sign a payment")).toBeVisible();
  await expect(page.getByRole("button", { name: /Stellar testnet/i })).toHaveCount(0);
  await button("Authentication").click();
  await screen("You’re in.");
  await page.getByRole("button", { name: /Sign a local payment/ }).click();
  await page.getByLabel("You send").fill("25");
  await button("Review").click();
  const approval = page.getByRole("dialog", { name: "Approve with your mind" });
  await expect(approval).toContainText(`${returnLabel} · A used for unlock`);
  await expect(field("Signing recording")).toHaveValue(String(owner));
  await expect(reading).toHaveValue(String(signSlot));
  await expect(reading.locator(`option[value="${unlockSlot}"]`)).toHaveCount(0);
  const rings = approval.locator(".mindprint polygon");
  await expect(rings).toHaveCount(4);
  const positions = () =>
    rings.evaluateAll((lines) => lines.map((line) => line.getAttribute("points")));
  const beforeMotion = await positions();
  await expect
    .poll(async () => (await positions()).every((p, i) => p !== beforeMotion[i]))
    .toBe(true);
  await capture("approve");
  await button("Approve with your mind").click();
  await screen("Signature verified");
  await expect(approval).toContainText(`${returnLabel} · B`);
  await expect(approval).toContainText("No XLM moved on Stellar");
  await capture("receipt");
  const paid = await state();
  const transfer = paid.lastProof;
  if (!transfer) throw Error("Missing payment signature");
  expect(transfer).toMatchObject({
    commitment: signer,
    kind: "transfer",
    minute: signSlot,
    passkey: false,
  });
  expect(transfer.digest).not.toBe(unlock.digest);
  expect(paid.account?.history).toHaveLength(1);
  expect(paid.account?.history[0]).toMatchObject({
    id: transfer.id,
    amount: "25.00",
    asset: "XLM",
  });
  if (paired) {
    expect(paid.account?.history[0]?.detail).toContain("Guarded V2");
    const contract = JSON.parse(readFileSync(`.cache/guarded/${transfer.digest}.json`, "utf8"));
    expect(contract.payment.digest).toBe(transfer.digest);
    expect(contract.unlock.digest).toBe(unlock.digest);
  }
  expect(paid.account?.balances.XLM).toBe("475.00");
  expect(await verify(/^Download receipt$/, transfer)).toContain(unlock.id);

  const run = readdirSync(journal).find(
    (name) =>
      !before.has(name) &&
      name.endsWith(".md") &&
      readFileSync(`${journal}/${name}`, "utf8").includes(transfer.digest),
  );
  if (!run) throw Error("No new replay journal contains the payment digest");
  const markdown = readFileSync(`${journal}/${run}`, "utf8");
  expect(markdown).toContain("| unlock | — | Refused (403) |");
  expect(markdown).toContain(`| unlock | — | Verified | ${unlock.digest} |`);
  expect(markdown).toContain(`| sign | 25.00 | Verified | ${transfer.digest} |`);
  console.log(`Local authorization journal: ${journal}/${run}`);
  if (fieldModel) {
    expect(writes).toEqual(
      ["preview", "enroll", "unlock", "unlock", "sign"].map((op) => `${vault}/${op}`),
    );
    await button("Done").click();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(`${localUrl}/?view=security`);
    await expect(button("Restore backup")).toBeVisible();
    await capture("security-mobile");
    if (paired) {
      await button("Freeze spending").click();
      await expect(button("Unlock to resume")).toBeVisible();
      expect((await state()).request).toBeNull();
      await page.goto(`${localUrl}/?view=attacks`);
      await button("Run contract checks").click();
      await expect(page.getByText(/Original verified/)).toBeVisible({ timeout: 30000 });
      await expect(page.locator(".guarded-result").getByText("Blocked")).toHaveCount(4);
      expect((await state()).account?.balances.XLM).toBe("475.00");
      await expect(page.locator(".run-box")).not.toContainText("Check unavailable");
      await capture("guarded-checks");
      if (v7 && [101, 117, 123].includes(owner)) {
        await page.goto(`${localUrl}/?view=security`);
        await button("Restore backup").click();
        const manage = page.getByRole("dialog", { name: "Cross-day vault" });
        await manage.getByRole("button", { name: "Restore backup", exact: true }).click();
        await expect(manage.getByRole("button", { name: "Unlock vault" })).toBeEnabled();
        await manage.getByRole("combobox", { name: "Reading", exact: true }).selectOption("3");
        await capture("lab-return");
        await manage.getByRole("button", { name: "Unlock vault", exact: true }).click();
        await screen("Vault unlocked");
        await button("Close vault").click();
        await button("Resume spending").click();
        await expect(button("Freeze spending")).toBeVisible();
        const restored = await state();
        expect(restored.lastProof).toMatchObject({ commitment: signer, kind: "unlock", minute: 3 });
        await page.goto(`${localUrl}/?view=send`);
        await page.getByLabel("You send").fill("2");
        await button("Review").click();
        await expect(reading).toHaveValue("4");
        await expect(approval).toContainText("Lab 2 · A used for unlock");
        await button("Approve with your mind").click();
        await screen("Signature verified");
        await expect(approval).toContainText("Lab 2 · B");
        const second = await state();
        expect(second.lastProof).toMatchObject({ commitment: signer, kind: "transfer", minute: 4 });
        expect(second.account?.balances.XLM).toBe("473.00");
        if (!second.lastProof) throw Error("Missing second receipt");
        await verify(/^Download receipt$/, second.lastProof);
        await capture("lab-receipt");
      }
    }
    expect(errors).toEqual([]);
    return;
  }
  if (oneReturn) {
    await button("Done").click();
    expect(errors).toEqual([]);
    return;
  }
  await button("Done").click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${localUrl}/?view=security`);
  await button("Restore backup").click();
  const dialog = page.getByRole("dialog", { name: "Cross-day vault" });
  const action = (name: string) => dialog.getByRole("button", { name, exact: true });
  await action("Restore backup").click();
  await expect(action("Unlock vault")).toBeEnabled();
  expect((await state()).account?.credentialId).toBe(signer);
  await action("Close vault").click();
  await button("Authentication").click();
  await screen("Unlock with a later recording");
  await page.reload();
  await expect(auth).toBeVisible();
  await screen("Unlock with a later recording");
  await expect(field("Return recording")).toHaveValue(String(owner));
  await expect(button("Enroll vault")).toHaveCount(0);
  await reading.selectOption("3");
  await capture("mobile-authentication");
  await button("Unlock vault").click();
  await screen("You’re in.");
  await capture("mobile-restored");
  const later = await state();
  expect(later.lastProof).toMatchObject({ commitment: signer, kind: "unlock", minute: 3 });
  await page.getByRole("button", { name: /Sign a local payment/ }).click();
  await page.getByLabel("You send").fill("2");
  await button("Review").click();
  await expect(reading).toHaveValue("4");
  await expect(approval).toContainText("Visit 5 · A used for unlock");
  await button("Approve with your mind").click();
  await screen("Signature verified");
  await expect(approval).toContainText("Visit 5 · B");
  await capture("mobile-receipt");
  const second = await state();
  const receipt = second.lastProof;
  if (!receipt || !later.lastProof) throw Error("Missing later proof");
  expect(receipt).toMatchObject({ commitment: signer, kind: "transfer", minute: 4 });
  expect(second.account?.balances.XLM).toBe("473.00");
  expect(await verify(/^Download receipt$/, receipt)).toContain(later.lastProof.id);

  expect(readFileSync(`${journal}/${run}`, "utf8")).toContain(
    `| sign | 2.00 | Verified | ${receipt.digest} |`,
  );
  expect(writes).toEqual(
    ["preview", "enroll", "unlock", "unlock", "sign", "restore", "unlock", "sign"].map(
      (op) => `${vault}/${op}`,
    ),
  );
  await button("Done").click();
  await page.goto(`${localUrl}/?view=agents`);
  await button("Deny").click();
  await button("Simulate request").click();
  await button("Queue for review").click();
  await expect(page.getByRole("heading", { name: /asks for 72.50/ })).toBeVisible();
  await button("Revoke local agent").click();
  await button("Revoke access").click();
  await expect(page.getByText("Agent revoked", { exact: true })).toBeVisible();
  const revoked = await state();
  expect(revoked.request).toBeNull();
  expect(revoked.account?.rules).toContain("agent-revoked");
  await capture("agent-revoked");

  await page.goto(`${localUrl}/?view=security`);
  await button("Export encrypted backup").click();
  const [backup] = await Promise.all([
    page.waitForEvent("download", { timeout: 20000 }),
    button("Download backup").click(),
  ]);
  const code = await page.getByRole("dialog").locator("code").innerText();
  const file = await backup.path();
  if (!file) throw Error("Missing encrypted backup");
  const saved = readFileSync(file, "utf8");
  if (saved.includes(code) || saved.includes(signer)) throw Error("Recovery metadata exposed");
  await page.getByRole("checkbox").check();
  await button("Done").click();
  await button("Delete local vault").click();
  await expect(button("Delete vault")).toBeDisabled();
  await page.getByLabel("Confirmation").fill("DELETE");
  await button("Delete vault").click();
  await expect(button("Import encrypted backup")).toBeVisible();
  await page.goto(`${localUrl}/site`);
  await page
    .getByRole("navigation", { name: "Footer" })
    .getByRole("link", { name: "Authentication" })
    .click();
  await button("Restore account").click();
  expect((await state()).account).toBeNull();
  await page.getByLabel("Backup file").setInputFiles({
    name: "test.noha",
    mimeType: "application/octet-stream",
    buffer: Buffer.from(saved),
  });
  await page.getByLabel("Recovery code").fill(code);
  await button("Restore from file").click();
  await screen("Unlock with a later recording");
  const imported = await state();
  expect(imported.account?.credentialId).toBe(signer);
  expect(imported.unlockedUntil).toBeNull();
  expect(imported.account?.balances.XLM).toBe("473.00");
  expect(imported.account?.rules).toContain("agent-revoked");
  await button("Unlock vault").click();
  await screen("You’re in.");
  expect((await state()).lastProof?.commitment).toBe(signer);
  await button("Lock vault").click();
  await screen("Unlock with a later recording");
  expect((await state()).unlockedUntil).toBeNull();
  expect(errors).toEqual([]);
});

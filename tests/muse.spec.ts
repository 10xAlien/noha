import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import type { LocalProof, VaultSnapshot } from "../packages/protocol/index";
import { engineUrl, localUrl } from "./loopback";

test("HEROIC Muse 2 rejects another participant and signs locally with separate return EEG", async ({
  page,
  request,
}, info) => {
  test.setTimeout(420_000);
  const vault = `${engineUrl}/vault`;
  const headers = { origin: localUrl, "X-Noha-Vault": "1" };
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
  expect(fresh).toMatchObject({
    mode: "replay",
    muse: true,
    local: false,
    owner: null,
    persistent: false,
    testnet: false,
    passkey: false,
  });
  expect((await request.get(`${vault}/testnet`, { headers })).status()).toBe(404);
  const owner = fresh.defaultPerson;
  const other = (owner % 12) + 1;
  await page.setViewportSize({ width: 1440, height: 900 });
  const capture = async (step: string) => {
    if (process.env.NOHA_SCREENSHOTS === "1")
      await page.screenshot({ path: `.cache/ui/muse-${step}.png`, fullPage: true });
  };
  await page.goto(localUrl);
  await expect(button("Open setup")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("REPLAYED", { exact: true })).toBeVisible();
  await expect(page.locator(".liveness")).toContainText("HEROIC · Muse 2");
  await expect(page.locator(".trial")).toHaveCount(0);
  await expect(page.locator(".signal polyline")).toHaveCount(4);
  await capture("console");
  await button("Open setup").click();
  await screen("Your mind is the key.");
  await button("Get started").click();
  await screen("Choose a signal source");
  await expect(field("Enrollment recording")).toHaveValue(String(owner));
  await expect(field("Enrollment recording").locator("option")).toHaveCount(12);
  await expect(page.getByText("Visit 2 · Recordings A and B", { exact: false })).toBeVisible();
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
  const reading = field("Reading");
  await expect(reading.locator("option")).toHaveText(
    ["Visit 4 · A", "Visit 4 · B", "Visit 5 · A", "Visit 5 · B"].slice(0, enrolled.minutes.length),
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
  await button("Unlock vault").click();
  await screen("Your vault is unlocked");
  await expect(button("Add passkey")).toHaveCount(0);
  const unlocked = await state();
  expect(unlocked.unlockMinute).toBe(1);
  const unlock = unlocked.lastProof;
  if (!unlock) throw Error("Missing unlock signature");
  expect(unlock).toMatchObject({ commitment: signer, kind: "unlock", minute: 1, passkey: false });

  async function verify(label: RegExp, proof: LocalProof) {
    const [file] = await Promise.all([
      page.waitForEvent("download"),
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
  await verify(/Download the unlock receipt/, unlock);
  await button("Open the console").click();
  await expect(button("Sign a payment")).toBeVisible();
  await expect(page.getByRole("button", { name: /Stellar testnet/i })).toHaveCount(0);
  await button("Sign a payment").click();
  await page.getByLabel("You send").fill("25");
  await button("Review").click();
  const approval = page.getByRole("dialog", { name: "Approve with your mind" });
  await expect(approval).toContainText("Visit 4 · A used for unlock");
  await expect(field("Signing recording")).toHaveValue(String(owner));
  await expect(reading).toHaveValue("2");
  await expect(reading.locator('option[value="1"]')).toHaveCount(0);
  await capture("approve");
  await button("Approve with your mind").click();
  await screen("Signature verified");
  await expect(approval).toContainText("Visit 4 · B");
  await expect(approval).toContainText("No XLM moved on Stellar");
  await capture("receipt");
  const paid = await state();
  const transfer = paid.lastProof;
  if (!transfer) throw Error("Missing payment signature");
  expect(transfer).toMatchObject({
    commitment: signer,
    kind: "transfer",
    minute: 2,
    passkey: false,
  });
  expect(transfer.digest).not.toBe(unlock.digest);
  expect(paid.account?.history).toHaveLength(1);
  expect(paid.account?.history[0]).toMatchObject({
    id: transfer.id,
    amount: "25.00",
    asset: "XLM",
  });
  expect(paid.account?.balances.XLM).toBe("475.00");
  expect(await verify(/^Download receipt$/, transfer)).toContain(unlock.id);

  await button("Done").click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${localUrl}/?view=security`);
  await button("Restore backup").click();
  const dialog = page.getByRole("dialog", { name: "Cross-day vault" });
  const action = (name: string) => dialog.getByRole("button", { name, exact: true });
  await action("Restore backup").click();
  await expect(action("Unlock vault")).toBeEnabled();
  expect((await state()).account?.credentialId).toBe(signer);
  await reading.selectOption("3");
  await action("Unlock vault").click();
  await expect(dialog.getByRole("heading", { name: "Vault unlocked" })).toBeVisible({
    timeout: 30_000,
  });
  await capture("mobile-restored");
  const later = await state();
  expect(later.lastProof).toMatchObject({ commitment: signer, kind: "unlock", minute: 3 });
  await action("Send").click();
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
  expect(markdown).toContain(`| sign | 2.00 | Verified | ${receipt.digest} |`);
  console.log(`Local authorization journal: ${journal}/${run}`);
  expect(writes).toEqual(
    ["preview", "enroll", "unlock", "unlock", "sign", "restore", "unlock", "sign"].map(
      (op) => `${vault}/${op}`,
    ),
  );
  expect(errors).toEqual([]);
});

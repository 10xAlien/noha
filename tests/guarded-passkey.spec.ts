import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import type { VaultSnapshot } from "../packages/protocol/index";
import { engineUrl, localUrl } from "./loopback";

test("A virtual CTAP2 passkey and Field B jointly approve a Guarded payment", async ({
  page,
  request,
  context,
}, info) => {
  test.setTimeout(300_000);
  const pair = process.env.NOHA_TEST_PAIR;
  if (!pair || process.env.NOHA_E2E !== "passkey" || localUrl !== "http://localhost:3000")
    throw Error("Use the paired local passkey test at localhost:3000.");
  const isolated = info.config.metadata.isolatedPasskey === true;
  const vault = isolated ? "http://127.0.0.1:8844/vault" : `${engineUrl}/vault`;
  const headers = { origin: localUrl, "X-Noha-Vault": "1", "X-Noha-Pairing": pair };
  const state = async (): Promise<VaultSnapshot> => {
    const response = await request.get(vault, { headers });
    expect(response.ok()).toBe(true);
    return response.json();
  };
  const failures: string[] = [];
  const writes: string[] = [];
  page.on("pageerror", (error) => failures.push(error.message));
  await context.route("**/*", async (route) => {
    const req = route.request();
    const { origin, pathname } = new URL(req.url());
    if (![localUrl, engineUrl].includes(origin) || pathname.startsWith("/vault/testnet")) {
      failures.push("Unexpected request outside the offline wallet.");
      return route.abort();
    }
    if (req.method() === "POST") writes.push(pathname);
    return route.continue();
  });
  if (isolated) {
    // Check the real transport without a pairing or a write before enrolling.
    const health = page.waitForResponse((res) => res.url() === `${engineUrl}/health`);
    const web = await page.goto(`${localUrl}/?view=security`);
    expect((await web?.serverAddr())?.port).toBe(3057);
    await page.evaluate((url) => fetch(url).then((res) => res.ok), `${engineUrl}/health`);
    expect((await (await health).serverAddr())?.port).toBe(8844);
  }
  const initial = await state();
  expect(initial).toMatchObject({
    mode: "replay",
    museProfile: process.env.NOHA_MUSE_V7 === "1" ? "v7" : "v6",
    owner: null,
    guarded: true,
    headset: true,
    persistent: false,
    passkey: false,
    testnet: false,
  });
  const person = 117;
  const enroll = await request.post(`${vault}/enroll`, {
    headers,
    data: { revision: initial.revision, person },
    timeout: 180_000,
  });
  expect(enroll.ok()).toBe(true);
  const enrolled: VaultSnapshot = await enroll.json();
  const signer = enrolled.account?.credentialId;
  if (!signer) throw Error("Expected an enrolled signer");
  const unlock = await request.post(`${vault}/unlock`, {
    headers,
    data: { revision: enrolled.revision, person, minute: 1 },
    timeout: 60_000,
  });
  expect(unlock.ok()).toBe(true);
  const unlocked: VaultSnapshot = await unlock.json();
  expect(unlocked.lastProof).toMatchObject({ kind: "unlock", minute: 1, commitment: signer });
  const cdp = await context.newCDPSession(page);
  await cdp.send("WebAuthn.enable");
  const { authenticatorId } = await cdp.send("WebAuthn.addVirtualAuthenticator", {
    options: {
      protocol: "ctap2",
      transport: "internal",
      hasResidentKey: true,
      hasUserVerification: true,
      isUserVerified: true,
      automaticPresenceSimulation: true,
    },
  });
  let assertions = 0;
  cdp.on("WebAuthn.credentialAsserted", () => assertions++);
  const button = (name: string) => page.getByRole("button", { name, exact: true });
  const amount = "120.00";
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${localUrl}/?view=security#pair=${pair}`);
  // This tab was already open, so the link does not reload it. The page reads the secret when it next
  // connects: the engine drops an unpaired tab after 4 s, and the tab comes back 1.5 s later.
  await expect(page).toHaveURL(`${localUrl}/?view=security`, { timeout: 15_000 });
  await button("Add passkey").click();
  const dialog = page.getByRole("dialog", { name: "Add a passkey" });
  await dialog.getByRole("button", { name: "Add passkey", exact: true }).click();
  await expect(dialog).toHaveCount(0, { timeout: 15_000 });
  const registered = await state();
  expect(registered).toMatchObject({ passkey: true, account: { credentialId: signer } });
  const missing = await request.post(`${vault}/sign`, {
    headers,
    data: { revision: registered.revision, person, minute: 2, amount, recipient: "Ada" },
  });
  expect(missing.status()).toBe(403);
  expect(await state()).toMatchObject({ account: { history: [], balances: { XLM: "500.00" } } });

  await page.goto(`${localUrl}/?view=send`);
  await page.getByLabel("You send").fill(amount);
  await button("Review").click();
  const approve = "Approve with your mind and passkey";
  const review = page.getByRole("dialog", { name: approve });
  await expect(review).toContainText("Sign 120 XLM to Ada?");
  await expect(review).toContainText("Field · A used for unlock");
  await expect(review.getByLabel("Reading", { exact: true })).toHaveValue("2");
  await expect(review.getByLabel("Signing recording")).toHaveValue("117");
  const [result] = await Promise.all([
    page.waitForResponse(
      (res) => res.url() === `${engineUrl}/vault/sign` && res.request().method() === "POST",
    ),
    review.getByRole("button", { name: approve }).click(),
  ]);
  expect(result.ok(), result.ok() ? undefined : (await result.json()).detail).toBe(true);
  await expect(review.getByRole("heading", { name: "Signature verified" })).toBeVisible();
  expect(assertions).toBe(1);
  await cdp.send("WebAuthn.removeVirtualAuthenticator", { authenticatorId });
  const paid = await state();
  const proof = paid.lastProof;
  if (!proof) throw Error("Missing signed payment");
  expect(proof).toMatchObject({ commitment: signer, kind: "transfer", minute: 2, passkey: true });
  expect(paid.account?.history).toHaveLength(1);
  expect(paid.account?.history[0]).toMatchObject({ id: proof.digest, party: "Ada", amount });
  expect(paid.account?.balances.XLM).toBe("380.00");
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    review.getByRole("link", { name: "Download receipt" }).click(),
  ]);
  const path = info.outputPath("dual.json");
  await download.saveAs(path);
  const verification = execFileSync(
    ".venv/bin/python",
    ["-m", "noha.receipt", path, "--commitment", signer],
    { encoding: "utf8", env: { ...process.env, PYTHONPATH: "services/neuro:." } },
  );
  expect(verification).toContain(`Verified local ML-DSA-44 transfer · digest ${proof.digest}`);
  expect(verification).toContain("Verified WebAuthn assertion");
  expect(verification).toContain(unlocked.lastProof?.id);
  await button("Done").click();
  await page.goto(`${localUrl}/?view=attacks`);
  await button("Run contract checks").click();
  await expect(page.getByText(/Original verified · Rule 2/)).toBeVisible({ timeout: 30_000 });
  await expect(page.locator(".guarded-result").getByText("Blocked")).toHaveCount(4);
  expect((await state()).account?.balances.XLM).toBe("380.00");
  expect(writes).toEqual(
    ["registration", "register", "challenge", "sign", `guarded/${proof.digest}`].map(
      (route) => `/vault/${route}`,
    ),
  );
  const root = ".cache/replay-transactions";
  const log = readdirSync(root).find(
    (file) =>
      file.endsWith(".md") && readFileSync(`${root}/${file}`, "utf8").includes(proof.digest),
  );
  if (!log) throw Error("Missing local authorization log");
  expect(readFileSync(`${root}/${log}`, "utf8")).toContain("| sign | 120.00 | Refused (403) |");
  const host = readFileSync(".cache/guarded/local.md", "utf8")
    .split("\n")
    .filter((line) => line.includes(proof.digest));
  expect(
    host.filter((line) => line.includes("transfer 2 1200000000 3800000000 1200000000")),
  ).toHaveLength(2);
  expect(host.filter((line) => line.endsWith(" denied |"))).toHaveLength(8);
  console.log(`Local approval and recheck verified in ${root}/${log}`);
  expect(failures).toEqual([]);
});

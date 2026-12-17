import { expect, type Page } from "@playwright/test";

/** Drive a fresh public replay setup through the UI. This helper never starts a ledger action. */
export async function completeOnboarding(page: Page, muse = false): Promise<string> {
  const button = (name: string) => page.getByRole("button", { name, exact: true });
  const screen = async (name: string, frame: string) => {
    await expect(page.getByRole("heading", { name, exact: true })).toBeVisible({
      timeout: 180_000,
    });
    if (process.env.NOHA_SCREENSHOTS === "1") {
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({
        path: `.cache/stellar-ui/onboarding-${frame}.png`,
        animations: "disabled",
        fullPage: true,
      });
    }
  };
  await screen("Your mind is the key.", "1-welcome");
  await button("Get started").click();
  await screen("Choose a signal source", "2-source");
  await expect(page.getByLabel("Enrollment recording")).toHaveValue(muse ? "5" : "46");
  if (muse) {
    await expect(page.getByText(/Visit 2 · Recordings A and B/)).toBeVisible();
  } else {
    await expect(page.getByText(/120 s eyes open with 120 s eyes closed/)).toBeVisible();
    await expect(page.getByText(/First download ≈ 60 MB/)).toBeVisible();
  }
  await button("Check signal").click();
  await screen("Check the signal", "3-signal");
  if (!muse) await expect(page.getByText(/20 of 30 clean intervals/)).toBeVisible();
  await expect(page.getByRole("progressbar", { name: /usable intervals/ })).toHaveCount(4);
  await button("Continue").click();
  await screen("Enroll your vault", "4-enroll");
  await button("Enroll vault").click();
  await screen("Your backup is ready", "5-backup");
  const signer = page.locator(".day-address");
  const commitment = await signer.innerText();
  expect(commitment).toMatch(/^[a-f0-9]{64}$/);
  await button("Test restore").click();
  await expect(page.getByText("Backup restored · Same signer verified")).toBeVisible({
    timeout: 30_000,
  });
  await expect(signer).toHaveText(commitment);
  await button("Continue").click();
  await screen("Unlock with a later recording", "6-unlock");
  await expect(page.getByLabel("Reading", { exact: true })).toHaveValue(muse ? "1" : "4");
  if (!muse) await expect(page.getByText(/60 s eyes open with 60 s eyes closed/)).toBeVisible();
  await button("Unlock vault").click();
  await screen("Your vault is unlocked", "7-account");
  if (!muse) {
    await button("Add passkey").click();
    await screen("Add a passkey", "7b-passkey");
    await button("Skip for now").click();
  }
  await button("Continue").click();
  await screen("You’re in.", "8-complete");
  await expect(page.getByRole("link", { name: /Download the unlock receipt/ })).toBeVisible();
  await button("Open the console").click();
  await expect(button("Sign a payment")).toBeVisible();
  return commitment;
}

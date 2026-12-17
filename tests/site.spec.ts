import { expect, test } from "@playwright/test";

const site = "http://127.0.0.1:3000/site";

test.use({ reducedMotion: "reduce" });

test("present-to-pay examples and the chaptered story stay local", async ({ page }) => {
  await page.goto(site);
  const toggle = page.getByRole("switch").first();
  await expect(toggle).toBeChecked();
  await toggle.click();
  await expect(toggle).not.toBeChecked();
  const trigger = page.getByRole("button", { name: /play video/i }).first();
  await trigger.click();
  const dialog = page.getByRole("dialog", { name: "The story" });
  await expect(dialog).toBeVisible();
  await dialog.getByRole("button", { name: "Play", exact: true }).click();
  await dialog.getByRole("slider").fill("47");
  await expect(dialog.getByText(/Chapter 3 of 5/)).toBeVisible();
  await page.keyboard.press("k");
  await dialog.getByRole("button", { name: /Present to pay/ }).click();
  await expect(dialog.getByText(/Chapter 4 of 5/)).toBeVisible();
  await page.keyboard.press("End");
  await expect(dialog.getByRole("button", { name: "Watch again" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
});

test("mobile navigation, FAQ and article links work without horizontal page scroll", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(site);
  const trigger = page.getByRole("button", { name: "Open menu" });
  await trigger.click();
  const menu = page.getByRole("dialog", { name: "Menu" });
  await expect(menu.getByRole("link", { name: "How it works" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
  await page.getByRole("link", { name: "FAQ", exact: true }).click();
  const question = page.getByRole("button", { name: "Do I need a headset to try it?" });
  await question.click();
  await expect(question).toHaveAttribute("aria-expanded", "true");
  const action = page.locator(".site-cta .site-button.primary");
  await expect(action).toHaveAttribute("href", "/");
  for (const slug of ["research", "about", "security", "developers", "how-it-works"]) {
    const response = await page.goto(`${site}/${slug}`);
    expect(response?.status()).toBe(200);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    if (slug === "security") await expect(action).toHaveAttribute("href", "/?view=attacks");
    if (slug === "research") await expect(action).toHaveAttribute("href", "/?view=transparency");
    await page.evaluate(() => document.fonts.ready);
    expect(await page.evaluate(() => document.documentElement.scrollWidth), slug).toBe(390);
  }
  await page.getByRole("link", { name: /Sign the payment/ }).click();
  await expect(page).toHaveURL(/#step-4$/);
  expect((await page.goto(`${site}/missing`))?.status()).toBe(404);
  await expect(page.getByText("Nothing here.")).toBeVisible();
});
test("the protocol and quick start examples can be copied", async ({ page }) => {
  await page.addInitScript(() => {
    let copied = "";
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: async (text: string) => {
          copied = text;
        },
        readText: async () => copied,
      },
    });
  });
  await page.goto(`${site}/developers`);
  await page.getByRole("button", { name: "Copy Shell" }).click();
  await expect
    .poll(() => page.evaluate(() => navigator.clipboard.readText()))
    .toContain("make dev");
  await page.getByRole("button", { name: "Copy JSON" }).click();
  await expect
    .poll(() => page.evaluate(() => navigator.clipboard.readText()))
    .toContain('"presence.state"');
  await expect(page.getByText("alertness.state", { exact: true })).toBeVisible();
});

test("the production assets and evidence links resolve from disk", async ({ request }) => {
  for (const [url, marker] of [
    ["/ui/brand/logo-mark.svg", "<svg"],
    ["/ui/icons/solar/wallet.svg", "<svg"],
    ["/ui/signing.svg", "<svg"],
    ["/evidence/TRANSACTIONS.md", "Stellar testnet transactions"],
    ["/evidence/metrics.md", "EEG verification results"],
  ] as const) {
    const resource = await request.get(`http://127.0.0.1:3000${url}`);
    expect(resource.ok(), url).toBe(true);
    expect(await resource.text()).toContain(marker);
  }
});

import { readFile } from "node:fs/promises";
import { expect, type Page, test } from "@playwright/test";
import { engineUrl as engine, webUrl } from "./loopback";

const web = `${webUrl}/`;

const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });
const heading = (page: Page, name: string) => page.getByRole("heading", { name, exact: true });

test.beforeEach(async ({ request }) => {
  expect((await request.post(`${engine}/mock/reset`)).ok()).toBeTruthy();
});

test("enrollment pauses on contact loss and saves a metadata-only mock kit", async ({ page }) => {
  await page.goto(`${web}?view=onboarding`);
  await button(page, "Get started").click();
  await button(page, "Continue").click();
  await button(page, "Test weak contact").click();
  await expect(page.getByText("Adjust", { exact: true })).toBeVisible();
  await expect(button(page, "Continue")).toBeDisabled();
  await button(page, "Reconnect").click();
  await button(page, "Continue").click();
  await button(page, "Pause").click();
  await expect(page.getByRole("complementary")).toContainText("Signal lost");
  await button(page, "Resume").click();
  await button(page, "Finish learning").click();
  const confirmed = page.getByRole("checkbox");
  await expect(confirmed).toBeDisabled();
  const downloading = page.waitForEvent("download");
  await button(page, "Download").click();
  const path = await (await downloading).path();
  expect(JSON.parse(await readFile(path, "utf8"))).toStrictEqual({
    credentialId: "mock-credential",
    kind: "noha.mock.v1",
    issuedAt: expect.any(Number),
  });
  await confirmed.check();
  await button(page, "Continue").click();
  await button(page, "Check presence").click();
  await expect(heading(page, "You’re in.")).toBeVisible();
  await page.goto(`${web}?view=restore`);
  const input = page.getByLabel("Choose file");
  await input.setInputFiles({
    name: "invalid.json",
    mimeType: "application/json",
    buffer: Buffer.from("{}"),
  });
  await expect(page.getByText(/Choose a Noha mock kit/)).toBeVisible();
  await input.setInputFiles(path);
  await expect(heading(page, "Unlock your kit")).toBeVisible();
});

test("recovery rejects the wrong code and wrong signal on a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${web}?view=restore`);
  await button(page, "Use sample kit").click();
  const input = page.getByLabel("Demo code");
  await input.fill("FAIL");
  await button(page, "Unlock kit").click();
  await expect(page.getByText("That code doesn’t open this kit.")).toBeVisible();
  await input.fill("NOHA");
  await button(page, "Unlock kit").click();
  const signal = page.getByLabel("Mock signal");
  await signal.selectOption({ label: "mock-other" });
  await button(page, "Continue").click();
  await expect(heading(page, "Prove it’s you")).toBeVisible();
  expect(await page.evaluate(() => document.body.scrollWidth)).toBe(390);
  await expect(heading(page, "We couldn’t verify it’s you")).toBeVisible();
  await button(page, "Try again").click();
  await signal.selectOption({ label: "mock-owner" });
  await button(page, "Continue").click();
  await expect(heading(page, "Account restored")).toBeVisible();
});

test("reissue changes the mock credential and locks spending", async ({ page, request }) => {
  expect((await request.post(`${engine}/liveness/challenge`)).ok()).toBeTruthy();
  await page.goto(`${web}?view=security`);
  await button(page, "Reissue credential").click();
  await button(page, "Start").click();
  await button(page, "Finish learning").click();
  await button(page, "Confirm reissue").click();
  await expect(button(page, "Done")).toBeDisabled();
  await button(page, "Download").click();
  await page.getByRole("checkbox").check();
  await button(page, "Done").click();
  await expect(page.getByText(/^mock-credential-\d+$/)).toBeVisible();
  await expect(button(page, "Unlock to reissue")).toBeVisible();
});

test("each mindprint line flows separately and respects reduced motion at runtime", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto(`${web}?view=authentication`);
  const drawing = page.locator(".id-visual .mindprint");
  await expect(drawing).toBeInViewport();
  const geometry = () =>
    drawing.evaluate((svg) =>
      Array.from(svg.querySelectorAll("polygon"), (line) =>
        Array.from(line.points, ({ x, y }) => Math.hypot(x - 160, y - 160)),
      ),
    );
  const initial = await geometry();
  expect(initial).toHaveLength(4);
  await expect
    .poll(async () => {
      const current = await geometry();
      return current.map((points, i) => {
        const changes = points.map((r, j) => r - (initial[i]?.[j] ?? Number.NaN));
        // A rigid zoom leaves almost the same displacement at every bearing.
        return Math.max(...changes) - Math.min(...changes) > 0.4;
      });
    })
    .toEqual([true, true, true, true]);
  const lines = await geometry();
  for (const [i, line] of lines.entries()) {
    expect(line).toHaveLength(180);
    expect(Math.max(...line)).toBeLessThan(160);
    if (i > 0) expect(line.every((r, j) => r > (lines[i - 1]?.[j] ?? Number.NaN))).toBe(true);
  }
  await page.emulateMedia({ reducedMotion: "reduce" });
  await drawing.evaluate(
    () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
  );
  const paused = await geometry();
  await drawing.evaluate(
    () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
  );
  expect(await geometry()).toEqual(paused);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await expect.poll(geometry).not.toEqual(paused);
});

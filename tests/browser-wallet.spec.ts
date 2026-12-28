/** The built browser wallet as people use it, from the landing page to a restored backup. */
import { readFile } from "node:fs/promises";
import { expect, type Locator, type Page, test } from "@playwright/test";
import { Keypair, scValToNative, xdr } from "@stellar/stellar-sdk";
import { lanesAt } from "../apps/web/src/noha/lanes";
import { hurry, origin, serveWallet, touching } from "./built-wallet";
import { FakeTestnet, reply } from "./fake-testnet";

const explorer = "https://stellar.expert/explorer/testnet";

/** What someone can see and press. The dock and the sidebar share some names, so hidden twins do not count. */
function controls(page: Page) {
  const shell = page.locator(".noha");
  const button = (name: string) =>
    shell.getByRole("button", { name, exact: true }).filter({ visible: true });
  const places = shell.getByRole("navigation", { name: "Account" }).filter({ visible: true });
  /** While one screen is swept away, both are on the page. */
  const swept = () => expect(shell).not.toHaveClass(/moving/);
  return {
    shell,
    button,
    swept,
    press: (name: string) => button(name).click(),
    /** A place in the sidebar, or in the tab bar on phones. */
    visit: async (name: string) => {
      await places.getByRole("button", { name, exact: true }).click();
      await swept();
    },
    /** The one button that always holds the next step. */
    step: shell.locator(".cta"),
    balance: page.getByTestId("balance"),
    address: page.getByTestId("wallet-address"),
    alert: shell.getByRole("alert"),
  };
}

/** From an empty browser to a funded account. */
async function open(page: Page, chain: FakeTestnet) {
  const ui = controls(page);
  const problems = await serveWallet(page, chain);
  await page.goto(`${origin}/?view=onboarding`);
  for (const step of ["Enroll", "Unlock", "Create and fund"]) await ui.press(step);
  await expect(ui.balance).toHaveText("10.00", { timeout: 60_000 });
  await expect(ui.step).toHaveText("Send");
  const wallet = String(await ui.address.getAttribute("title"));
  return { ...ui, problems, wallet };
}

const grouped = (address: string) => address.replace(/(.{4})(?=.)/g, "$1 ");

/** Every XLM transfer on the ledger, as from, to and stroops. */
const transfers = (chain: FakeTestnet) =>
  chain.events
    .map(({ topic, value }) =>
      [...topic, value].map((v) => scValToNative(xdr.ScVal.fromXdr(v, "base64"))),
    )
    .filter(([name]) => name === "transfer")
    .map(([, ...transfer]) => transfer);

/**
 * How bright the drawing is over the dark page, and where the brain is, once per frame until `ms` after the next
 * click. The crown of the brain tells where: the recording runs into it further down. The picture is halved three
 * times, because Firefox would skip most of it on the way to a small one.
 */
const film = (page: Page, ms: number) =>
  page.evaluate(
    (ms) =>
      new Promise<{ at: number; x: number; light: number; story: boolean }[]>((done) => {
        const signal = document.querySelector<HTMLCanvasElement>(".noha .sig");
        const [wide, tall] = [innerWidth >> 3, innerHeight >> 3];
        const halves = [4, 2, 1].map((k) =>
          new OffscreenCanvas(wide * k, tall * k).getContext("2d", { willReadFrequently: true }),
        );
        if (!signal) return done([]);
        const frames: { at: number; x: number; light: number; story: boolean }[] = [];
        const start = performance.now();
        let end = Number.POSITIVE_INFINITY;
        const clicked = () => {
          end = performance.now() + ms;
        };
        addEventListener("click", clicked, { capture: true, once: true });
        const frame = () => {
          let picture: HTMLCanvasElement | OffscreenCanvas = signal;
          for (const half of halves) {
            if (!half) return done([]);
            const { canvas } = half;
            half.fillStyle = "rgb(11, 10, 9)";
            half.fillRect(0, 0, canvas.width, canvas.height);
            half.drawImage(picture, 0, 0, canvas.width, canvas.height);
            picture = canvas;
          }
          const data = halves.at(-1)?.getImageData(0, 0, wide, tall).data ?? [];
          const bright = (i: number) => Math.max(0, (data[i * 4 + 2] ?? 0) - 10);
          let [x, crown, light, top] = [0, 0, 0, tall];
          for (let i = 0; i < wide * tall; i++) {
            const row = Math.floor(i / wide);
            light += bright(i);
            if (light > 60) top = Math.min(top, row);
            if (row > top + 8) continue;
            crown += bright(i);
            x += bright(i) * (i % wide);
          }
          const now = performance.now();
          const at = now - start;
          const story = scrollY > 0 || !!document.querySelector(".at-landing");
          frames.push({ at, x: x / crown / wide, light, story });
          if (now < end) requestAnimationFrame(frame);
          else done(frames);
        };
        frame();
      }),
    ms,
  );

type Area = [x: number, y: number, width: number, height: number];

/** How bright the signal is over the dark page, in rows of cells across a part of the window. */
const light = (page: Page, area: Area, columns: number, rows: number) =>
  page.evaluate(
    ([[x, y, width, height], columns, rows]) => {
      const signal = document.querySelector<HTMLCanvasElement>(".noha .sig");
      const probe = new OffscreenCanvas(columns, rows).getContext("2d");
      if (!signal || !probe) return [];
      const at = signal.getBoundingClientRect();
      const d = signal.width / at.width;
      probe.imageSmoothingQuality = "high";
      probe.fillStyle = "rgb(11, 10, 9)";
      probe.fillRect(0, 0, columns, rows);
      const from = [(x - at.x) * d, (y - at.y) * d, width * d, height * d] as const;
      probe.drawImage(signal, ...from, 0, 0, columns, rows);
      const { data } = probe.getImageData(0, 0, columns, rows);
      const cell = (i: number) => Math.max(0, (data[i * 4 + 2] ?? 0) - 10);
      return Array.from({ length: rows }, (_, row) =>
        Array.from({ length: columns }, (_, column) => cell(row * columns + column)),
      );
    },
    [area, columns, rows] as const,
  );
const sum = (values: number[]) => values.reduce((a, b) => a + b, 0);

/** Two frames later whatever has just changed is on screen. */
const drawn = (page: Page) =>
  page.evaluate(
    () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))),
  );

/** The shell measures itself again once the new size is on screen. */
async function resize(page: Page, width: number, height: number) {
  await page.setViewportSize({ width, height });
  await drawn(page);
}

/** Words and controls that run off the side, and controls that something else covers. */
const lost = (page: Page) =>
  page.evaluate(() => {
    const shell = ".noha :is(h1, h2, p, a, button, input, dd)";
    return [...document.querySelectorAll<HTMLElement>(shell)]
      .filter((el) => el.checkVisibility({ visibilityProperty: true, opacityProperty: true }))
      .filter((el) => !el.closest(".vh, .title"))
      .filter((el) => {
        const { left, right, top, width, height } = el.getBoundingClientRect();
        if (width < 3) return false;
        if (left < -1 || right > innerWidth + 1) return true;
        if (!el.matches("button, input")) return false;
        const [x, y] = [left + width / 2, top + height / 2];
        // Lists scroll. What they hide right now is not lost.
        for (let box = el.parentElement; box; box = box.parentElement) {
          const { top, bottom } = box.getBoundingClientRect();
          if (getComputedStyle(box).overflowY !== "visible" && (y < top || y > bottom))
            return false;
        }
        const hit = document.elementFromPoint(x, y);
        return !!hit && !el.contains(hit);
      })
      .map((el) => el.textContent || el.getAttribute("aria-label"));
  });

/** Everything on this screen is readable and in reach, from a small phone to a large desktop. */
async function fits(
  page: Page,
  screen: string,
  { docked = true, keeps }: { docked?: boolean; keeps?: Locator } = {},
) {
  const { step } = controls(page);
  for (const [width, height] of [
    [1920, 1080],
    [1600, 540],
    [1440, 640],
    [1280, 720],
    [1080, 640],
    [1024, 768],
    [768, 1024],
    [640, 900],
    [844, 390],
    [390, 844],
    [412, 784],
    [375, 667],
    [360, 740],
    [320, 800],
    [320, 568],
  ] as const) {
    await resize(page, width, height);
    const where = `${screen} at ${width} × ${height}`;
    await expect.poll(() => lost(page), where).toEqual([]);
    await expect.poll(() => touching(page), where).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth), where).toBe(width);
    if (keeps) await expect(keeps, where).toBeVisible();
    if (!docked) continue;
    // A window shorter than the shell, such as a phone on its side, scrolls to the button.
    if (height < 504) await step.scrollIntoViewIfNeeded();
    await expect(step, where).toBeInViewport({ ratio: 1 });
  }
  await page.setViewportSize({ width: 1280, height: 800 });
}

test("the landing page turns into the wallet, and one signal lives through all of it", async ({
  page,
}) => {
  const { button, press, visit, swept, step, balance, shell } = controls(page);
  const problems = await serveWallet(page, new FakeTestnet());
  await page.goto(`${origin}/site/`);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The signal is the key.");
  await expect(step).toHaveAttribute("href", "/?view=onboarding");
  const kept = await page.evaluateHandle(() =>
    [".noha", ".sig", ".rail", ".nav", ".dock"].map((name) => document.querySelector(name)),
  );
  const survives = () => kept.evaluate((nodes) => nodes.every((node) => node?.isConnected));

  const [frames] = await Promise.all([film(page, 2200), step.click()]);
  await expect(page).toHaveURL(`${origin}/?view=onboarding`);
  await expect(page).toHaveTitle("Noha · Wallet");
  await expect(shell.getByRole("heading", { name: "Create a wallet." })).toBeVisible();
  expect(await survives()).toBe(true);
  // The brain travels to its new place. It never blinks out and never jumps.
  const last = frames.at(-1)?.light ?? 0;
  expect(last).toBeGreaterThan(0);
  expect(Math.min(...frames.map(({ light }) => light))).toBeGreaterThan(last / 2);
  expect(Math.abs((frames.at(-1)?.x ?? 0) - (frames[0]?.x ?? 0))).toBeGreaterThan(0.1);
  let from = frames[0];
  for (const frame of frames) {
    const ms = frame.at - (from?.at ?? 0);
    if (ms < 100) continue;
    expect(Math.abs(frame.x - (from?.x ?? 0)) / ms).toBeLessThan(0.0015);
    from = frame;
  }

  await press("Enroll");
  await press("Unlock");
  const pill = await shell.locator(".rail").boundingBox();
  await press("Create and fund");
  await expect(balance).toHaveText("10.00", { timeout: 60_000 });
  await expect(page).toHaveURL(`${origin}/?view=wallet`);
  expect(await survives()).toBe(true);
  // The logo pill has grown into the sidebar.
  expect(pill?.width).toBeCloseTo(240);
  expect(pill?.height).toBeCloseTo(48);
  await expect
    .poll(async () => (await shell.locator(".rail").boundingBox())?.height)
    .toBeGreaterThan(800);

  // The logo leads home. Leaving closes the vault.
  await visit("Receive");
  await shell.getByRole("link", { name: "Noha home" }).click();
  await expect(page).toHaveURL(`${origin}/site/`);
  await swept();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The signal is the key.");
  expect(await survives()).toBe(true);
  await page.goBack();
  await expect(button("Unlock")).toBeVisible();
  await expect(balance).toHaveCount(0);
  expect(problems).toEqual([]);
});

test("scrolling pours the brain into the four waves of the story, and the wallet starts from there", async ({
  page,
}) => {
  const problems = await serveWallet(page, new FakeTestnet());
  await page.goto(`${origin}/site/`);
  const signal = page.locator(".noha .sig");
  const title = page.getByRole("heading", { level: 1 });
  const { width, height } = page.viewportSize() ?? { width: 0, height: 0 };
  const top = async (part: Locator) => (await part.boundingBox())?.y ?? Number.NaN;
  /** The share of the signal that lies where the story below draws its waves. */
  const poured = async () => {
    const { y, k } = lanesAt(width, height);
    const rows = (await light(page, [0, 0, width, height], 40, height / 4)).map(sum);
    const near = (row: number, lane: number) =>
      Math.abs(row * 4 + 2 - y + (0.8 - 0.53 * lane) * k) < 0.19 * k;
    return sum(rows.filter((_, row) => [0, 1, 2, 3].some((lane) => near(row, lane)))) / sum(rows);
  };

  await expect.poll(poured).toBeLessThan(0.65);
  const first = await top(title);
  await page.mouse.move(width / 2, height / 2);
  for (const turns of [1, 2, 3]) {
    await page.mouse.wheel(0, height / 4);
    // The words leave and the drawing stays.
    await expect.poll(() => top(title)).toBeCloseTo(first - (turns * height) / 4, 0);
    expect(await top(signal)).toBe(0);
  }
  await expect.poll(poured).toBeGreaterThan(0.85);
  // All of it comes back together at the top.
  await page.mouse.wheel(0, (-3 * height) / 4);
  await expect.poll(poured).toBeLessThan(0.65);
  expect(await top(title)).toBeCloseTo(first, 0);

  // Further down the story draws the waves. After a reload the browser glides back to the same place.
  const place = () => page.evaluate(() => scrollY);
  await page.mouse.wheel(0, height * 1.5);
  await expect.poll(place).toBe(height * 1.5);
  await page.reload();
  await expect(page.locator(".field-run")).toHaveAttribute("data-held", "true");
  await drawn(page);
  await expect.poll(place).toBe(height * 1.5);

  // The waves are still there when the wallet opens, and gather into the brain.
  await expect(page.locator(".field")).toHaveCSS("opacity", "1");
  const start = page.getByRole("banner").getByRole("link", { name: /^(Get started|Start)/ });
  const [frames] = await Promise.all([film(page, 2200), start.click()]);
  await expect(page).toHaveURL(`${origin}/?view=onboarding`);
  const left = frames.filter(({ story }) => !story).map(({ light }) => light);
  expect(left.length).toBeGreaterThan(5);
  expect(Math.min(...left)).toBeGreaterThan((left.at(-1) ?? 0) / 4);
  expect(problems).toEqual([]);
});

test("the recording runs from the left edge into the brain and stays clear of the words", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const problems = await serveWallet(page, new FakeTestnet());
  const { shell, press } = controls(page);
  await page.goto(`${origin}/?view=onboarding`);
  for (const screen of ["Create a wallet.", "Restore a wallet."]) {
    if (screen.startsWith("Restore")) await press("Restore backup");
    await expect(shell.getByRole("heading", { name: screen })).toBeVisible();
    for (const [width, height] of [
      [1920, 1080],
      [1600, 900],
      [1440, 900],
      [1280, 800],
      [1280, 720],
      [1080, 800],
      [1366, 650],
      [1440, 640],
      [1080, 640],
      [1600, 540],
      [1024, 768],
      [768, 1024],
      [390, 844],
    ] as const) {
      await resize(page, width, height);
      const where = `${screen} at ${width} × ${height}`;
      const words = await shell
        .locator(".scr:not(.out)")
        .locator("h2, p, label, button, input")
        .evaluateAll((all) =>
          all
            .map((el) => el.getBoundingClientRect())
            .filter(({ width, height }) => width > 2 && height > 2)
            .map(({ x, y, width, height }): [number, number, number, number] => [
              x,
              y,
              width,
              height,
            ]),
        );
      expect(words.length, where).toBeGreaterThan(3);
      const crossed = [];
      for (const area of words)
        crossed.push(sum((await light(page, area, Math.ceil(area[2]), Math.ceil(area[3]))).flat()));
      expect(crossed, where).toEqual(words.map(() => 0));
      // Only the lowest windows have no room above their words.
      if (height < 700) continue;
      const above = await light(page, [0, 0, width, height], width / 4, height / 4);
      const lit = above[0]?.findIndex((_, column) => above.some((row) => (row[column] ?? 0) > 0));
      expect(lit, where).toBeLessThan(2);
    }
  }
  expect(problems).toEqual([]);
});

test("a wallet receives, pays, limits its agent, stops attacks and comes back from a backup", async ({
  page,
}) => {
  test.setTimeout(180_000);
  await hurry(page);
  const chain = new FakeTestnet();
  const shop = Keypair.random().publicKey();
  chain.accounts.set(shop, 0n);
  const problems = await serveWallet(page, chain);
  const { shell, button, press, visit, step, balance, address, alert } = controls(page);
  const amount = page.getByLabel("Amount in XLM");
  const to = page.getByLabel("Recipient address");
  const row = (hash: string | null) => shell.locator(`tr[data-hash="${hash}"]`);
  const receipt = shell.locator("p[data-hash]");
  let wallet = "";

  await test.step("someone else’s signal does not fit", async () => {
    await page.goto(`${origin}/?view=onboarding`);
    await expect(button("Participant 5")).toHaveAttribute("aria-pressed", "true");
    await expect(shell.getByRole("button", { name: "Visit 2" })).toBeDisabled();
    await press("Enroll");
    await press("Participant 2");
    await press("Unlock");
    await expect(shell.getByRole("heading", { name: "Stays locked." })).toBeVisible();
    await expect(shell).toContainText("Participant 2’s signal doesn’t fit Participant 5’s wallet.");
    expect(chain.calls).toEqual([]);
    await press("Participant 5");
    await press("Visit 4");
    await press("Unlock");
  });

  await test.step("create an account with an agent limit", async () => {
    const limit = page.getByLabel("Daily agent limit in XLM");
    await limit.fill("0");
    await press("Create and fund");
    await expect(shell).toContainText("Enter a daily limit above 0.");
    await limit.fill("3");
    await press("Create and fund");
    await expect(balance).toHaveText("10.00", { timeout: 60_000 });
    wallet = String(await address.getAttribute("title"));
    expect(wallet).toMatch(/^C[A-Z2-7]{55}$/);
    expect(chain.balances.get(wallet)).toBe(100_000_000n);
  });

  await test.step("a deposit from outside arrives on its own", async () => {
    await visit("Receive");
    await expect(address).toHaveText(grouped(wallet));
    await expect(shell.getByRole("img", { name: "QR code for this address" })).toBeVisible();
    await visit("Wallet");
    // The wake check replays another study's recording. Nothing here may say that someone is awake.
    await expect(shell.getByRole("region", { name: "Heartbeat" })).toContainText(
      "Wake check · BOAS replay",
    );
    await expect(shell).not.toContainText("awake");
    chain.deposit(shop, wallet, 12_500_000n);
    await expect(balance).toHaveText("11.25", { timeout: 30_000 });
  });

  await test.step("a payment is checked, reviewed, signed and settled", async () => {
    await visit("Send");
    for (const [xlm, recipient, problem] of [
      ["", shop, "Enter an amount."],
      ["99", shop, "You have 11.25 XLM."],
      ["0.25", "", "Add a recipient."],
      ["0.25", wallet, "That’s your own address."],
      ["0.25", `${shop.slice(0, -1)}${shop.endsWith("A") ? "B" : "A"}`, "That isn’t a complete"],
    ] as const) {
      await amount.fill(xlm);
      await to.fill(recipient);
      await press("Review payment");
      await expect(shell).toContainText(problem);
    }
    await press("Max");
    await expect(amount).toHaveValue("11.25");
    await amount.fill("0.25");
    await to.fill(shop);
    await press("Review payment");
    // What is about to be signed is on screen in full.
    await expect(shell.getByRole("definition").first()).toHaveText(grouped(shop));
    await press("Approve with EEG");
    await expect(step).toHaveText("Done", { timeout: 60_000 });
    expect(transfers(chain).at(-1)).toEqual([wallet, shop, 2_500_000n]);
    const hash = await receipt.getAttribute("data-hash");
    await expect(receipt.getByRole("link")).toHaveAttribute("href", `${explorer}/tx/${hash}`);
    await press("Done");
    await expect(balance).toHaveText("11.00");
    await visit("History");
    await expect(row(hash)).toContainText("Sent");
    await expect(row(hash)).toContainText("−0.25");
    await expect(row(hash).getByRole("link")).toHaveAttribute("href", `${explorer}/tx/${hash}`);
    await expect(shell.getByRole("row", { name: /^Heartbeat/ })).toHaveCount(1);
  });

  await test.step("the agent pays within its allowance until it is revoked", async () => {
    await visit("Agent guardrails");
    await expect(shell.getByRole("region", { name: "Agent rules" })).toContainText(
      "Pays without a heartbeat",
    );
    await page.getByLabel("Agent payment in XLM").fill("5");
    await press("Pay as agent");
    await expect(shell).toContainText("Over today’s allowance.");
    await page.getByLabel("Agent payment in XLM").fill("0.10");
    await press("Pay as agent");
    await expect(shell).toContainText("0.10 of 3.00 XLM spent.", { timeout: 60_000 });
    expect(transfers(chain).at(-1)).toEqual([wallet, expect.stringMatching(/^G/), 1_000_000n]);
    await press("Revoke agent");
    await press("Keep agent");
    await press("Revoke agent");
    await press("Revoke permanently");
    await expect(shell).toContainText("Agent revoked", { timeout: 60_000 });
    await expect(button("Pay as agent")).toHaveCount(0);
  });

  await test.step("testnet refuses all ten attacks", async () => {
    await visit("Attack Lab");
    // On a phone the button that stops the run stands below a sentence that changes all the time.
    const desktop = page.viewportSize();
    await page.setViewportSize({ width: 390, height: 844 });
    const places = await shell.locator(".page-h").evaluateHandle((head) => {
      const tops = new Set<number>();
      new MutationObserver(() => {
        tops.add(Math.round(head.querySelector("button")?.getBoundingClientRect().top ?? 0));
      }).observe(head, { subtree: true, childList: true, characterData: true });
      return tops;
    });
    await press("Run all ten");
    const receipts = shell.locator("tr[data-scenario] a");
    await expect(receipts).toHaveCount(10, { timeout: 90_000 });
    expect(await places.evaluate((tops) => tops.size)).toBe(1);
    if (desktop) await page.setViewportSize(desktop);
    const hashes = await receipts.evaluateAll((links: HTMLAnchorElement[]) =>
      links.map((link) => link.href),
    );
    expect(new Set(hashes).size).toBe(10);
    for (const href of hashes) expect(href).toMatch(/\/explorer\/testnet\/tx\/[0-9a-f]{64}$/);
    expect(chain.balances.get(wallet)).toBe(109_000_000n);
  });

  await test.step("Judge Mode explains eleven steps and sends nothing", async () => {
    const sent = chain.sent.length;
    await press("Judge Mode");
    const guide = shell.getByRole("dialog", { name: "Judge Mode" });
    while (await guide.getByRole("button", { name: "Back" }).isVisible())
      await guide.getByRole("button", { name: "Back" }).click();
    for (let i = 1; i <= 11; i++) {
      await expect(guide).toContainText(`Step ${i} of 11`);
      await guide.getByRole("button", { name: i === 11 ? "Finish tour" : "Next" }).click();
    }
    await expect(guide).toHaveCount(0);
    expect(chain.sent.length).toBe(sent);
  });

  await test.step("a backup brings the same wallet back", async () => {
    await visit("Security");
    const [download] = await Promise.all([page.waitForEvent("download"), press("Export backup")]);
    const code = (await page.getByTestId("recovery-code").innerText()).replace(/\s/g, "");
    expect(code).toMatch(/^[0-9a-f]{64}$/);
    const backup = await readFile(await download.path());
    expect(backup.includes(wallet) || backup.includes(code)).toBe(false);
    await press("I’ve written it down");
    await expect(page.getByTestId("recovery-code")).toHaveCount(0);
    await press("Reset demo data");
    await expect(shell).toContainText("Without a backup and its recovery code, you lose access.");
    await press("Keep it");
    await press("Reset demo data");
    await press("Erase local data");
    await expect(shell.getByRole("heading", { name: "Create a wallet." })).toBeVisible();

    await press("Restore backup");
    await press("Restore wallet");
    await expect(shell).toContainText("Add your backup file first");
    await page
      .getByLabel("Backup file")
      .setInputFiles({ name: "noha.json", mimeType: "application/json", buffer: backup });
    const secret = page.getByRole("textbox", { name: /recovery code/i });
    await secret.fill("ab");
    await press("Restore wallet");
    await expect(shell).toContainText("Enter all 64 characters of the recovery code");
    await secret.fill("ab".repeat(32));
    await press("Restore wallet");
    await expect(alert).toBeVisible();
    await secret.fill(code.replace(/(.{4})/g, "$1 "));
    await press("Restore wallet");
    await press("Visit 5");
    await press("Unlock");
    await expect(address).toHaveAttribute("title", wallet);
    await expect(balance).toHaveText("10.90", { timeout: 30_000 });
    await visit("Attack Lab");
    await expect(shell.locator("tr[data-scenario] a")).toHaveCount(10);
  });

  await test.step("signing out hides everything", async () => {
    await press("Sign out");
    await expect(button("Unlock")).toBeVisible();
    await expect(shell).not.toContainText(wallet.slice(0, 4));
  });
  expect(problems).toEqual([]);
});

test("every screen fits from 320 to 1920 pixels and keeps its button in view", async ({ page }) => {
  test.setTimeout(180_000);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await hurry(page);
  const chain = new FakeTestnet();
  const shop = Keypair.random().publicKey();
  chain.accounts.set(shop, 0n);
  const problems = await serveWallet(page, chain);
  const { shell, press, visit, step } = controls(page);

  await page.goto(`${origin}/site/`);
  await fits(page, "Landing");
  await page.goto(`${origin}/?view=onboarding`);
  await expect(step).toHaveText("Enroll");
  await fits(page, "Enroll");
  await press("Restore backup");
  await fits(page, "Restore");
  await press("Back");
  await press("Enroll");
  await expect(step).toHaveText("Unlock");
  await fits(page, "Unlock");
  await press("Unlock");
  await expect(step).toHaveText("Create and fund");
  await fits(page, "Create");
  await press("Create and fund");
  await expect(step).toHaveText("Send", { timeout: 60_000 });
  await fits(page, "Wallet");
  await visit("Receive");
  await fits(page, "Receive");
  await visit("Security");
  await expect(shell.getByRole("heading", { name: "Four checks on owner payments" })).toBeVisible();
  await expect(shell).toContainText("Own limits, no heartbeat");
  await fits(page, "Security");
  await visit("Agent guardrails");
  await fits(page, "Agent guardrails");
  await visit("Attack Lab");
  await fits(page, "Attack Lab", { docked: false });
  await visit("Send");
  await fits(page, "Send");
  await page.getByLabel("Amount in XLM").fill("0.25");
  await page.getByLabel("Recipient address").fill(shop);
  await press("Review payment");
  await expect(step).toHaveText("Approve with EEG");
  await fits(page, "Review");
  await press("Approve with EEG");
  await expect(step).toHaveText("Done", { timeout: 60_000 });
  await fits(page, "Sent");
  await visit("History");
  await fits(page, "History", { docked: false });
  await visit("Transparency");
  await expect(shell.getByRole("heading", { name: /What’s real/ })).toBeVisible();
  await expect(shell.getByRole("row", { name: /^Wake check Replayed/ })).toContainText(
    "BOAS participant 8, a different person",
  );
  await expect(shell.getByRole("row", { name: /^Agent payment Testnet/ })).toContainText(
    "Needs no heartbeat",
  );
  await fits(page, "Transparency", { docked: false });
  expect(problems).toEqual([]);
});

test("failures, questions and long amounts fit as well", async ({ page }) => {
  test.setTimeout(180_000);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await hurry(page);
  const chain = new FakeTestnet();
  const shop = Keypair.random().publicKey();
  chain.accounts.set(shop, 0n);
  const problems = await serveWallet(page, chain);
  const { shell, press, visit, step, balance, address, alert } = controls(page);
  const amount = page.getByLabel("Amount in XLM");
  const outage = (method: string) =>
    method.startsWith("/") ? undefined : new Response("upstream", { status: 503 });
  /** Press while testnet is down, and look at what the screen says. */
  async function fails(screen: string, name: string, keeps?: Locator) {
    chain.intercept = outage;
    await press(name);
    await expect(alert).toContainText("Stellar testnet is not answering.", { timeout: 60_000 });
    await fits(page, screen, { keeps });
    chain.intercept = undefined;
  }

  await page.goto(`${origin}/?view=onboarding`);
  await press("Enroll");
  await press("Unlock");
  await fails("A failed setup", "Create and fund");
  // The account is made. Its first deposit is not.
  chain.refuse = () =>
    chain.balances.size || chain.contracts.size > 1
      ? xdr.TransactionResultResult.txInsufficientFee()
      : undefined;
  await press("Try again");
  await expect(alert).toContainText("Testnet is busy", { timeout: 60_000 });
  await expect(balance).toHaveText("0.00");
  await fits(page, "An empty account");
  chain.refuse = undefined;
  await press("Try again");
  await expect(balance).toHaveText("10.00", { timeout: 60_000 });

  chain.deposit(shop, String(await address.getAttribute("title")), 100_000_000_001n);
  await expect(balance).toHaveText("10,010.0000001", { timeout: 30_000 });
  await fits(page, "A long balance");
  await visit("Send");
  await amount.fill("9999.1000001");
  await page.getByLabel("Recipient address").fill(shop);
  await fits(page, "A long payment");
  await press("Review payment");
  await expect(step).toHaveText("Approve with EEG");
  // The button offers the same payment again, so who it pays stays on the screen.
  const recipient = shell.locator(".kv").getByTitle(shop);
  await fails("A failed payment", "Approve with EEG", recipient);
  // Testnet takes the payment, and does not say what became of it.
  chain.intercept = (method) =>
    method === "getTransaction" ? new Response("upstream", { status: 503 }) : undefined;
  await press("Try again");
  await expect(alert).toContainText("Stellar has not confirmed this transaction yet.", {
    timeout: 60_000,
  });
  const link = String(await alert.getByRole("link").getAttribute("href"));
  expect(link).toMatch(/\/testnet\/tx\/[0-9a-f]{64}$/);
  await fits(page, "An unconfirmed payment", { keeps: recipient });
  chain.intercept = undefined;
  // A ledger took it after all. Until then Stellar queues nothing else from this helper.
  expect(chain.getTransaction({ hash: link.slice(-64) })).toMatchObject({ status: "SUCCESS" });
  await press("Approve with EEG");
  await expect(step).toHaveText("Done", { timeout: 60_000 });
  await fits(page, "A long payment that settled");
  await visit("History");
  await expect(shell.getByRole("row", { name: /^Sent/ })).toContainText("−9,999.1000001");
  await fits(page, "Long amounts in History", { docked: false });

  await visit("Wallet");
  await fails("A failed heartbeat", "Renew heartbeat");
  await visit("Receive");
  await fails("A failed deposit", "Fund with Friendbot");
  await visit("Agent guardrails");
  const toMerchant = page.getByLabel("Agent payment in XLM");
  await fails("A failed agent payment", "Pay as agent", toMerchant);
  await toMerchant.fill("5");
  await press("Pay as agent");
  await expect(shell).toContainText("Over today’s allowance.");
  await fits(page, "Too much for the agent");
  await press("Revoke agent");
  await fits(page, "Revoking the agent");
  await visit("Attack Lab");
  // Testnet explains itself in its own words, however many those are.
  chain.intercept = (method) =>
    method === "simulateTransaction"
      ? reply({ error: "HostError: Error(Contract, #4001) ".repeat(5), latestLedger: chain.ledger })
      : undefined;
  await press("Run all ten");
  await expect(alert).toContainText("Testnet simulation failed.", { timeout: 60_000 });
  await fits(page, "A failed attack", { docked: false });
  chain.intercept = undefined;
  await visit("Security");
  await press("Reset demo data");
  await fits(page, "Erasing the wallet");
  await press("Keep it");
  await press("Export backup");
  await expect(page.getByTestId("recovery-code")).toBeVisible();
  await fits(page, "The recovery code");
  expect(problems).toEqual([]);
});

test("addresses open the screen they name, and Back and Forward follow", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await hurry(page);
  const { shell, button, press, visit, step, balance, problems } = await open(
    page,
    new FakeTestnet(),
  );
  const title = shell.getByRole("heading", { level: 1 });
  const paper = shell.getByRole("region", { name: "What’s real, what’s replayed" });

  await visit("Receive");
  await expect(page).toHaveURL(`${origin}/?view=receive`);
  await visit("Security");
  await page.goBack();
  await expect(title).toHaveText("Receive");
  await page.goBack();
  await expect(balance).toHaveText("10.00");
  await page.goForward();
  await expect(title).toHaveText("Receive");

  // A reload locks the vault. The address is remembered until it opens again.
  await page.goto(`${origin}/?view=history`);
  await expect(balance).toHaveCount(0);
  await press("Unlock");
  await expect(title).toHaveText("History");
  await expect(page).toHaveURL(`${origin}/?view=history`);

  // Reading what is real needs no vault.
  await page.goto(`${origin}/?view=transparency`);
  await expect(paper).toBeVisible();
  await press("Close");
  await expect(paper).toHaveCount(0);
  await expect(page).toHaveURL(`${origin}/?view=onboarding`);
  await expect(button("Unlock")).toBeVisible();

  await page.goto(`${origin}/?network=mainnet`);
  await expect(shell).toContainText("Only Stellar testnet is supported.");
  await expect(step).toHaveText("Open testnet");
  await expect(step).toHaveAttribute("href", "/?view=wallet");
  await expect(button("Unlock")).toHaveCount(0);
  expect(problems).toEqual([]);
});

test("going home while the wallet is still loading stays home", async ({ page }) => {
  await hurry(page);
  const problems = await serveWallet(page, new FakeTestnet());
  const { shell, step } = controls(page);
  let arrive = () => {};
  const held = new Promise<void>((resolve) => {
    arrive = resolve;
  });
  const late: Promise<void>[] = [];
  // A slow network: the wallet's page is asked for, and arrives after the person has turned back.
  await page.route(
    (url) => url.origin === origin && (url.pathname === "/" || url.pathname.startsWith("/index")),
    (route) => {
      late.push(held.then(() => route.fallback()));
    },
  );
  await page.goto(`${origin}/site/`);
  await step.click();
  await expect(step).toHaveText("Enroll");
  await shell.getByRole("link", { name: "Noha home" }).click();
  await expect(step).toHaveText("Get started");
  arrive();
  await Promise.all(late);
  await page.waitForLoadState("networkidle");
  await expect(page).toHaveURL(`${origin}/site/`);
  await expect(page.locator("#flow")).toBeVisible();

  // It opens as usual the next time.
  await step.click();
  await expect(step).toHaveText("Enroll");
  await expect(page).toHaveURL(`${origin}/?view=onboarding`);
  await expect(page.locator("#flow")).toHaveCount(0);
  expect(problems).toEqual([]);
});

test("the keyboard alone reaches a settled payment", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await hurry(page);
  const chain = new FakeTestnet();
  const shop = Keypair.random().publicKey();
  chain.accounts.set(shop, 0n);
  const problems = await serveWallet(page, chain);
  const { shell, step, visit } = controls(page);
  /** Each step keeps the focus on the one button, so Enter goes on. */
  async function enter(name: string) {
    await expect(step).toHaveText(name, { timeout: 60_000 });
    await expect(step).toBeEnabled();
    await expect(step).toBeFocused();
    await page.keyboard.press("Enter");
  }
  await page.goto(`${origin}/site/`);
  await expect(step).toHaveText("Get started");
  await page.keyboard.press("Tab");
  for (const name of ["Get started", "Enroll", "Unlock", "Create and fund", "Send"])
    await enter(name);
  await expect(page.getByLabel("Amount in XLM")).toBeFocused();
  await page.keyboard.type("0.25");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Recipient address")).toBeFocused();
  await page.keyboard.type(shop);
  await page.keyboard.press("Enter");
  await expect(step).toHaveText("Approve with EEG");
  while (!(await step.evaluate((el) => el === document.activeElement)))
    await page.keyboard.press("Tab");
  await enter("Approve with EEG");
  await enter("Done");
  await expect(step).toHaveText("Send");
  expect(transfers(chain).at(-1)?.slice(1)).toEqual([shop, 2_500_000n]);

  // Escape closes what is open and gives the focus back.
  for (const [width, height, name] of [
    [768, 1024, /^Participant 5 (Heartbeat|Visit)/],
    [390, 844, "Participant 5 menu"],
  ] as const) {
    await page.setViewportSize({ width, height });
    const menu = shell.getByRole("button", { name });
    await menu.focus();
    await page.keyboard.press("Enter");
    await expect(menu).toHaveAttribute("aria-expanded", "true");
    await page.keyboard.press("Escape");
    await expect(menu).toHaveAttribute("aria-expanded", "false");
    await expect(menu).toBeFocused();
  }
  await expect(shell.getByRole("button", { name: "Testnet", exact: true }).first()).toBeVisible();
  await visit("Agent guardrails");
  const rules = shell.getByRole("region", { name: "Agent rules" });
  await rules.focus();
  await page.keyboard.press("End");
  await expect.poll(() => rules.evaluate((el) => el.scrollTop)).toBeGreaterThan(0);
  expect(problems).toEqual([]);
});

test("Send puts the cursor in the amount, and never takes it from someone typing", async ({
  page,
}) => {
  const { step, visit, problems } = await open(page, new FakeTestnet());
  const amount = page.getByLabel("Amount in XLM");
  const to = page.getByLabel("Recipient address");
  await step.click();
  await expect(amount).toBeFocused();
  await visit("Wallet");
  await step.click();
  await to.focus();
  // Longer than the amount waits for its screen to arrive.
  await page.waitForTimeout(900);
  await page.keyboard.type("GABC");
  await expect(to).toHaveValue("GABC");
  await expect(amount).toHaveValue("");
  expect(problems).toEqual([]);
});

test("only a press that follows the review approves a payment", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  // At real speed: the button waits long enough for a label to be read, and no longer.
  const chain = new FakeTestnet();
  const shop = Keypair.random().publicKey();
  chain.accounts.set(shop, 0n);
  const { press, visit, step, wallet, problems } = await open(page, chain);
  await visit("Send");
  const to = page.getByLabel("Recipient address");
  await page.getByLabel("Amount in XLM").fill("0.25");
  await to.fill(shop);

  await step.dblclick();
  await expect(step).toHaveText("Approve with EEG");
  await press("Edit payment");
  await to.focus();
  // A held key repeats. It opens the review once and stops there.
  for (let i = 0; i < 40; i++) {
    await page.keyboard.down("Enter");
    await page.waitForTimeout(40);
  }
  await page.keyboard.up("Enter");
  await expect(step).toHaveText("Approve with EEG");
  await expect(step).toBeFocused();
  expect(transfers(chain)).toHaveLength(1);

  await page.keyboard.press("Enter");
  await expect(step).toHaveText("Done", { timeout: 60_000 });
  expect(transfers(chain).slice(1)).toEqual([[wallet, shop, 2_500_000n]]);
  expect(problems).toEqual([]);
});

test("what cannot be undone asks every time, also after a failure", async ({ page, context }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await hurry(page);
  const chain = new FakeTestnet();
  const { shell, button, press, visit, step, balance, alert, wallet, problems } = await open(
    page,
    chain,
  );
  const attack = (name: string, tab = page) => tab.locator(`tr[data-scenario="${name}"]`);

  await test.step("Enter in a field does not answer the question beside it", async () => {
    await visit("Agent guardrails");
    await press("Revoke agent");
    await expect(step).toHaveText("Revoke permanently");
    await page.getByLabel("Agent payment in XLM").press("Enter");
    await expect(shell).toContainText("0.10 of 2.00 XLM spent.", { timeout: 60_000 });
    expect(chain.contracts.get(wallet)?.revoked).toBeUndefined();
    // The agent needs no heartbeat. This account has never sent one.
    expect(chain.contracts.get(wallet)?.heartbeat).toBeUndefined();
  });

  await test.step("an attack holds up erasing, and the question comes back", async () => {
    // This attack waits for presence to expire. While testnet does not tell the time, it waits.
    chain.intercept = (method) => (method === "getLatestLedger" ? "hang" : undefined);
    await visit("Attack Lab");
    await attack("stale_heartbeat").getByRole("button").click();
    await visit("Security");
    await press("Reset demo data");
    await press("Erase local data");
    await expect(shell).toContainText("An attack is still running.");
    await press("Keep it");
    await expect(shell).not.toContainText("An attack is still running.");
    await press("Reset demo data");
    await expect(shell).toContainText("Without a backup and its recovery code, you lose access.");
    await press("Keep it");
  });

  await test.step("signing out lets go of the attack", async () => {
    await press("Sign out");
    await press("Unlock");
    await expect(balance).toHaveText("9.90");
    await visit("Attack Lab");
    await expect(attack("stale_heartbeat").getByRole("button")).toHaveText("Run");
    await attack("fee_payer").getByRole("button").click();
    await expect(attack("fee_payer").getByRole("link")).toBeVisible({ timeout: 60_000 });
    await expect(attack("stale_heartbeat").getByRole("link")).toHaveCount(0);
  });

  await test.step("a vault that another tab has changed is not erased", async () => {
    const tab = await context.newPage();
    await hurry(tab);
    const other = controls(tab);
    problems.push(...(await serveWallet(tab, chain)));
    await tab.goto(`${origin}/?view=wallet`);
    await other.press("Unlock");
    await other.visit("Attack Lab");
    await attack("impostor", tab).getByRole("button").click();
    await expect(attack("impostor", tab).getByRole("link")).toBeVisible({ timeout: 60_000 });
    await tab.close();

    await visit("Security");
    await press("Reset demo data");
    await press("Erase local data");
    await expect(alert).toContainText("Wallet changed in another tab. Reload to continue.");
    await expect(page).toHaveURL(`${origin}/?view=onboarding`);
    await expect(step).toHaveText("Erase local data");
    await press("Keep it");
    await expect(button("Unlock")).toBeVisible();
    await page.reload();
    await press("Unlock");
    await expect(balance).toHaveText("9.90");
  });
  expect(problems).toEqual([]);
});

test("a slow ledger shows as loading, and old numbers are marked as delayed", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await hurry(page);
  const chain = new FakeTestnet();
  const { shell, press, balance, problems } = await open(page, chain);
  await press("Sign out");
  let answer = () => {};
  const held = new Promise<void>((resolve) => {
    answer = resolve;
  });
  await page.route("https://soroban-testnet.stellar.org/**", async (route) => {
    await held;
    await route.fallback();
  });
  await press("Unlock");
  await expect(balance).toHaveText("Loading");
  await expect(shell).toContainText("Reading Stellar testnet.");
  await expect(shell.getByRole("button", { name: /Refresh ledger/ })).toContainText("Connecting");
  answer();
  await expect(balance).toHaveText("10.00", { timeout: 30_000 });

  chain.intercept = () => new Response("upstream", { status: 503 });
  await shell.getByRole("button", { name: /Refresh ledger/ }).click();
  await expect(shell).toContainText("Delayed, retrying", { timeout: 30_000 });
  await expect(balance).toHaveText("10.00");
  chain.intercept = undefined;
  await expect(shell).toContainText(/Ledger 6,442,\d{3}/, { timeout: 30_000 });
  expect(problems).toEqual([]);
});

test("History shows a receipt in full, and only after a ledger has answered", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await hurry(page);
  const chain = new FakeTestnet();
  const shop = Keypair.random().publicKey();
  chain.accounts.set(shop, 0n);
  const { shell, press, visit, alert, wallet, problems } = await open(page, chain);
  const known = chain.sent.length;
  const receipt = (hash: string) => shell.locator(`tr[data-hash="${hash}"]`);
  const opener = (hash: string) => receipt(hash).getByRole("button");
  const whole = shell.locator(".whole-row");
  const pay = async (xlm: string) => {
    await visit("Send");
    await page.getByLabel("Amount in XLM").fill(xlm);
    await page.getByLabel("Recipient address").fill(shop);
    await press("Review payment");
    await press("Approve with EEG");
  };
  const hashOf = (i: number) => Buffer.from(chain.sent[i]?.hash() ?? []).toString("hex");

  // The heartbeat lands, and no answer comes for the payment that follows it.
  chain.intercept = (method) =>
    method === "getTransaction" && chain.sent.length === known + 2
      ? reply({
          status: "NOT_FOUND",
          latestLedger: chain.ledger,
          latestLedgerCloseTime: String(chain.now),
        })
      : undefined;
  await pay("0.25");
  await expect(alert).toContainText("has not confirmed this transaction yet", { timeout: 90_000 });
  const [heartbeat, payment] = [hashOf(known), hashOf(known + 1)];
  await expect(alert.getByRole("link")).toHaveAttribute("href", `${explorer}/tx/${payment}`);
  await visit("History");
  await expect(receipt(heartbeat)).toBeVisible();
  await expect(receipt(payment)).toHaveCount(0);
  await expect(shell).not.toContainText("Succeeded");

  // Then a ledger includes it. The wallet finds it by itself and has not paid again.
  chain.intercept = undefined;
  chain.getTransaction({ hash: payment });
  await expect(receipt(payment)).toBeVisible({ timeout: 60_000 });
  expect(chain.sent).toHaveLength(known + 2);
  expect(transfers(chain).slice(1)).toEqual([[wallet, shop, 2_500_000n]]);

  // The ledger closes too late for the next payment. It holds that transaction, and undid it.
  chain.intercept = (method) => {
    if (method === "getTransaction" && chain.sent.length === known + 4) {
      chain.intercept = undefined;
      chain.now += 100;
    }
    return undefined;
  };
  await pay("0.5");
  await expect(alert).toBeVisible({ timeout: 90_000 });
  const late = hashOf(known + 3);
  expect(transfers(chain)).toHaveLength(2);
  await visit("History");
  await expect(receipt(late)).toContainText("Refused");

  // The keyboard opens one receipt at a time. Each gives the answer that RPC gives for its hash.
  for (const hash of [heartbeat, late, payment]) {
    await opener(hash).focus();
    await page.keyboard.press("Enter");
    await expect(opener(hash)).toHaveAttribute("aria-expanded", "true");
    await expect(whole).toHaveCount(1);
    const { status, ledger } = chain.getTransaction({ hash }) as { status: string; ledger: number };
    expect(status).toBe(hash === late ? "FAILED" : "SUCCESS");
    await expect(whole).toContainText(
      `${hash === late ? "Failed" : "Succeeded"} in ledger ${ledger.toLocaleString("en-US")} on `,
    );
    await expect(whole).toContainText(hash);
  }
  await expect(whole).toContainText(`To${shop}`);
  await whole.getByRole("button", { name: "Copy" }).click();
  await expect(whole.getByRole("button", { name: "Copied" })).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(payment);
  await expect(receipt(payment).getByRole("link")).toHaveAttribute(
    "href",
    `${explorer}/tx/${payment}`,
  );

  // Nothing is cut off, and nothing runs out of the page.
  await page.keyboard.press("Tab");
  await opener(payment).focus();
  for (const width of [320, 390, 768, 860, 1080, 1440, 1920]) {
    await page.setViewportSize({ width, height: 800 });
    await expect(whole).toBeVisible();
    const spill = await shell.locator(".page.hist").evaluate((list) => {
      const wide = (el: Element) => el.scrollWidth - el.clientWidth;
      return [list, ...list.querySelectorAll(".whole-row dd")].map(wide);
    });
    expect(
      spill.filter((over) => over > 0),
      `at ${width}px`,
    ).toEqual([]);
    for (const target of [opener(payment), whole.getByRole("button")])
      expect((await target.boundingBox())?.height, `at ${width}px`).toBeGreaterThanOrEqual(44);
    // The focus ring goes around the name. The list does not cut it off.
    const ring = await opener(payment).evaluate((button) => {
      const { outlineOffset, outlineStyle, outlineWidth } = getComputedStyle(button);
      const reach = Number.parseFloat(outlineOffset) + Number.parseFloat(outlineWidth);
      const box = button.getBoundingClientRect();
      const list = button.closest(".page")?.getBoundingClientRect();
      return {
        style: outlineStyle,
        room: box.left - reach - (list?.left ?? box.left),
        bottom: box.bottom + reach,
      };
    });
    expect(ring.style, `at ${width}px`).toBe("solid");
    expect(ring.room, `at ${width}px`).toBeGreaterThanOrEqual(0);
    // The time under the name stays inside its row, and below the ring.
    const [time, line] = [receipt(payment).locator(".narrow"), receipt(payment)];
    if (await time.isVisible()) {
      const [low, edge] = [await time.boundingBox(), await line.boundingBox()];
      if (!low || !edge) throw Error("No row on screen");
      expect(edge.y + edge.height - (low.y + low.height), `at ${width}px`).toBeGreaterThan(5);
      expect(low.y - ring.bottom, `at ${width}px`).toBeGreaterThanOrEqual(0);
    }
  }
  await opener(payment).click();
  await expect(whole).toHaveCount(0);

  // Recent activity stays as short as it was.
  await visit("Wallet");
  await expect(shell.locator(".low tbody tr")).toHaveCount(3);
  await expect(shell.locator(".low tbody button")).toHaveCount(0);
  expect(problems).toEqual([]);
});

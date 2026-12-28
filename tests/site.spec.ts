import { appendFile, mkdir, readFile } from "node:fs/promises";
import { expect, type Locator, test } from "@playwright/test";
import { webUrl } from "./loopback";
import { recordedRates } from "./recorded-rates";

const site = `${webUrl}/site`;

test.use({ reducedMotion: "reduce" });

test("Authentication leads to the active local engine from the site and the phone tabs", async ({
  page,
}) => {
  test.setTimeout(90_000);
  const navigation = page.getByRole("navigation", { name: "Main" });
  const footer = page.getByRole("navigation", { name: "Footer" });
  await page.goto(site);
  await page.evaluate(() => document.fonts.ready);
  for (const width of [1440, 1024, 981]) {
    await page.setViewportSize({ width, height: 900 });
    const link = footer.getByRole("link", { name: "Authentication" });
    await expect(link).toBeVisible();
    expect(
      await navigation.evaluate((bar) =>
        Array.from(bar.children).every(
          (el) => el.getBoundingClientRect().bottom <= bar.getBoundingClientRect().bottom + 1,
        ),
      ),
      `All navigation items fit on one row at ${width}px`,
    ).toBe(true);
    if (process.env.NOHA_SCREENSHOTS === "1")
      await page.screenshot({ path: `.cache/ui/auth-landing-${width}.png` });
  }
  await footer.getByRole("link", { name: "Authentication" }).click();
  await expect(page).toHaveURL(`${webUrl}/?view=authentication`);
  const auth = page.getByRole("main", { name: "Authentication" });
  await expect(auth).toContainText("MOCK");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(webUrl);
  await expect(page.getByText("MOCK", { exact: true })).toBeVisible();
  const tab = page
    .getByRole("navigation", { name: "Mobile" })
    .getByRole("button", { name: "Authentication" });
  await expect(tab).toBeInViewport();
  await tab.click();
  await expect(auth).toContainText("MOCK");
});

async function expectPlayback(video: Locator) {
  await expect
    .poll(() =>
      video.evaluate((v: HTMLVideoElement) => ({
        error: v.error?.message ?? null,
        playing: !v.paused && v.currentTime > 0,
        decoded: v.getVideoPlaybackQuality().totalVideoFrames > 0,
      })),
    )
    .toEqual({ error: null, playing: true, decoded: true });
}

test("the chaptered story stays local", async ({ page }) => {
  await page.goto(site);
  const trigger = page.getByRole("button", { name: /play video/i }).first();
  await trigger.click();
  const dialog = page.getByRole("dialog", { name: "The story" });
  await expect(dialog).toBeVisible();
  await dialog.getByRole("button", { name: "Play", exact: true }).click();
  const film = dialog.locator("video");
  await expectPlayback(film);
  await expect.poll(() => film.evaluate((v: HTMLVideoElement) => v.duration)).toBeCloseTo(120, 1);
  await page.keyboard.press("m");
  await expect(film).toHaveJSProperty("muted", true);
  await page.keyboard.press("c");
  await expect(dialog.getByRole("button", { name: "Captions" })).toHaveAttribute(
    "aria-pressed",
    "false",
  );
  await dialog.getByRole("slider").fill("47");
  await expect(dialog.getByText(/Chapter 3 of 5/)).toBeVisible();
  await page.keyboard.press("k");
  await dialog.getByRole("button", { name: /Present to pay/ }).click();
  await expect(dialog.getByText(/Chapter 4 of 5/)).toBeVisible();
  await page.keyboard.press("End");
  const restart = dialog.getByRole("button", { name: "Watch again" });
  await expect(restart).toBeVisible();
  await expect(dialog.getByRole("link", { name: "Get started" })).toHaveAttribute(
    "href",
    "/?view=onboarding",
  );
  await restart.click();
  await expect(dialog.getByText(/Chapter 1 of 5/)).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
  await trigger.click();
  await expect(dialog.getByText("2 min · Captions off")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(trigger).toBeFocused();
});

test("mobile navigation, FAQ and article links work without horizontal page scroll", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(site);
  const navigation = page.getByRole("navigation", { name: "Main" });
  for (const name of ["How it works", "Security", "Get started"])
    await expect(navigation.getByRole("link", { name, exact: true })).toBeInViewport({ ratio: 1 });
  await page.getByRole("link", { name: "FAQ", exact: true }).click();
  const question = page.getByRole("button", { name: "Do I need a headset to try it?" });
  await question.click();
  await expect(question).toHaveAttribute("aria-expanded", "true");
  const action = page.locator(".site-cta .site-button.primary");
  await expect(action).toHaveAttribute("href", "/?view=console");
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
  await expect(page.getByRole("link", { name: /Sign the payment/ })).toHaveAttribute(
    "aria-current",
    "step",
  );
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
    .toMatch(/^make demo[\s\S]*docker compose up/);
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
    const resource = await request.get(`${webUrl}${url}`);
    expect(resource.ok(), url).toBe(true);
    expect(await resource.text()).toContain(marker);
  }
});

test("story recovers from failed media and restores its controls on a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const media = "**/story/noha.webm";
  await page.route(media, (route) => route.abort());
  await page.goto(site);
  await page
    .getByRole("button", { name: /Play video/ })
    .first()
    .click();
  const dialog = page.getByRole("dialog", { name: "The story" });
  await expect(dialog.getByRole("alert")).toContainText("didn’t load");
  await expect(dialog.getByRole("button", { name: /Try to break it/ })).toBeVisible();
  await page.unroute(media);
  await dialog.getByRole("button", { name: "Retry" }).click();
  await expect(dialog.getByRole("slider")).toBeVisible();
  await expectPlayback(dialog.locator("video"));
  await dialog.getByRole("button", { name: "Full screen", exact: true }).click();
  await dialog.getByRole("button", { name: "Exit full screen" }).click();
  await dialog.getByRole("button", { name: "Pause", exact: true }).click();
  await page.setViewportSize({ width: 844, height: 390 });
  await expect(dialog.getByRole("button", { name: "Resume" })).toBeInViewport({ ratio: 1 });
  await expect(dialog.getByRole("slider")).toBeInViewport({ ratio: 1 });
  await dialog.getByRole("button", { name: /Try to break it/ }).click();
  await expect(dialog.getByText(/Chapter 5 of 5/)).toBeVisible();
  await expect(dialog.getByRole("slider")).toHaveAttribute("aria-valuetext", /Try to break it/);
  await dialog.getByRole("button", { name: "Close video" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.locator("video")).toHaveCount(0);
});

test("every page shares its own card, title and canonical address", async ({ page, request }) => {
  const seen = new Set<string>();
  for (const path of [
    "",
    "/how-it-works",
    "/security",
    "/research",
    "/developers",
    "/about",
    "/faq",
  ]) {
    await page.goto(`${site}${path}`);
    const meta = (selector: string) => page.locator(selector).getAttribute("content");
    const card = (await meta('meta[property="og:image"]')) ?? "";
    expect(card, path).toMatch(/^https:\/\/noha\.network\/ui\/brand\/og[a-z-]*\.png$/);
    expect(await meta('meta[property="og:url"]')).toBe(`https://noha.network/site${path}`);
    expect(await meta('meta[name="twitter:card"]')).toBe("summary_large_image");
    expect(await meta('meta[property="og:image:width"]')).toBe("1200");
    expect(await meta('meta[property="og:image:height"]')).toBe("630");
    const image = await request.get(`${webUrl}${new URL(card).pathname}`);
    expect(image.ok(), card).toBe(true);
    expect(image.headers()["content-type"]).toBe("image/png");
    seen.add(card);
    seen.add(await page.title());
  }
  expect(seen.size).toBe(14);
});

test("the wallet and console share the home card under their own title", async ({ page }) => {
  for (const path of ["/", "/demo"]) {
    await page.goto(`${webUrl}${path}`);
    const meta = (selector: string) => page.locator(selector).getAttribute("content");
    expect(await meta('meta[property="og:image"]'), path).toBe(
      "https://noha.network/ui/brand/og.png",
    );
    expect(await meta('meta[name="twitter:card"]'), path).toBe("summary_large_image");
    await expect(page.locator('meta[property="og:url"]'), path).toHaveCount(0);
    await expect(page, path).toHaveTitle("Noha · Neural Console");
  }
});

test("website links into the app always name a view", async ({ page }) => {
  // noha.network sends its bare root to the website, so a bare / link would loop back here.
  for (const path of ["", "/how-it-works", "/security", "/research", "/developers", "/about"]) {
    await page.goto(`${site}${path}`);
    await expect(page.locator('a[href="/"]'), path).toHaveCount(0);
  }
  await page.goto(`${site}/faq`);
  await expect(page.locator('a[href="/"]')).toHaveCount(0);
  await expect(page.getByRole("link", { name: "Open console" })).toHaveAttribute(
    "href",
    "/?view=console",
  );
  await expect(
    page.getByRole("navigation", { name: "Footer" }).getByRole("link", { name: "Open Noha" }),
  ).toHaveAttribute("href", "/?view=console");
});

test("only the bare root of noha.network redirects to the website", async () => {
  const { redirects } = JSON.parse(await readFile("vercel.json", "utf8"));
  expect(redirects).toEqual([
    {
      // Vercel matches sources strictly, so the pattern must take trailing slashes and the root.
      source: "/:path(.*)",
      has: [{ type: "host", value: "www.noha.network" }],
      destination: "https://noha.network/:path",
      permanent: true,
    },
    {
      source: "/",
      has: [{ type: "host", value: "noha.network" }],
      // The wallet's own entries keep working: links name a view, and the testnet guard reads network.
      missing: [
        { type: "query", key: "view" },
        { type: "query", key: "network" },
      ],
      destination: "/site/",
      permanent: false,
    },
  ]);
});

test("marketing links reach each page, section and onboarding", async ({ page }) => {
  await page.goto(site);
  const headings = page.getByRole("heading", { level: 1 });
  await expect(headings).toBeVisible();
  const destinations = await page
    .locator('a[href^="/site"]')
    .evaluateAll((links: HTMLAnchorElement[]) => [...new Set(links.map((link) => link.href))]);
  expect(destinations).toContain(`${site}/how-it-works`);
  for (const href of destinations) {
    const url = new URL(href);
    const response = await page.goto(url.href);
    if (response) expect(response.status(), href).toBe(200);
    await expect(headings).toBeVisible();
    if (url.hash) await expect(page.locator(url.hash)).toHaveCount(1);
    const starts = page.getByRole("link", { name: "Get started" });
    expect(await starts.count()).toBeGreaterThan(0);
    for (const start of await starts.all())
      await expect(start).toHaveAttribute("href", "/?view=onboarding");
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page
    .getByRole("navigation", { name: "Main" })
    .getByRole("link", { name: "Get started" })
    .click();
  await expect(page).toHaveURL(`${webUrl}/?view=onboarding`);
});

test("research separates the current replay measurements from earlier trials", async ({ page }) => {
  const current = recordedRates("weighted");
  await page.goto(site);
  await expect(page.locator(".site-score strong")).toHaveText(current.both);
  await page.goto(`${site}/research`);
  await expect(page.getByText(current.both, { exact: true })).toBeVisible();
  await expect(page.getByText(/Weighted totals include/)).toContainText(
    `${current.unusableOwner} owner attempt and ${current.unusableOther} other-person attempts`,
  );
  for (const [model, label, detail] of [
    ["weighted", "Weighted model", "Current replay"],
    ["extended", "Extended model", "Earlier study"],
    ["margin", "Margin model", "Shorter enrollment"],
    ["mixed", "Mixed spectral model", "Prior replay"],
  ] as const) {
    const rates = recordedRates(model);
    const row = page.getByRole("row").filter({ hasText: label });
    await expect(row.getByRole("rowheader")).toContainText(detail);
    await expect(row.getByRole("cell")).toHaveText([rates.owner, rates.other, rates.every]);
  }
  for (const [study, file] of [
    ["Extended", "reserved"],
    ["Weighted", "reserved-weighted"],
    ["Dortmund", "dortmund"],
    ["HEROIC", "heroic"],
  ] as const) {
    const rates = recordedRates(file);
    const article = page
      .getByRole("article")
      .filter({ has: page.getByRole("heading", { name: study, exact: true }) });
    await expect(article.locator("dd")).toHaveText([
      rates.enrollment,
      rates.owner,
      rates.other,
      rates.every,
    ]);
  }
  const muse = page
    .getByRole("article")
    .filter({ has: page.getByRole("heading", { name: "Later visits" }) });
  await expect(muse.locator("dd")).toHaveText(["12/12", "22/40", "0/440", "11/20"]);
  const payments = page
    .getByRole("article")
    .filter({ has: page.getByRole("heading", { name: "Unlock and sign", exact: true }) });
  await expect(payments.locator("dd")).toHaveText(["12/12", "26/40", "0/440", "13/20"]);
  await expect(page.getByRole("row").filter({ hasText: "Earlier joint model" })).toContainText(
    "1–3/1,125",
  );
  await expect(page.getByRole("row").filter({ hasText: "Shape and phase" })).toContainText(
    "2/1,125",
  );
});

test("browser-only demo locks on drowsiness, exposes receipts and never calls the engine", async ({
  page,
}) => {
  const connections: string[] = [];
  page.on("websocket", (socket) => {
    if (!new URL(socket.url()).pathname.startsWith("/_next/")) connections.push(socket.url());
  });
  page.on("request", (request) => {
    if (request.method() !== "GET" || !request.url().startsWith(`${webUrl}/`)) {
      connections.push(request.url());
    }
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${webUrl}/demo`);
  const button = (name: string) => page.getByRole("button", { name, exact: true });
  await button("Enroll the owner").click();
  const unlock = button("Unlock the vault");
  await page.getByLabel("Return signal").selectOption("Other person");
  await expect(unlock).toBeDisabled();
  await page.getByLabel("Return signal").selectOption("Owner");
  await unlock.click();
  await page.getByLabel("Alertness").selectOption("Drowsy");
  await expect(unlock).toBeDisabled();
  await page.getByLabel("Alertness").selectOption("Awake");
  await unlock.click();
  await button("Approve 25.00 XLM").click();
  await expect(page.getByText("475.00 XLM")).toBeVisible();
  await mkdir(".cache/ui-tests", { recursive: true });
  await appendFile(
    ".cache/ui-tests/mock-transactions.md",
    `## Browser-only demo\n\n| UTC | Activity | Result | Amount | Party | Details |\n| --- | --- | --- | --- | --- | --- |\n| ${new Date().toISOString()} | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |\n\n`,
  );
  await button("Agent guardrails").click();
  await button("Revoke agent").click();
  await expect(page.getByText("Agent revoked")).toBeVisible();
  await button("Attack Lab").click();
  await expect(page.getByText("Blocked · heartbeat expired")).toBeVisible();
  await page.getByRole("slider").press("ArrowLeft");
  await expect(page.getByText("Presence check passed")).toBeVisible();
  await button("See testnet receipts").click();
  await expect(page.locator('a[href^="https://stellar.expert/"]')).toHaveCount(8);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  expect(connections).toEqual([]);
});

test("the website ties the heartbeat to owner payments and claims no live reading", async ({
  page,
}) => {
  const read = async (path: string) => {
    await page.goto(`${site}${path}`);
    return ((await page.locator("body").textContent()) ?? "").replace(/\s+/g, " ");
  };
  const [home, steps, security, faq] = [
    await read(""),
    await read("/how-it-works"),
    await read("/security"),
    await read("/faq"),
  ];
  // The wake check replays someone else's sleep recording, and the agent pays without a heartbeat.
  for (const words of [home, steps, security, faq])
    expect(words).not.toMatch(/Minds don’t|reads awake|is awake|checks on every payment/);
  for (const words of [home, security]) expect(words).toContain("Four checks on owner payments.");
  expect(home).toContain("BOAS participant 8, a different person");
  for (const words of [home, steps]) expect(words).toContain("own payments need no heartbeat");
  expect(home).toContain("With a Muse S, 3 of 21 people completed both checks on both dates.");
  expect(security).toContain("Allowed without a heartbeat, to one merchant");
  expect(faq).toContain("The agent can still pay its merchant within the daily limit.");
});

test("the landing signal runs only when motion is allowed", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto(site);
  const signal = page.locator(".noha canvas.sig");
  /** Whether the hero's own drawing changes within half a second. */
  const runs = () =>
    signal.evaluate(async (canvas: HTMLCanvasElement) => {
      const before = canvas.toDataURL();
      await new Promise((done) => setTimeout(done, 500));
      return canvas.toDataURL() !== before;
    });
  const trace = page.locator(".field .trace__svg").first();
  const animation = () => trace.evaluate((el) => getComputedStyle(el).animationName);
  await expect.poll(animation).toBe("site-trace-run");
  await expect.poll(runs).toBe(true);
  // The hero's brain pours into the field below it, which nobody sees before that.
  const field = page.locator(".field");
  await expect(field).toHaveCSS("opacity", "0");
  await page.mouse.move(400, 300);
  await page.mouse.wheel(0, page.viewportSize()?.height ?? 0);
  await expect(field).toHaveCSS("opacity", "1");
  expect((await signal.boundingBox())?.y).toBe(0);
  await page.mouse.wheel(0, -(page.viewportSize()?.height ?? 0));
  await expect(field).toHaveCSS("opacity", "0");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect.poll(animation).toBe("none");
  await expect.poll(runs).toBe(false);
  await page.reload();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("The signal is the key.");
  await expect.poll(runs).toBe(false);
  await expect(page.locator(".field__still")).toHaveCSS("opacity", "1");
  await expect(page.locator(".field canvas")).toHaveCount(0);
});

test("the ear beat follows Read as a stage and presents the patent as an application", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(site);
  // A stage of its own between Read and Unlock: the field's traces curl into the ear.
  expect(
    await page.locator("[data-stage]").evaluateAll((beats) => beats.map((beat) => beat.className)),
  ).toEqual([
    "beat beat--read",
    "beat beat--ear",
    "beat beat--unlock",
    "beat beat--sign",
    "beat beat--settle",
  ]);
  const ear = page.locator(".beat--ear");
  await expect(ear.getByRole("heading", { level: 3 })).toHaveText("EEG is coming to the ear.");
  await expect(
    ear.getByRole("link", { name: /^Apple patent application US\s2023\/0225659\sA1$/ }),
  ).toHaveAttribute("href", "https://patents.google.com/patent/US20230225659A1/en");
  await expect(ear.locator(".beat__note")).toHaveText(
    "An application, not a shipped product. Noha has no partnership with Apple and has not been tested with ear-worn sensors.",
  );
  await page.evaluate(() => document.fonts.ready);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

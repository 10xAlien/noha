/** The built wallet under its production headers, over an in-memory testnet. Nothing here reaches a network. */
import { readFile } from "node:fs/promises";
import { extname, join } from "node:path";
import type { Page } from "@playwright/test";
import type { FakeTestnet } from "./fake-testnet";

export const origin = "https://wallet.test";
const types: Record<string, string> = {
  ".css": "text/css",
  ".html": "text/html",
  ".js": "text/javascript",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".txt": "text/plain",
  ".wasm": "application/wasm",
  ".woff2": "font/woff2",
};

/** Shorten every pause in the page. Retries, polls and choreographies keep their order without the real waiting. */
export const hurry = (page: Page) =>
  page.addInitScript(() => {
    const wait = window.setTimeout.bind(window);
    window.setTimeout = ((done: () => void, ms = 0) => wait(done, ms / 20)) as typeof setTimeout;
  });

/** Words that lie on other words, on a button, on the big number or on the QR code. */
export const touching = (page: Page) =>
  page.evaluate(() => {
    type Range = [from: number, to: number];
    const boxes: { el: Element; name: string; x: Range; y: Range }[] = [];
    /** Keeps what the lists around it do not cut off. */
    function add(el: Element, name: string, x: Range, y: Range, around: Element | null) {
      for (let box = around; box; box = box.parentElement) {
        if (getComputedStyle(box).overflowY === "visible") continue;
        const { left, right, top, bottom } = box.getBoundingClientRect();
        x = [Math.max(x[0], left), Math.min(x[1], right)];
        y = [Math.max(y[0], top), Math.min(y[1], bottom)];
      }
      if (x[1] - x[0] > 2 && y[1] - y[0] > 2) boxes.push({ el, name, x, y });
    }
    const seen = (el: Element) =>
      el.checkVisibility({ visibilityProperty: true, opacityProperty: true }) &&
      !el.closest(".out");

    // The Transparency page covers everything else.
    const root = document.querySelector(".noha .real") ?? document.querySelector(".noha");
    if (!root) return ["Nothing is on the page"];
    const texts = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node = texts.nextNode(); node; node = texts.nextNode()) {
      const el = node.parentElement;
      const text = node.textContent?.trim();
      if (!el || !text || !seen(el) || el.closest(".num")) continue;
      const { color, fontSize } = getComputedStyle(el);
      if (color.endsWith(", 0)")) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      for (const { left, right, top, bottom } of range.getClientRects()) {
        // Lines are taller than their letters, which reach from the capitals to the tails of g and y.
        // Only the headline is set tighter than that, on purpose.
        const tail = el.closest(".hero, .h-key") ? 0.36 : 0.56;
        const middle = (top + bottom) / 2;
        const size = Number.parseFloat(fontSize);
        const ink: Range = [middle - size * 0.36, middle + size * tail];
        add(el, text.slice(0, 30), [left, right], ink, el);
      }
    }
    for (const el of root.querySelectorAll(".num, .tile, button, a")) {
      const { borderTopWidth, backgroundColor } = getComputedStyle(el);
      const drawn = borderTopWidth !== "0px" || backgroundColor !== "rgba(0, 0, 0, 0)";
      if (!seen(el) || !(drawn || el.matches(".num"))) continue;
      const { left, right, top, bottom, height } = el.getBoundingClientRect();
      const air = el.matches(".num") ? height * 0.22 : 0;
      add(el, `<${el.className}>`, [left, right], [top + air, bottom - air], el.parentElement);
    }
    const meet = (a: Range, b: Range) => a[0] < b[1] - 1.5 && b[0] < a[1] - 1.5;
    return boxes.flatMap((a, i) =>
      boxes
        .slice(i + 1)
        .filter((b) => !a.el.contains(b.el) && !b.el.contains(a.el))
        .filter((b) => meet(a.x, b.x) && meet(a.y, b.y))
        .map((b) => `${a.name} on ${b.name}`),
    );
  });

/** Answer every request of this page. Returns the errors, policy violations and missing files it meets from now on. */
export async function serveWallet(page: Page, chain: FakeTestnet): Promise<string[]> {
  const problems: string[] = [];
  page.on("pageerror", (error) => problems.push(error.message));
  page.on("console", (message) => {
    const text = message.text();
    // The browser reports every refused request itself. Some tests refuse them on purpose.
    if (message.type() === "error" && !text.startsWith("Failed to load resource"))
      problems.push(text);
  });
  const { headers } = JSON.parse(await readFile("vercel.json", "utf8"));
  const policy = Object.fromEntries(
    headers[0].headers.map(({ key, value }: { key: string; value: string }) => [key, value]),
  );
  await page.route(`${origin}/**`, async (route) => {
    const { pathname } = new URL(route.request().url());
    const path = join("dist/wallet", pathname, extname(pathname) ? "" : "index.html");
    const body = await readFile(path).catch(() => undefined);
    if (!body) problems.push(`Missing file ${pathname}`);
    await route.fulfill({
      status: body ? 200 : 404,
      body: body ?? "",
      headers: { ...policy, "Content-Type": types[extname(path)] ?? "application/octet-stream" },
    });
  });
  await page.route(/^https:\/\/[a-z-]+\.stellar\.org\//, async (route) => {
    const request = route.request();
    const body = request.postData() ?? undefined;
    const response = await chain
      .fetch(request.url(), { method: request.method(), body })
      .catch(() => undefined);
    if (!response) return route.abort();
    await route.fulfill({
      status: response.status,
      body: await response.text(),
      headers: { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json" },
    });
  });
  return problems;
}

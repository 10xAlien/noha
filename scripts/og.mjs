/** Draw the website's 1,200 × 630 share cards into packages/ui/brand. */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium } from "@playwright/test";
import { pages, siteUrl } from "../apps/web/src/app/site/meta.ts";
import { heroTraces, palette, posterArt } from "../apps/web/src/app/site/mind.ts";

const fonts = resolve("apps/web/node_modules/@fontsource-variable");
const font = (family, file, weight) =>
  `@font-face{font-family:${family};font-weight:${weight};src:url(data:font/woff2;base64,${readFileSync(
    `${fonts}/${file}`,
  ).toString("base64")}) format("woff2")}`;
const host = new URL(siteUrl).host;
const traces = heroTraces();
const art = posterArt();
const ink = "rgb(217 212 204)";

const style = `
${font("Display", "readex-pro/files/readex-pro-latin-full-normal.woff2", "160 700")}
${font("Text", "geist/files/geist-latin-wght-normal.woff2", "100 900")}
${font("Mono", "geist-mono/files/geist-mono-latin-wght-normal.woff2", "100 900")}
*{margin:0;box-sizing:border-box}
body{width:1200px;height:630px;overflow:hidden;background:${palette.night};color:${palette.paper};font-family:Text;-webkit-font-smoothing:antialiased}
.card{position:relative;width:1200px;height:630px;overflow:hidden}
.top,.foot{position:absolute;z-index:5;left:64px;right:64px;display:flex;align-items:center;justify-content:space-between}
.top{top:52px}
.foot{bottom:50px;font:500 15px/1 Mono;letter-spacing:.08em;text-transform:uppercase;color:rgb(242 237 228 / .62)}
.wordmark{display:flex;align-items:center;gap:13px;font:600 31px/1 Display;font-variation-settings:"HEXP" 36;letter-spacing:-.015em}
.mark{width:42px;height:42px}
.mark circle{fill:${palette.paper}}
.mark path{fill:none;stroke:${palette.night};stroke-width:2.2;stroke-linecap:round}
.status{display:flex;align-items:center;gap:11px;padding:11px 17px;border:1px solid rgb(242 237 228 / .16);border-radius:999px;font:500 14px/1 Mono;letter-spacing:.09em;text-transform:uppercase;color:rgb(242 237 228 / .76)}
.dot{width:8px;height:8px;border-radius:50%;background:${palette.volt};box-shadow:0 0 0 4px rgb(91 110 255 / .24)}
.trace{position:absolute;left:0;width:1200px;overflow:visible}
.casing{fill:none;stroke:${palette.night};stroke-width:4px}
.line{fill:none;stroke:rgb(242 237 228 / .34);stroke-width:1.2px}
.event{fill:none;stroke:${palette.volt};stroke-width:2.2px;stroke-linecap:round}
.label{position:absolute;z-index:3;left:22px;padding:3px 6px;border-radius:4px;background:${palette.night};font:500 11px/1 Mono;letter-spacing:.06em;color:rgb(242 237 228 / .62)}
.poster{position:absolute;z-index:3;left:50%;top:50%;width:680px;height:680px;translate:-50% -50%}
.the,.signal,.key{position:absolute;font-family:Display;font-weight:400}
.the{z-index:4;left:68px;top:150px;font-size:46px;font-weight:300;font-variation-settings:"HEXP" 70;letter-spacing:.01em;color:rgb(242 237 228 / .74);text-shadow:0 0 3px ${palette.night},0 0 12px ${palette.night}}
.signal{z-index:1;left:58px;top:206px;font-size:182px;font-weight:520;font-variation-settings:"HEXP" 100;line-height:.82;letter-spacing:-.012em;text-transform:uppercase;white-space:nowrap}
.key{z-index:4;right:64px;top:378px;font-size:92px;font-variation-settings:"HEXP" 24;line-height:.95;letter-spacing:-.03em}
.kicker{position:absolute;left:64px;top:170px;display:flex;align-items:center;gap:12px;font:500 16px/1 Mono;letter-spacing:.09em;text-transform:uppercase;color:#8d99ff}
.title{position:absolute;left:60px;right:64px;top:214px;font:400 108px/.92 Display;font-variation-settings:"HEXP" 60;letter-spacing:-.04em;white-space:nowrap}
.title span{display:block}
.title span+span{padding-left:.66em}
`;

const mark = `<svg class="mark" viewBox="0 0 32 32"><circle cx="16" cy="16" r="15"/><path d="M7 16C10 16 10 10 13 10C16 10 16 22 19 22C22 22 22 13 25 13"/></svg>`;
const top = `<div class="top"><div class="wordmark">${mark}noha</div><div class="status"><i class="dot"></i>Testnet</div></div>`;
// One period of a channel, 1,200 units wide, at the given height and position.
const trace = ({ name, line, events }, y, height) =>
  `<span class="label" style="top:${y + height / 2 - 9}px">${name}</span><svg class="trace" style="top:${y}px;height:${height}px" viewBox="0 0 1200 100" preserveAspectRatio="none"><path class="casing" vector-effect="non-scaling-stroke" d="${line}"/><path class="line" vector-effect="non-scaling-stroke" d="${line}"/><path class="event" vector-effect="non-scaling-stroke" d="${events}"/></svg>`;
const poster = `<svg class="poster" viewBox="-500 -500 1000 1000"><defs><filter id="body" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="9"/></filter></defs><path d="${art.body}" filter="url(#body)" opacity=".8" fill="none" stroke="${palette.night}" stroke-width="${art.bodyWidth}" stroke-linecap="round"/><g fill="none" stroke-linecap="round">${art.layers
  .map(
    ({ d, accent, opacity, width }) =>
      `<path d="${d}" stroke="${accent ? palette.volt : ink}" stroke-opacity="${opacity}" stroke-width="${width}"/>`,
  )
  .join("")}</g></svg>`;

function card(key) {
  const page = pages[key];
  const foot = `<div class="foot"><span>${host}</span><span>Stellar testnet · unaudited</span></div>`;
  if (key === "home")
    return `<div class="card">${top}<span class="the">The</span><span class="signal">Signal</span><div style="position:absolute;inset:0;z-index:2">${traces.map((t, i) => trace(t, 236 + i * 38, 38)).join("")}</div>${poster}<span class="key">is the key.</span>${foot}</div>`;
  return `<div class="card">${top}<p class="kicker"><i class="dot"></i>${page.label}</p><h1 class="title">${page.headline.map((line) => `<span>${line}</span>`).join("")}</h1><div style="position:absolute;inset:0;z-index:2">${trace(traces[page.channel], 452, 76)}</div>${foot}</div>`;
}

const browser = await chromium.launch({ channel: process.env.NOHA_BROWSER || undefined });
const tab = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
for (const key of Object.keys(pages)) {
  await tab.setContent(`<!doctype html><style>${style}</style>${card(key)}`);
  await tab.evaluate(async () => {
    await document.fonts.ready;
    // Long headlines shrink until both lines fit the card.
    const title = document.querySelector(".title");
    if (title)
      for (let size = 108; title.scrollWidth > title.clientWidth && size > 60; size -= 2)
        title.style.fontSize = `${size}px`;
  });
  const file = `packages/ui/brand/${key === "home" ? "og" : `og-${key}`}.png`;
  await tab.screenshot({ path: file });
  console.log(file);
}
await browser.close();

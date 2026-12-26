/** Rebuild the static landing site and isolated, recorded signal viewer. */
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import {
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { join, resolve } from "node:path";

const wallet = process.argv.includes("--wallet");
const web = resolve("apps/web");
const cache = join(web, ".cache");
mkdirSync(cache, { recursive: true });
const stage = mkdtempSync(join(cache, "site-"));
for (const name of [
  ...(wallet ? ["public/evidence/replay-v1.json", "src/lib/browser"] : []),
  "package.json",
  "tsconfig.json",
  "public/ui/signing.svg",
  "public/story",
  "src/app/site",
  "src/app/demo",
  "src/app/layout.tsx",
  "src/app/not-found.tsx",
  "src/components/ui.tsx",
  "src/styles/ui.css",
  "src/noha",
  "src/lib/amount.ts",
  "src/lib/app.ts",
  "src/lib/contours.ts",
  "src/lib/engine.ts",
  "src/lib/loopback.ts",
])
  cpSync(join(web, name), join(stage, name), {
    recursive: true,
    dereference: true,
    filter: (file) => !file.endsWith(".test.ts"),
  });
// Some deployment clients omit symlink targets, so copy the canonical files directly.
for (const directory of ["brand", "icons"])
  cpSync(join("packages/ui", directory), join(stage, "public/ui", directory), { recursive: true });
if (wallet) {
  cpSync("ml/metrics/muse-v4.2.json", join(stage, "public/evidence/muse-v4.2.json"));
  for (const contract of ["noha_guarded", "mldsa_verifier"]) {
    const path = `${contract}.wasm`;
    cpSync(join("contracts/release", path), join(stage, "public/wasm", path));
  }
}
// Keep the export self-contained and free of private engine code.
const pages = join(stage, "src/app/site/pages.tsx");
cpSync("ml/metrics/muse-v6.json", join(stage, "src/app/site/muse-v6.json"));
writeFileSync(
  pages,
  readFileSync(pages, "utf8").replace("../../../../../ml/metrics/muse-v6.json", "./muse-v6.json"),
);
const layout = join(stage, "src/app/layout.tsx");
writeFileSync(
  layout,
  readFileSync(layout, "utf8").replace(
    "../../../../packages/ui/tokens.css",
    "../styles/tokens.css",
  ),
);
cpSync("packages/ui/tokens.css", join(stage, "src/styles/tokens.css"));
// The layout's shell draws the browser wallet, so the wallet's own page is empty.
writeFileSync(
  join(stage, "src/app/page.tsx"),
  wallet
    ? 'export const metadata = {title: "Noha · Wallet"};\nexport default function Page() {\n  return null;\n}\n'
    : 'export {default, metadata} from "./site/page";\n',
);
if (wallet)
  writeFileSync(
    join(stage, "src/noha/source.ts"),
    'import {BrowserWallet} from "@/lib/browser/wallet";\nexport const wallet = new BrowserWallet();\n',
  );
writeFileSync(
  join(stage, "next.config.mjs"),
  'export default {output:"export",trailingSlash:true,images:{unoptimized:true}};\n',
);
execFileSync(join(web, "node_modules/.bin/next"), ["build"], {
  cwd: stage,
  stdio: "inherit",
  env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1", NEXT_PUBLIC_NOHA_SITE: wallet ? "0" : "1" },
});
const output = join(stage, "out");
for (const filename of [
  "index.html",
  "demo/index.html",
  "site/index.html",
  "site/research/index.html",
]) {
  if (!existsSync(join(output, filename))) throw Error(`Missing ${filename}`);
}
for (const filename of readdirSync(output, { recursive: true })) {
  if (!/\.(js|html|txt|json)$/.test(filename)) continue;
  const data = readFileSync(join(output, filename), "utf8");
  if (/127\.0\.0\.1:8787|\/vault\/|localhost:8787|\bS[A-Z2-7]{55}\b/.test(data))
    throw Error(`Local engine reference in ${filename}`);
}
// Static exports contain inline Next bootstrap data. Serve it as same-origin
// scripts in document order to keep script-src strict without a nonce server.
if (wallet) {
  for (const file of readdirSync(output, { recursive: true })) {
    if (!file.endsWith(".html")) continue;
    const path = join(output, file);
    const html = readFileSync(path, "utf8").replace(
      /<script((?: id="_R_")?)>([\s\S]*?)<\/script>/g,
      (_, attrs, code) => {
        const name = `bootstrap-${createHash("sha256").update(code).digest("hex")}.js`;
        writeFileSync(join(output, name), code);
        return `<script${attrs} src="/${name}"></script>`;
      },
    );
    if (/<script(?![^>]*\bsrc=)/.test(html)) throw Error(`Unexpected inline script in ${file}`);
    writeFileSync(path, html);
  }
}
const publish = resolve(wallet ? "dist/wallet" : "dist/site");
rmSync(publish, { recursive: true, force: true });
cpSync(output, publish, { recursive: true });
rmSync(stage, { recursive: true, force: true });
console.log("Static output", publish);

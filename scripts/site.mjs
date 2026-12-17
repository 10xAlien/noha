/** Rebuild the static landing site and isolated, recorded signal viewer. */
import { execFileSync } from "node:child_process";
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

const web = resolve("apps/web");
const cache = join(web, ".cache");
mkdirSync(cache, { recursive: true });
const stage = mkdtempSync(join(cache, "site-"));
for (const name of [
  "package.json",
  "tsconfig.json",
  "public/ui",
  "public/story",
  "src/app/site",
  "src/app/demo",
  "src/app/layout.tsx",
  "src/app/not-found.tsx",
  "src/components/ui.tsx",
  "src/styles/ui.css",
  "src/lib/app.ts",
  "src/lib/contours.ts",
  "src/lib/engine.ts",
  "src/lib/loopback.ts",
])
  cpSync(join(web, name), join(stage, name), { recursive: true, dereference: true });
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
writeFileSync(join(stage, "src/app/page.tsx"), 'export {default, metadata} from "./site/page";\n');
writeFileSync(
  join(stage, "next.config.mjs"),
  'export default {output:"export",trailingSlash:true,images:{unoptimized:true}};\n',
);
execFileSync(join(web, "node_modules/.bin/next"), ["build"], {
  cwd: stage,
  stdio: "inherit",
  env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1", NEXT_PUBLIC_NOHA_SITE: "1" },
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
const publish = resolve("dist/site");
rmSync(publish, { recursive: true, force: true });
cpSync(output, publish, { recursive: true });
rmSync(stage, { recursive: true, force: true });
console.log("Static output", publish);

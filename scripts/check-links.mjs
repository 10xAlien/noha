// Check that the links judges see in the README and browser stay in sync.
// Forward --external and --localhost options to the repository-wide Markdown audit.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { pitchDeck } from "../apps/web/src/app/site/links.ts";

const root = fileURLToPath(new URL("../", import.meta.url));
const readme = readFileSync(new URL("../README.md", import.meta.url), "utf8");
const badges = [
  ...readme.matchAll(
    /<a href="([^"]+)"><img alt="([^"]+)" src="(https:\/\/img\.shields\.io\/badge\/[^"]+)">/g,
  ),
];
assert.equal(badges.length, 4, "Expected four judge badges");
for (const [, , name, src] of badges) {
  const url = new URL(src.replaceAll("&amp;", "&"));
  assert.equal(url.searchParams.get("style"), "for-the-badge", name);
}
const [live, deck, video, local] = badges.map(([, link]) => link.replaceAll("&amp;", "&"));
assert.match(live, /^https:\/\//);
assert.ok(readme.includes(`BASE_URL=${live} make test-journey`), "Check the production test URL");
assert.equal(deck, pitchDeck, "Pitch deck links differ");
// The website no longer links the demo video, so the badge opens the README notice.
assert.equal(video, "#demo-video", "Demo video badge should open the README notice");
assert.equal(local, "#quick-start");
console.log("README badges and app destinations agree.");
const python = existsSync(new URL("../.venv/bin/python", import.meta.url))
  ? ".venv/bin/python"
  : "python3";
const result = spawnSync(python, ["scripts/check_links.py", ...process.argv.slice(2)], {
  cwd: root,
  stdio: "inherit",
});
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;

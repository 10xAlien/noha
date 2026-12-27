// Check that the links judges see in the README and browser stay in sync.
// Forward --external and --localhost options to the repository-wide Markdown audit.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { pitchDeck } from "../apps/web/src/app/site/links.ts";

const root = fileURLToPath(new URL("../", import.meta.url));
const readme = readFileSync(new URL("../README.md", import.meta.url), "utf8");
// Images live in the repository, so the README never waits for a badge service.
assert.doesNotMatch(readme, /<img[^>]+src="https?:/, "Keep README images in docs/assets");
const [live, deck, video, local] = ["Live app", "Pitch deck", "Demo video", "Run locally"].map(
  (name) => {
    const badge = readme.match(new RegExp(`<a href="([^"]+)"><img alt="${name}" src="([^"]+)">`));
    assert.ok(badge, `${name} badge is missing`);
    assert.ok(existsSync(new URL(`../${badge[2]}`, import.meta.url)), `${name} badge has no image`);
    return badge[1].replaceAll("&amp;", "&");
  },
);
assert.match(live, /^https:\/\//);
assert.ok(readme.includes(`BASE_URL=${live} make test-journey`), "Check the production test URL");
assert.equal(deck, pitchDeck, "Pitch deck links differ");
// One YouTube video is both the trailer and the demo video. The website links neither.
const trailer = readme.match(/<a href="([^"]+)"><img alt="Trailer[^"]*"/)?.[1];
assert.match(video, /^https:\/\/youtu\.be\/[\w-]{11}$/, "Demo video badge should open YouTube");
assert.equal(trailer, video, "Trailer and demo video links differ");
assert.ok(readme.includes(`[Watch on YouTube](${video})`), "Check the Demo video section");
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

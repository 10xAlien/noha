import { expect, test } from "vitest";
import { edges, type PoseContext, poseFor, type Screen } from "./poses";

const at = (w: number, h: number, more: Partial<PoseContext> = {}): PoseContext => ({
  w,
  h,
  allowance: 2,
  agentLeft: 2,
  revoked: false,
  beating: false,
  scrolled: 0,
  dock: null,
  words: h,
  ...more,
});

/** How tall the words of sign-in are: Create a wallet, Restore a wallet, and Restore on two lines. */
const TALL = [350, 370, 410, 430, 510];

test("the recording comes in from the left edge at every common size", () => {
  for (const [w, h] of [
    [1920, 1080],
    [1728, 1117],
    [1536, 864],
    [1512, 982],
    [1440, 900],
    [1366, 768],
    [1280, 800],
    [1280, 720],
    [1024, 768],
    [768, 1024],
    [390, 844],
  ] as const)
    for (const screen of ["enroll", "restore"] as const) {
      const words = h - (screen === "enroll" ? 370 : w >= 1600 ? 510 : 430);
      const pose = poseFor(screen, at(w, h, { words }));
      expect(pose, `${screen} at ${w} × ${h}`).toMatchObject({ tx0: 0, tl: 1, labels: 1 });
    }
});

test("the recording never crosses the words, and the brain stays clear of the pills and the margin", () => {
  for (let w = 1080; w <= 3840; w += 60)
    for (let h = 500; h <= 2160; h += 20)
      for (const tall of TALL) {
        const words = h - tall;
        const { cx = 0, cy = 0, r = 0, tx0 = 0, tl } = poseFor("enroll", at(w, h, { words }));
        const where = `${w} × ${h} with ${tall} pixels of words`;
        expect(cy - r * 0.72, where).toBeGreaterThan(62);
        expect(cx + r * 1.07, where).toBeLessThanOrEqual(w - edges(w).fl + 0.001);
        // The lowest trace, with its swing, ends above the words. Where they leave no room it starts beside them.
        if (tx0 === 0) expect(cy + r * 0.373 + 28, where).toBeLessThanOrEqual(words + 0.001);
        else if (tl) expect(tx0 * w, where).toBeGreaterThanOrEqual(edges(w).fl + 576);
      }
});

test("only the landing page pours its brain away", () => {
  const screens: Screen[] = [
    "landing",
    "open",
    "enroll",
    "restore",
    "unlock",
    "create",
    "wallet",
    "send",
    "review",
    "sent",
    "receive",
    "history",
    "security",
    "agent",
    "lab",
    "transparency",
  ];
  for (const screen of screens)
    expect(poseFor(screen, at(1440, 900, { scrolled: 0.4 })).pour, screen).toBe(
      screen === "landing" ? 0.4 : 0,
    );
});

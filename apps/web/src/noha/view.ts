/* What the components read: which screens are mounted, and which way each one is being swept. */
import type { KeyboardEvent } from "react";
import type { Director, UiState } from "./director";
import type { Screen } from "./poses";

export interface Part {
  d: Director;
  s: UiState;
}

/** The addresses around the wallet. In a build without a wallet every button on the landing page is one of them. */
export interface Links {
  home: string;
  how: string;
  security: string;
  flow: string;
  start: string;
  /** what the button that leads to `start` says, and on phones */
  label: string;
  short: string;
  lede: string;
}

/** A screen is on the page while it is current, and while it is being swept away. */
export const shown = (s: UiState, screen: Screen) => s.screen === screen || s.prev === screen;

/** 'in' while a screen is written, 'out' while it is erased, '' at rest. */
export const sweep = (s: UiState, screen: Screen) => {
  if (!s.prev) return "";
  if (s.screen === screen) return "in";
  return s.prev === screen ? "out" : "";
};

/** The same for something shared by several screens: it only sweeps when the group is entered or left. */
export function group(s: UiState, has: (screen: Screen | "") => boolean) {
  const now = has(s.screen);
  const before = has(s.prev);
  return { on: now || before, cls: !s.prev || now === before ? "" : now ? "in" : "out" };
}

/** Why this address cannot open a wallet, or ''. */
export const dead = (s: UiState) => s.stopped || s.data.fatal;

/** True while the one button is showing progress and nothing else should be pressed. */
export const locked = (s: UiState) =>
  s.screen === "open" ? !dead(s) : !!s.busy && s.busy !== "renew" && s.busy !== "fund";

/** Enter in a field. Holding it down counts once. */
export const enter = (act: () => unknown) => (event: KeyboardEvent) => {
  if (event.key !== "Enter" || event.nativeEvent.isComposing) return;
  event.preventDefault();
  if (!event.repeat) void act();
};

export const cx = (...names: (string | false | undefined)[]) => names.filter(Boolean).join(" ");

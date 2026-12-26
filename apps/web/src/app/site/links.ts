export const hosted = process.env.NEXT_PUBLIC_NOHA_SITE === "1";
// The hosted static site links to the demo; the wallet build opens the wallet itself.
export const startLabel = hosted ? "Try the demo" : "Get started";
/** noha.network sends its bare root to the website, so links into the app always name a view.
 * The console opens `console` by default, and the browser wallet falls back to its own home. */
export function consoleLink(view?: string) {
  return hosted ? `/demo/${view ? `?view=${view}` : ""}` : `/?view=${view ?? "console"}`;
}

export const pitchDeck =
  "https://www.figma.com/deck/bDO2iofSGTORwdUjRqRVZ6/Noha?node-id=5-1345&t=31hxxnA2l7opsPxr-1";

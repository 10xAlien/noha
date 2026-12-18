export const hosted = process.env.NEXT_PUBLIC_NOHA_SITE === "1";
export function consoleLink(view?: string) {
  return (hosted ? "/demo/" : "/") + (view ? `?view=${view}` : "");
}

export const pitchDeck =
  "https://www.figma.com/deck/bDO2iofSGTORwdUjRqRVZ6/Noha?node-id=5-1345&t=31hxxnA2l7opsPxr-1";
export const demoVideo: string = "#demo-video";

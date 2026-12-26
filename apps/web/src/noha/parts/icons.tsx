/* Every icon is made of the two things the product is made of: a ring and a line. */
import type { ReactNode } from "react";

export type Place =
  "wallet" | "receive" | "send" | "history" | "security" | "agent" | "lab" | "transparency";

const ICONS: Record<Place, ReactNode> = {
  wallet: (
    <>
      <circle cx="10" cy="10" r="8" />
      <circle cx="10" cy="10" r="3.4" />
    </>
  ),
  receive: (
    <>
      <circle cx="6.6" cy="10" r="4.6" />
      <path d="M18.5 10h-4.6M16.3 7.6L13.9 10l2.4 2.4" />
    </>
  ),
  send: (
    <>
      <circle cx="6.6" cy="10" r="4.6" />
      <path d="M13.4 10h5.1M16.1 7.6L18.5 10l-2.4 2.4" />
    </>
  ),
  history: <path d="M1.5 11.5h4.3L8 5l3.4 10.5 2.1-4h5" />,
  security: (
    <>
      <circle cx="10" cy="10" r="8" />
      <path d="M6.5 10.3l2.4 2.4 4.7-5.2" />
    </>
  ),
  agent: (
    <>
      <path d="M18 10a8 8 0 1 1-8-8" strokeOpacity=".55" />
      <path d="M10 2a8 8 0 0 1 8 8" strokeWidth="2.4" />
    </>
  ),
  lab: (
    <>
      <circle cx="8.2" cy="10" r="6.4" />
      <circle cx="11.8" cy="10" r="6.4" strokeDasharray="2.3 2.4" />
    </>
  ),
  transparency: (
    <>
      <circle cx="10" cy="10" r="8" />
      <path d="M10 2a8 8 0 0 1 0 16z" fill="currentColor" stroke="none" />
    </>
  ),
};

export const PlaceIcon = ({ of }: { of: Place }) => (
  <svg viewBox="0 0 20 20" aria-hidden="true">
    {ICONS[of]}
  </svg>
);

const thin = {
  fill: "none",
  stroke: "currentColor",
  strokeLinecap: "round",
  strokeLinejoin: "round",
} as const;

export const Arrow = () => (
  <svg className="arr" viewBox="0 0 17 17" strokeWidth="1.5" aria-hidden="true" {...thin}>
    <path d="M2 8.5h12.5M10 4l4.5 4.5L10 13" />
  </svg>
);
export const Out = () => (
  <svg viewBox="0 0 13 13" strokeWidth="1.3" aria-hidden="true" {...thin}>
    <path d="M2.5 10.5l8-8M4 2.5h6.5v6.5" />
  </svg>
);
export const Refresh = () => (
  <svg viewBox="0 0 13 13" strokeWidth="1.3" aria-hidden="true" {...thin}>
    <path d="M11.4 6.5a4.9 4.9 0 1 1-1.5-3.5M11.4 1v2.6H8.8" />
  </svg>
);
export const Copy = () => (
  <svg viewBox="0 0 17 17" fill="none" stroke="currentColor" strokeWidth="1.3" aria-hidden="true">
    <rect x="5.6" y="5.6" width="9" height="9" rx="2.4" />
    <path d="M11.4 5.6V4.4a2 2 0 0 0-2-2h-5a2 2 0 0 0-2 2v5a2 2 0 0 0 2 2h1.2" />
  </svg>
);
/** The one progress sign in the product: a recording running through a button. */
export const Eeg = () => (
  <svg className="eeg" viewBox="0 0 74 22" aria-hidden="true">
    <path
      pathLength={1}
      d="M1 12L10 12C14 12 14 7 18 8C22 9 22 14 26 12L33 12L36 3L41 20L45 10L49 12C54 12 54 8 58 9C62 10 63 13 66 12L73 12"
    />
  </svg>
);
export const Mark = () => (
  <svg viewBox="-15 -15 30 30" aria-hidden="true">
    <circle r="15" fill="#f2ede4" />
    <path
      d="M-8.9 .1C-7.4-.6-6.9-2.4-5.8-4.4C-4.6-6.6-2.4-6.8-1.6-4.3C-.8-1.7 .5 2.6 1.6 4.7C2.7 6.6 4.7 6 5.5 3.6C6.4 .9 7-2.3 9-3.2"
      fill="none"
      stroke="#0b0a09"
      strokeWidth="2"
      strokeLinecap="round"
    />
  </svg>
);

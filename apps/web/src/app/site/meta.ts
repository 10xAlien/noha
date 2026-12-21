import type { Metadata } from "next";

// Titles, descriptions and share cards for the website. Each page has its own 1,200 × 630
// card in packages/ui/brand, drawn by scripts/og.mjs from these lines. Each page's head and
// card carry the same EEG channel. This file has no runtime imports, so that script can read
// it directly.

/** The address in shared links and canonical URLs. The cards print its host, so redraw them
 * with scripts/og.mjs after a change. */
export const siteUrl = "https://noha.network";

export const pages = {
  home: {
    path: "/site",
    label: "Home",
    title: "Noha · The signal is the key.",
    headline: ["The signal", "is the key."],
    description:
      "Noha is a Stellar testnet wallet you unlock with your brain signal. Try it with public EEG recordings, no headset needed.",
  },
  "how-it-works": {
    path: "/site/how-it-works",
    channel: 0,
    label: "How it works",
    title: "Noha · How it works",
    headline: ["From a brain signal", "to a signed payment."],
    description:
      "Follow two public visits from enrollment to a verified Stellar testnet payment. Matching and signing run in your browser.",
  },
  security: {
    path: "/site/security",
    channel: 1,
    label: "Security",
    title: "Noha · Security",
    headline: ["Built to", "fail safe."],
    description:
      "Noha checks your signal locally and enforces payment rules on Stellar testnet. The software is unaudited.",
  },
  research: {
    path: "/site/research",
    channel: 2,
    label: "Research",
    title: "Noha · Research",
    headline: ["A month later,", "who got in?"],
    description:
      "We tested who could unlock Noha on a return visit using public EEG recordings from 16 people.",
  },
  developers: {
    path: "/site/developers",
    channel: 3,
    label: "Developers",
    title: "Noha · Developers",
    headline: ["Run it on", "your machine."],
    description:
      "Run the wallet locally with Docker. Try public recordings, synthetic controls or the separate Muse S Athena trial over LSL.",
  },
  about: {
    path: "/site/about",
    channel: 0,
    label: "About",
    title: "Noha · About",
    headline: ["A wallet", "that needs you."],
    description: "We started with one question. What if a payment needed you, present, right now?",
  },
  faq: {
    path: "/site/faq",
    channel: 1,
    label: "FAQ",
    title: "Noha · FAQ",
    headline: ["Questions,", "answered."],
    description: "Short answers, with the evidence one click away.",
  },
} as const;
export type PageKey = keyof typeof pages;

function card(key: PageKey) {
  const { label, headline } = pages[key];
  return {
    url: key === "home" ? "/ui/brand/og.png" : `/ui/brand/og-${key}.png`,
    width: 1200,
    height: 630,
    type: "image/png",
    alt:
      key === "home"
        ? "Noha: a mind drawn in particles over the line The signal is the key."
        : `Noha ${label}: ${headline.join(" ")}`,
  };
}

/** Share tags for the routes outside the website: the wallet at / and the console at /demo.
 * They show the home card and line, and leave the app's own page title as it is. */
export function appShareMetadata(): Metadata {
  const { title, description } = pages.home;
  const image = card("home");
  return {
    metadataBase: new URL(siteUrl),
    openGraph: {
      type: "website",
      siteName: "Noha",
      locale: "en_US",
      title,
      description,
      images: [image],
    },
    twitter: { card: "summary_large_image", title, description, images: [image] },
  };
}

export function pageMetadata(key: PageKey): Metadata {
  const { path, title, description } = pages[key];
  const image = card(key);
  return {
    // Share cards and canonical links need absolute URLs, also in the self-hosted export.
    metadataBase: new URL(siteUrl),
    title,
    description,
    alternates: { canonical: path },
    openGraph: {
      type: "website",
      siteName: "Noha",
      locale: "en_US",
      url: path,
      title,
      description,
      images: [image],
    },
    twitter: { card: "summary_large_image", title, description, images: [image] },
  };
}

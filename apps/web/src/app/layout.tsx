import localFont from "next/font/local";
import type { ReactNode } from "react";
import "@fontsource-variable/geist";
import "@fontsource-variable/geist-mono";
import "@fontsource-variable/readex-pro";
import "../../../../packages/ui/tokens.css";
import "@/styles/ui.css";
import { Shell } from "@/noha/Shell";
import { appShareMetadata } from "./site/meta";

// The display faces of the website and the browser wallet.
const lexend = localFont({
  src: "../noha/fonts/lexend.woff2",
  variable: "--font-lexend",
  weight: "100 900",
});
const giga = localFont({
  src: "../noha/fonts/lexend-giga.woff2",
  variable: "--font-lexend-giga",
  weight: "100 900",
});

export const metadata = {
  // Website pages replace these share tags with their own.
  ...appShareMetadata(),
  icons: {
    icon: [
      { url: "/ui/brand/logo-mark.svg", type: "image/svg+xml" },
      { url: "/ui/brand/favicon-32.png", sizes: "32x32", type: "image/png" },
    ],
    apple: "/ui/brand/apple-touch-icon.png",
  },
  title: "Noha · Neural Console",
  description: "Explore EEG authentication and a Stellar testnet smart account.",
};
export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${lexend.variable} ${giga.variable}`}>
      <body>
        <Shell />
        {children}
      </body>
    </html>
  );
}

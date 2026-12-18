import type { ReactNode } from "react";
import "@fontsource-variable/geist";
import "@fontsource-variable/geist-mono";
import "@fontsource-variable/readex-pro";
import "../../../../packages/ui/tokens.css";
import "@/styles/ui.css";

export const metadata = {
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
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

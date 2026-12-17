import type { ReactNode } from "react";
import "@fontsource-variable/geist";
import "@fontsource-variable/geist-mono";
import "@fontsource-variable/readex-pro";
import "../../../../packages/ui/tokens.css";
import "@/styles/ui.css";

export const metadata = {
  icons: { icon: "/ui/brand/logo-mark.svg" },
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

import type { ReactNode } from "react";
import "./preview.css";

export const metadata = { title: "Noha · Engine monitor" };
export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

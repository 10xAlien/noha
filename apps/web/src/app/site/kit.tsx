import type { CSSProperties, ReactNode } from "react";
import { Logo } from "@/components/ui";
import { consoleLink, hosted } from "./links";

export const nav = {
  "how-it-works": "How it works",
  security: "Security",
  research: "Research",
  developers: "Developers",
  about: "About",
  faq: "FAQ",
} as const;
export type SitePage = keyof typeof nav;

// The hosted static site links to the demo; the wallet build opens the wallet itself.
export const startLabel = hosted ? "Try the demo" : "Get started";

export { Logo };
// The website's icons: Phosphor (MIT), drawn on a 256 grid and served from /ui/icons/site.
export function Icon({ name }: { name: string }) {
  return (
    <i
      aria-hidden
      className="noha-icon"
      style={{ "--asset": `url(/ui/icons/site/${name}.svg)` } as CSSProperties}
    />
  );
}
// The logo mark from packages/ui/brand, inline so it follows the theme.
export function Mark() {
  return (
    <svg className="mark" viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <circle cx="16" cy="16" r="15" />
      <path d="M7 16C10 16 10 10 13 10C16 10 16 22 19 22C22 22 22 13 25 13" />
    </svg>
  );
}
export function LinkButton({
  href,
  children,
  icon,
  primary = false,
}: {
  href: string;
  children: ReactNode;
  icon: string;
  primary?: boolean;
}) {
  // Arrows point onward, so they follow the label; other icons lead it.
  const onward = icon.startsWith("arrow") || icon.startsWith("caret");
  return (
    <a
      className={
        primary ? "button button--primary site-button primary" : "button button--ghost site-button"
      }
      href={href}
    >
      {!onward && <Icon name={icon} />}
      {children}
      {onward && <Icon name={icon} />}
    </a>
  );
}
export function Start({ primary = true }: { primary?: boolean }) {
  return (
    <LinkButton href={consoleLink("onboarding")} primary={primary} icon="arrow-right">
      {startLabel}
    </LinkButton>
  );
}
// The light body of a page, under its dark head.
export function PageBody({ children }: { children: ReactNode }) {
  return (
    <div className="page-body theme-light">
      <div className="wrap">{children}</div>
    </div>
  );
}
export function SectionHeader({
  eyebrow,
  title,
  children,
  center = false,
}: {
  eyebrow: string;
  title: ReactNode;
  children?: ReactNode;
  center?: boolean;
}) {
  return (
    <header className={center ? "site-heading center" : "site-heading"}>
      <p className="kicker mono">{eyebrow}</p>
      <h2>{title}</h2>
      {children && <p>{children}</p>}
    </header>
  );
}
export function Features({
  items,
}: {
  items: [icon: string, title: string, body: string, foot: ReactNode][];
}) {
  return (
    <ol className="site-features">
      {items.map(([icon, title, body, foot]) => (
        <li className="site-feature" key={title}>
          <Icon name={icon} />
          <h3>{title}</h3>
          <p>{body}</p>
          <small className="mono">{foot}</small>
        </li>
      ))}
    </ol>
  );
}
export function Notes({ children }: { children: ReactNode[] }) {
  return (
    <ul className="site-notes">
      {children.map((body, i) => (
        <li key={typeof body === "string" ? body : `note-${i}`}>{body}</li>
      ))}
    </ul>
  );
}
export function Rows({ items }: { items: [string, ReactNode][] }) {
  return (
    <dl className="site-rows">
      {items.map(([name, detail]) => (
        <div key={name}>
          <dt>{name}</dt>
          <dd>{detail}</dd>
        </div>
      ))}
    </dl>
  );
}
// An archived testnet transaction on Stellar Expert.
export function Tx({
  id,
  children,
  className = "site-link",
}: {
  id: string;
  children?: ReactNode;
  className?: string;
}) {
  return (
    <a href={`https://stellar.expert/explorer/testnet/tx/${id}`} className={className}>
      {children ?? "tx"} {id.slice(0, 4)}…{id.slice(-4)}
      <Icon name="arrow-up-right" />
    </a>
  );
}
export const receipts = {
  expired: "15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910",
  invalid: "fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8",
  payment: "0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12",
} as const;
export function Receipt({ kind }: { kind: "expired" | "invalid" }) {
  return <Tx id={receipts[kind]} />;
}

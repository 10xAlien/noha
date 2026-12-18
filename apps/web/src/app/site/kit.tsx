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
export function TestnetBadge() {
  return <span className="site-badge">Testnet</span>;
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
  const onward = icon.startsWith("arrow");
  return (
    <a className={primary ? "site-button ui-button primary" : "site-button ui-button"} href={href}>
      {!onward && <Icon name={icon} />}
      {children}
      {onward && <Icon name={icon} />}
    </a>
  );
}
export function Start({ primary = true }: { primary?: boolean }) {
  return (
    <LinkButton href={consoleLink("onboarding")} primary={primary} icon="arrow-right">
      {hosted ? "Try the demo" : "Get started"}
    </LinkButton>
  );
}
export function SectionHeader({
  eyebrow,
  title,
  children,
  center = false,
  page = false,
}: {
  eyebrow: string;
  title: ReactNode;
  children?: ReactNode;
  center?: boolean;
  page?: boolean;
}) {
  return (
    <header className={center ? "site-heading center" : "site-heading"}>
      <small>{eyebrow}</small>
      {page ? <h1>{title}</h1> : <h2>{title}</h2>}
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
    <div className="site-grid">
      {items.map(([icon, title, body, foot]) => (
        <article className="site-panel feature" key={title}>
          <span className="site-orb">
            <Icon name={icon} />
          </span>
          <h3>{title}</h3>
          <p>{body}</p>
          <small>{foot}</small>
        </article>
      ))}
    </div>
  );
}
export function Notes({ children }: { children: ReactNode[] }) {
  return (
    <ul className="site-notes">
      {children.map((body, i) => (
        <li key={typeof body === "string" ? body : `note-${i}`}>
          <Icon name="info" />
          <span>{body}</span>
        </li>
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
export function Receipt({ kind }: { kind: "expired" | "invalid" }) {
  const id =
    kind === "expired"
      ? "15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910"
      : "fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8";
  return (
    <a href={`https://stellar.expert/explorer/testnet/tx/${id}`} className="site-link">
      tx {id.slice(0, 4)}…{id.slice(-4)}
    </a>
  );
}

import type { ReactNode } from "react";
// The display face with its width axis (HEXP), for the oversized type. Same family name as the
// layout's weight-only file, so the console keeps its smaller font.
import "@fontsource-variable/readex-pro/full.css";
import { Reveal } from "./controls";
import { Icon, LinkButton, Mark, nav, type SitePage, Start, startLabel } from "./kit";
import { consoleLink, hosted, pitchDeck } from "./links";
import { Story } from "./Story";
import "./site.css";
import "./charts.css";

export function Masthead({ page }: { page?: SitePage }) {
  return (
    <header className="masthead">
      <div className="capsule capsule--brand">
        <a className="wordmark" href="/site" aria-label="Noha home">
          <Mark />
          <span className="wordmark__name" aria-hidden="true">
            noha
          </span>
        </a>
        <span className="status">
          <span className="status__dot" aria-hidden="true" />
          Testnet
        </span>
      </div>
      <nav className="capsule capsule--nav" aria-label="Main">
        {(["how-it-works", "security"] as const).map((slug) => (
          <a
            key={slug}
            className="nav-link"
            href={`/site/${slug}`}
            aria-current={page === slug ? "page" : undefined}
          >
            {nav[slug]}
          </a>
        ))}
        <a className="nav-cta" href={consoleLink("onboarding")}>
          <span className="nav-cta__long">{startLabel}</span>
          <span className="nav-cta__short" aria-hidden="true">
            {hosted ? "Demo" : "Start"}
          </span>
          <Icon name="arrow-right" />
        </a>
      </nav>
    </header>
  );
}

function Footer() {
  const links: [string, string, boolean?][] = [
    ...Object.entries(nav).map(([slug, label]): [string, string] => [label, `/site/${slug}`]),
    ["Attack Lab", consoleLink("attacks")],
    ...(hosted ? [] : ([["Authentication", consoleLink("authentication")]] as [string, string][])),
    ["Pitch deck", pitchDeck, true],
    ["Open Noha", consoleLink()],
  ];
  return (
    <footer className="footer theme-dark">
      <div className="wrap footer__grid">
        <p className="footer__line">A Stellar wallet you unlock with your brain signal.</p>
        <nav className="footer__nav mono" aria-label="Footer">
          {links.map(([label, href, external]) => (
            <a
              key={label}
              href={href}
              {...(external ? { target: "_blank", rel: "noreferrer" } : {})}
            >
              {label}
            </a>
          ))}
        </nav>
        <p className="footer__legal mono">
          <span>© 2026 Noha</span> · <span>Stellar testnet</span> · <span>unaudited</span> ·{" "}
          <span>no real funds</span>
        </p>
      </div>
      <p className="footer__mark" aria-hidden="true">
        noha
      </p>
    </footer>
  );
}

const destinations: Partial<Record<SitePage, [string, string]>> = {
  security: [consoleLink("attacks"), "Open Attack Lab"],
  research: [consoleLink("transparency"), "View results"],
  faq: [consoleLink(), "Open console"],
};

export function Site({
  children,
  page,
  title = "See it for yourself.",
  lede = hosted
    ? "Replay public EEG summaries, try a simulated payment and inspect archived testnet receipts."
    : "Use public EEG to enroll and unlock your wallet. Review a testnet payment and sign it with a separate recording.",
  more,
}: {
  children: ReactNode;
  page?: SitePage;
  title?: ReactNode;
  lede?: string;
  /** A second link under the main action. */
  more?: [href: string, label: string];
}) {
  const next = page && destinations[page];
  return (
    <div className={page ? `marketing page-${page}` : "marketing home"}>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <Masthead page={page} />
      <main id="main" tabIndex={-1}>
        {children}
        <section className="closing site-cta theme-dark" aria-labelledby="closing-title">
          <div className="wrap">
            <div className="closing__head">
              <h2 className="closing__title" id="closing-title" data-reveal>
                {title}
              </h2>
            </div>
            <div className="closing__body" data-reveal>
              <p>{lede}</p>
              <div className="actions">
                {next ? (
                  <LinkButton href={next[0]} primary icon="arrow-right">
                    {next[1]}
                  </LinkButton>
                ) : (
                  <Start />
                )}
                {more && (
                  <LinkButton href={more[0]} icon="arrow-right">
                    {more[1]}
                  </LinkButton>
                )}
                <Story />
              </div>
              <p className="mono closing__status">
                <span>Stellar testnet</span> · <span>unaudited</span> · <span>no real funds</span>
              </p>
            </div>
          </div>
        </section>
      </main>
      <Footer />
      <Reveal />
    </div>
  );
}

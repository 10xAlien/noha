import type { ReactNode } from "react";
import { MarketingNav } from "./controls";
import { Icon, LinkButton, Logo, type SitePage, Start } from "./kit";
import { consoleLink, hosted, pitchDeck } from "./links";
import { Story } from "./Story";
import "./site.css";
import "./charts.css";

function Footer() {
  const links: [string, string, boolean?][] = [
    ["How it works", "/site/how-it-works"],
    ["Security", "/site/security"],
    ["Research", "/site/research"],
    ["Developers", "/site/developers"],
    ["About", "/site/about"],
    ["FAQ", "/site/faq"],
    ["Attack Lab", consoleLink("attacks")],
    ...(hosted ? [] : ([["Authentication", consoleLink("authentication")]] as [string, string][])),
    ["Pitch deck", pitchDeck, true],
  ];
  return (
    <footer className="site-footer">
      <div className="site-wrap">
        <div className="site-footer-top">
          <div>
            <Logo />
            <p>A Stellar wallet you unlock with your brain signal.</p>
          </div>
          <nav aria-label="Footer">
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
        </div>
        <div className="site-footer-base">
          <span>© 2026 Noha</span>
          <span>Stellar testnet · unaudited · no real funds</span>
          <a href={consoleLink()}>
            Open Noha <Icon name="arrow-right" />
          </a>
        </div>
      </div>
      <div className="site-footer-mark" aria-hidden="true">
        noha
      </div>
    </footer>
  );
}
const destinations: Partial<Record<SitePage, [string, string]>> = {
  security: [consoleLink("attacks"), "Open Attack Lab"],
  research: [consoleLink("transparency"), "View results"],
  faq: [consoleLink(), "Open console"],
};

export function Actions({ page }: { page?: SitePage }) {
  const next = page && destinations[page];
  return (
    <div className="site-actions">
      {next ? (
        <LinkButton href={next[0]} primary icon="arrow-right">
          {next[1]}
        </LinkButton>
      ) : (
        <Start />
      )}
      <Story />
    </div>
  );
}
export function Site({
  children,
  page,
  title = "Your mind is the key.",
  lede = hosted
    ? "Replay public EEG summaries, try a simulated payment and inspect archived testnet receipts."
    : "Use public EEG to enroll and unlock your wallet. Review a testnet payment and sign it with a separate recording.",
}: {
  children: ReactNode;
  page?: SitePage;
  title?: string;
  lede?: string;
}) {
  return (
    <div className={page ? "marketing" : "marketing site-home"}>
      <MarketingNav page={page} />
      <main>
        {children}
        <section className="site-wrap site-cta">
          <h2>{title}</h2>
          <p>{lede}</p>
          <Actions page={page} />
          <small>Stellar testnet · no real funds</small>
        </section>
      </main>
      <Footer />
    </div>
  );
}

import type { ReactNode } from "react";
import { MarketingNav } from "./controls";
import { LinkButton, Logo, type SitePage, Start, TestnetBadge } from "./kit";
import { consoleLink, demoHref, demoVideo, hosted, pitchDeck } from "./links";
import { Story } from "./Story";
import "./site.css";
import "./charts.css";

const sections = {
  Product: {
    "How it works": "/site/how-it-works",
    Security: "/site/security",
    "Attack Lab": consoleLink("attacks"),
    "Agent guardrails": consoleLink("agents"),
  },
  Research: {
    Evidence: "/site/research",
    "Threat model": "/site/security#threats",
    Limitations: "/site/security#limits",
  },
  Developers: {
    "Run it locally": "/site/developers",
    Protocol: "/site/developers#protocol",
    Contracts: "/site/developers#contracts",
  },
  Noha: { About: "/site/about", FAQ: "/site/faq", Credits: "/site/about#credits" },
};
function Footer() {
  return (
    <footer>
      <div className="site-wrap">
        <div className="site-footer">
          <div>
            <Logo />
            <p>A Stellar account you unlock with your brain signal.</p>
            <TestnetBadge />
          </div>
          {Object.entries(sections).map(([category, links]) => (
            <div key={category}>
              <span>{category}</span>
              {Object.entries(links).map(([label, url]) => (
                <a href={url} key={label}>
                  {label}
                </a>
              ))}
            </div>
          ))}
        </div>
        <div className="site-signoff">
          <span lang="ar" dir="rtl" className="site-wordmark">
            نُهى
          </span>
          <small>
            Noha (
            <span lang="ar" dir="rtl">
              نُهى
            </span>
            ) is Arabic for ‘mind’.
          </small>
        </div>
        <div className="site-between">
          <span>© 2026 Noha</span>
          <span>Stellar testnet · unaudited</span>
          <a href={pitchDeck} target="_blank" rel="noreferrer">
            Pitch deck
          </a>
          <a href={demoHref}>
            Demo video{demoVideo === "#demo-video" && <span id="demo-video"> · Coming soon</span>}
          </a>
          <a href={consoleLink()}>Open Noha</a>
        </div>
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
        <LinkButton href={next[0]} primary icon="alt-arrow-right">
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

import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { PageTrace } from "../art";
import { nav, type SitePage } from "../kit";
import { pageMetadata, pages } from "../meta";
import { About, Developers, FAQ, Research, Security } from "../pages";
import { Site } from "../Site";
import { HowItWorks } from "../steps";
import "../pages.css";

const content = {
  "how-it-works": {
    section: HowItWorks,
    action: "See it for yourself.",
  },
  security: {
    section: Security,
    action: "Try to break it.",
    help: "Explore local controls in the Attack Lab and inspect the testnet receipts.",
  },
  research: {
    section: Research,
    action: "Check our numbers.",
    help: "The Transparency screen shows study results alongside the controls and testnet receipts.",
  },
  developers: {
    section: Developers,
    action: "Start with a recording.",
    help: "Enroll with public EEG in replay mode. Switch to the mock server to test awake, drowsy and asleep states.",
  },
  about: {
    section: About,
  },
  faq: {
    section: FAQ,
    action: "Try it yourself.",
    help: "Open the console with a public EEG recording. You can follow the whole replay without a headset.",
  },
};
type Params = { params: Promise<{ slug: string }> };
export const dynamicParams = false;
export function generateStaticParams() {
  return Object.keys(nav).map((slug) => ({ slug }));
}
async function pageKey({ params }: Params) {
  const { slug } = await params;
  if (!Object.hasOwn(nav, slug)) notFound();
  return slug as SitePage;
}
export async function generateMetadata(props: Params): Promise<Metadata> {
  return pageMetadata(await pageKey(props));
}
export default async function Page(props: Params) {
  const slug = await pageKey(props);
  const page = content[slug];
  const { headline, description } = pages[slug];
  const Section = page.section;
  return (
    <Site
      page={slug}
      title={"action" in page ? page.action : undefined}
      lede={"help" in page ? page.help : undefined}
    >
      <header className="page-head theme-dark">
        <div className="wrap page-head__grid">
          <p className="kicker mono">{nav[slug]}</p>
          <h1 className="page-head__title">
            {headline.map((line, i) => (
              <span key={line}>
                {line}
                {i < headline.length - 1 && " "}
              </span>
            ))}
          </h1>
          <p className="page-head__lede">{description}</p>
        </div>
        <PageTrace channel={pages[slug].channel} />
      </header>
      <Section />
    </Site>
  );
}

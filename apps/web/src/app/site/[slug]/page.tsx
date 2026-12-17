import { notFound } from "next/navigation";
import { nav, SectionHeader, type SitePage } from "../kit";
import { About, Developers, FAQ, Research, Security } from "../pages";
import { Site } from "../Site";
import { HowItWorks } from "../steps";
import "../pages.css";

const content = {
  "how-it-works": {
    title: (
      <>
        From a brain signal to
        <br />a signed payment.
      </>
    ),
    lede: "Follow a public recording from day-one enrollment to a verified Stellar testnet payment. Your EEG stays on this device.",
    section: HowItWorks,
    action: "See it for yourself.",
  },
  security: {
    title: "Built to fail safe.",
    lede: "Noha checks your signal locally and enforces payment rules on Stellar testnet. The software is unaudited.",
    section: Security,
    action: "Try to break it.",
    help: "Explore local controls in the Attack Lab and inspect the testnet receipts.",
  },
  research: {
    title: (
      <>
        A month later,
        <br />
        who got in?
      </>
    ),
    lede: "We tested who could unlock Noha on a return visit using public EEG recordings from 16 people.",
    section: Research,
    action: "Check our numbers.",
    help: "The Transparency screen shows study results alongside the controls and testnet receipts.",
  },
  developers: {
    title: (
      <>
        Run it on
        <br />
        your machine.
      </>
    ),
    lede: "Run the web app and EEG engine locally. Try public recordings, synthetic controls or a Muse S Athena over LSL from the terminal.",
    section: Developers,
    action: "Start with a recording.",
    help: "Enroll with public EEG in replay mode. Switch to the mock server to test awake, drowsy and asleep states.",
  },
  about: {
    title: "Noha means mind.",
    lede: (
      <>
        Noha (<span lang="ar">نُهى</span>) is Arabic for mind or intellect. We started with one
        question. What if a payment needed you, present, right now?
      </>
    ),
    section: About,
  },
  faq: {
    title: "Questions, answered.",
    lede: "Short answers, with the evidence one click away.",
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
export async function generateMetadata(props: Params) {
  return { title: `Noha · ${nav[await pageKey(props)]}` };
}
export default async function Page(props: Params) {
  const slug = await pageKey(props);
  const page = content[slug];
  const Section = page.section;
  return (
    <Site
      page={slug}
      title={"action" in page ? page.action : undefined}
      lede={"help" in page ? page.help : undefined}
    >
      <div className="site-wrap site-inner">
        <SectionHeader eyebrow={nav[slug]} title={page.title}>
          {page.lede}
        </SectionHeader>
        <Section />
      </div>
    </Site>
  );
}

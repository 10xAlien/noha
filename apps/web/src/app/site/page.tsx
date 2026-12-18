import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Attacks } from "./Attacks";
import { StatBlock } from "./charts";
import { Deck } from "./Deck";
import { Field } from "./Field";
import { Icon, LinkButton, Rows, SectionHeader, Start, TestnetBadge } from "./kit";
import { consoleLink, hosted } from "./links";
import { Match } from "./Match";
import { Poster } from "./Poster";
import { Presence as PresenceMonitor } from "./Presence";
import { SignStream } from "./SignStream";
import { Site } from "./Site";
import { Trailer } from "./Trailer";
import "./home.css";

const description =
  "Noha is a Stellar wallet you unlock with your brain signal. Try it on testnet with public recordings, no headset needed.";
export const metadata: Metadata = {
  metadataBase: new URL("https://noha-stellar.vercel.app"),
  title: "Noha · Keys get copied. Minds don’t.",
  description,
  openGraph: {
    type: "website",
    title: "Noha · Keys get copied. Minds don’t.",
    description,
    images: [
      {
        url: "/ui/brand/og.png",
        width: 1200,
        height: 630,
        alt: "Noha: a mind drawn in particles beside the line Keys get copied. Minds don’t.",
      },
    ],
  },
  twitter: { card: "summary_large_image", images: ["/ui/brand/og.png"] },
};

const chapters = [
  {
    label: "Read",
    title: "Four channels, one signal.",
    body: "A headband reads two channels over your forehead and two behind your ears. Noha compares each new reading with your enrolled signal on your device.",
    proof: "AF7 · AF8 · TP9 · TP10",
  },
  {
    label: "Unlock",
    title: "Only a match opens the vault.",
    body: "A later recording has to match before the local vault releases your signing key. In each replay run, the Weighted model accepted none of 1,125 attempts by other people.",
    proof: "OpenNeuro ds004148 · 16 people",
  },
  {
    label: "Sign",
    title: "Signed on your device.",
    body: "Once the vault opens, it signs the payment on your device. You review the recipient and the amount first.",
    proof: "Local signer · encrypted vault",
  },
  {
    label: "Settle",
    title: "The ledger checks everything.",
    body: "Your Stellar smart account verifies the signature, a heartbeat from the last 90 seconds and your spending limits before any test XLM moves.",
    proof: "Soroban smart account · Stellar testnet",
  },
];

function Hero() {
  return (
    <section className="nx-hero" data-stage="0">
      <div className="site-wrap">
        <div className="nx-lead">
          <h1>
            Keys get copied.
            <br />
            Minds don’t.
          </h1>
          <p>
            Noha is a Stellar wallet you unlock with your brain signal.{" "}
            {hosted
              ? "Replay public recordings and simulated payments in your browser."
              : "Try it with public recordings, no headset needed."}
          </p>
          <div className="site-actions">
            <Start />
            <Trailer length="0:52" />
          </div>
        </div>
      </div>
    </section>
  );
}

function Story() {
  return (
    <section className="nx-story site-wrap" aria-labelledby="how-title">
      <header className="nx-story-head">
        <small>How it works</small>
        <h2 id="how-title">From brain signal to ledger.</h2>
        <a href="/site/how-it-works" className="site-link">
          Read the walkthrough <Icon name="arrow-right" />
        </a>
      </header>
      {chapters.map(({ label, title, body, proof }, i) => (
        <article key={label} className="nx-chapter" data-stage={i + 1}>
          <div className="nx-chapter-body">
            <small>{label}</small>
            <h3>{title}</h3>
            <p>{body}</p>
            <code>{proof}</code>
          </div>
        </article>
      ))}
    </section>
  );
}

function Scene({ id, children }: { id: string; children: ReactNode }) {
  return (
    <section className="nx-scene" id={id}>
      <div className="site-wrap nx-scene-body">{children}</div>
    </section>
  );
}

function Identity() {
  return (
    <Scene id="signal">
      <div className="nx-split">
        <div className="site-stack">
          <SectionHeader eyebrow="Identity" title="Only your mind opens it.">
            Faces and voices can be copied. Noha compares a fresh reading with the brain signal you
            enrolled, on your device. Anyone else stays locked out.
          </SectionHeader>
          <div className="nx-figures">
            <div className="nx-figure site-score">
              <strong>13–14/15</strong>
              <span>owners passed both readings a month later</span>
            </div>
            <div className="nx-figure">
              <strong>0/1,125</strong>
              <span>attempts by other people got in</span>
            </div>
          </div>
          <small>
            Weighted model · 16 people · three runs ·{" "}
            <a href="/site/research" className="site-link">
              Compare all studies
            </a>
          </small>
        </div>
        <Match />
      </div>
    </Scene>
  );
}

function Presence() {
  return (
    <Scene id="presence">
      <div className="nx-split">
        <SectionHeader eyebrow="Presence" title="Asleep? Locked.">
          Noha signs only while its wake check reads awake. Take the headset off, and the account
          refuses owner payments after 90 seconds.
        </SectionHeader>
        <PresenceMonitor />
      </div>
    </Scene>
  );
}

function Quantum() {
  return (
    <Scene id="quantum">
      <div className="nx-split">
        <div className="site-stack">
          <SectionHeader eyebrow="Quantum-safe" title="Post-quantum from the first signature.">
            Every owner payment carries an ML-DSA-44 signature, the lattice scheme in FIPS 204. The
            smart account verifies it before it accepts the transfer.
          </SectionHeader>
          <div className="nx-stats">
            <StatBlock
              value="2,420"
              unit="bytes"
              label="Per signature. Ed25519 uses 64."
              source="FIPS 204 · ML-DSA-44"
            />
            <StatBlock
              value="2.1×"
              label="Verification cost against Ed25519 on a local Soroban host."
              source="1,574,740 vs 752,576 CPU instructions"
            />
          </div>
        </div>
        <SignStream />
      </div>
    </Scene>
  );
}

function Rules() {
  return (
    <Scene id="rules">
      <div className="nx-split">
        <SectionHeader eyebrow="Limits" title="Your rules, enforced on chain.">
          Choose a daily allowance for one agent and one merchant when you create the account. The
          contract checks the merchant, the expiry and what the agent already spent that day.
        </SectionHeader>
        <div className="site-panel site-stack">
          <div className="site-between">
            <div>
              <small>Guarded account</small>
              <h3>Agent budget</h3>
            </div>
            <TestnetBadge />
          </div>
          <Rows
            items={[
              ["Within allowance", "Agent can sign"],
              ["Over budget", "Requires owner approval"],
              ["Unknown merchant", "Refused"],
              ["After revocation", "Refused permanently"],
            ]}
          />
          <div className="site-between">
            <small>Your own payments can use the full balance.</small>
            <LinkButton icon="robot" href={consoleLink("agents")}>
              Open agent guardrails
            </LinkButton>
          </div>
        </div>
      </div>
    </Scene>
  );
}

function AttackLab() {
  return (
    <Scene id="attack-lab">
      <div className="nx-band-head">
        <SectionHeader eyebrow="Attack Lab" title="Don’t trust us. Attack it.">
          In the testnet wallet, each attack submits a transaction against your own account. The
          receipt shows the refusal.
        </SectionHeader>
        <LinkButton href={consoleLink("attacks")} icon="flask">
          Open the lab
        </LinkButton>
      </div>
      <Attacks />
    </Scene>
  );
}

function Sources() {
  const facts = [
    ["EEG signal", "Replayed", "Public HEROIC Muse 2 recordings"],
    ["Unlock", "Local", "A later recording unlocks the enrolled signer"],
    ["Wake check", "Replayed", "A separate BOAS recording supplies 11 pairs of wake estimates"],
    ["Key and signature", "Local", "Encrypted vault and ML-DSA-44 signing"],
    ["Owner payment", "Testnet", "A signed heartbeat and any amount up to the balance"],
    ["Attack Lab", "Testnet", "Local checks and real testnet refusal receipts"],
    ["Quantum break", "Simulated", "The fee payer is assumed compromised"],
    ["Admin factors", "Simulated", "Software credentials authorize agent revocation"],
  ];
  return (
    <Scene id="sources">
      <div className="nx-split">
        <div className="site-stack">
          <SectionHeader eyebrow="Honest by default" title="What’s real, what’s replayed.">
            The wallet labels every source. Brain sensors are leaving the lab, but the demo replays
            public recordings. A native mode reads a Muse S Athena over a local LSL stream; physical
            headset validation is still open.
          </SectionHeader>
          <a className="site-ghost" href={consoleLink("transparency")}>
            <Icon name="chart" /> See the evidence
          </a>
        </div>
        <div className="site-panel nx-sources">
          {facts.map(([name, kind, detail]) => (
            <div key={name}>
              <b>{name}</b>
              <span data-kind={kind}>
                <Icon name={kind === "Simulated" ? "flask" : "check-circle"} />
                {kind}
              </span>
              <p>{detail}</p>
            </div>
          ))}
        </div>
      </div>
    </Scene>
  );
}

export default function Home() {
  return (
    <Site title="Try it in five minutes.">
      <div className="nx-stage">
        <Field>
          <Poster />
        </Field>
        <Hero />
        <Story />
      </div>
      <Deck>
        <Identity />
        <Presence />
        <Quantum />
        <Rules />
        <AttackLab />
        <Sources />
      </Deck>
    </Site>
  );
}

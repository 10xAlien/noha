import type { Metadata } from "next";
import { Alertness } from "./Alertness";
import { Attacks } from "./Attacks";
import { StatBlock } from "./charts";
import { PresenceToggle } from "./controls";
import { Field } from "./Field";
import { Hero3D } from "./Hero3D";
import { Icon, LinkButton, Notes, Rows, SectionHeader, Start, TestnetBadge } from "./kit";
import { consoleLink, demoHref, hosted } from "./links";
import { Poster } from "./Poster";
import { SignStream } from "./SignStream";
import { Site } from "./Site";
import { Trailer } from "./Trailer";
import "./home.css";

const description =
  "Noha unlocks a Stellar smart account with an EEG reading and signs each owner payment with post-quantum ML-DSA-44. Try it on testnet without a headset.";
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
    title: "Lattices, not curves.",
    body: "The vault signs each owner payment with ML-DSA-44, the lattice-based scheme in FIPS 204. It is designed to hold up against quantum computers.",
    proof: "2,420 bytes per signature",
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
          <small className="nx-kicker">
            <span className="site-tag">
              <Icon name="atom" /> Post-quantum <code>ML-DSA-44</code>
            </span>
            Smart account on Stellar testnet
          </small>
          <h1>
            Keys get copied.
            <br />
            Minds don’t.
          </h1>
          <p>
            Noha unlocks a Stellar smart account with an EEG reading and signs every owner payment
            with ML-DSA-44.{" "}
            {hosted
              ? "Replay recorded band power with simulated payments in your browser."
              : "Try it on testnet with public recordings. No headset needed."}
          </p>
          <div className="site-actions">
            <Start />
            <Trailer length="0:52" />
          </div>
          <a className="nx-soon" href={demoHref}>
            Full demo <span>· coming soon</span>
          </a>
        </div>
        <ul className="nx-facts">
          <li>
            <Icon name="pen-new-square" /> ML-DSA-44 · FIPS 204
          </li>
          <li>
            <Icon name="heart-pulse" /> 90-second presence window
          </li>
          <li>
            <Icon name="lock-keyhole-minimalistic" /> Raw EEG stays on your device
          </li>
        </ul>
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
          Read the walkthrough
        </a>
      </header>
      {chapters.map(({ label, title, body, proof }, i) => (
        <article key={label} className="nx-chapter" data-stage={i + 1}>
          <small>
            <span>0{i + 1}</span>
            {label}
          </small>
          <h3>{title}</h3>
          <p>{body}</p>
          <code>{proof}</code>
        </article>
      ))}
    </section>
  );
}

function Identity() {
  return (
    <section className="nx-band" id="signal">
      <div className="nx-split">
        <div className="nx-object">
          <Hero3D interactive />
          <small>Illustration · the four channels as rings</small>
        </div>
        <div className="site-stack">
          <SectionHeader number="01" eyebrow="Identity" title="Your signal, not your face.">
            Faces and voices can be cloned. Noha matches your brain signal against the one you
            enrolled, then checks each payment with a separate reading.
          </SectionHeader>
          <div className="site-panel nx-score">
            <div className="site-score">
              <strong>13–14/15</strong>Passed both
            </div>
            <div>
              <small>Weighted model · a month later</small>
              <h3>Is it you?</h3>
              <p>
                13 to 14 of 15 enrolled owners passed both final readings. The range spans three
                runs on the same recordings.{" "}
                <a href="/site/research" className="site-link">
                  Compare all studies
                </a>
                .
              </p>
            </div>
          </div>
          <Notes>
            {[
              "The raw signal stays on your device.",
              "Use a local LSL stream or replay a public recording.",
            ]}
          </Notes>
        </div>
      </div>
    </section>
  );
}

function Presence() {
  return (
    <section className="nx-band" id="presence">
      <SectionHeader number="02" eyebrow="Presence" title="Asleep? Locked.">
        Noha signs only while its wake check reads awake. Drowsy or asleep, the vault refuses to
        unlock or sign. On chain, owner payments also need a signed heartbeat from the last 90
        seconds.
      </SectionHeader>
      <div className="nx-pair">
        <PresenceToggle initial />
        <Alertness />
      </div>
    </section>
  );
}

function Quantum() {
  return (
    <section className="nx-band" id="quantum">
      <div className="nx-split reverse">
        <div className="site-stack">
          <SectionHeader
            number="03"
            eyebrow="Quantum-safe"
            title="Post-quantum from the first signature."
          >
            Every owner payment carries an ML-DSA-44 signature. The Stellar smart account verifies
            it before it accepts the transfer.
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
    </section>
  );
}

function Rules() {
  return (
    <section className="nx-band" id="rules">
      <div className="nx-split">
        <SectionHeader number="04" eyebrow="Limits" title="Your rules, enforced on chain.">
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
            <LinkButton icon="branching-paths-up" href={consoleLink("agents")}>
              Open agent guardrails
            </LinkButton>
          </div>
        </div>
      </div>
    </section>
  );
}

function AttackLab() {
  return (
    <section className="nx-band" id="attack-lab">
      <div className="nx-band-head">
        <SectionHeader number="05" eyebrow="Attack Lab" title="Don’t trust us. Attack it.">
          In the testnet wallet, each attack submits a transaction against your own account. The
          receipt shows the refusal.
        </SectionHeader>
        <LinkButton href={consoleLink("attacks")} icon="test-tube">
          Open the lab
        </LinkButton>
      </div>
      <Attacks />
    </section>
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
    <section className="nx-band" id="sources">
      <div className="nx-split">
        <div className="site-stack">
          <SectionHeader
            number="06"
            eyebrow="Honest by default"
            title="What’s real, what’s replayed."
          >
            The wallet labels every source. Brain sensors are leaving the lab, but the demo replays
            public recordings. A native mode reads a Muse S Athena over a local LSL stream; physical
            headset validation is still open.
          </SectionHeader>
          <a className="site-ghost" href={consoleLink("transparency")}>
            <Icon name="chart-2" /> See the evidence
          </a>
        </div>
        <div className="site-panel nx-sources">
          {facts.map(([name, kind, detail]) => (
            <div key={name}>
              <b>{name}</b>
              <span data-kind={kind}>
                <Icon name={kind === "Simulated" ? "test-tube" : "check-circle"} />
                {kind}
              </span>
              <p>{detail}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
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
      <div className="site-wrap site-sections nx-sections">
        <Identity />
        <Presence />
        <Quantum />
        <Rules />
        <AttackLab />
        <Sources />
      </div>
    </Site>
  );
}

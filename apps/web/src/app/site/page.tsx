import type { ReactNode } from "react";
import { HeroTraces } from "./art";
import { Field } from "./Field";
import { Icon, Start } from "./kit";
import { hosted } from "./links";
import { pageMetadata } from "./meta";
import { Poster } from "./Poster";
import { Site } from "./Site";
import { Checks, Flow, Honest, Lab } from "./sections";
import "./home.css";

export const metadata = pageMetadata("home");

const beats: {
  key: string;
  label: string;
  title: string;
  body: string;
  proof: ReactNode;
  note?: string;
}[] = [
  {
    key: "read",
    label: "Read",
    title: "Four channels, one\u00a0signal.",
    body: "A headband reads two channels over your forehead and two behind your ears. Noha compares each new reading with your enrolled signal on your device.",
    proof: "AF7 · AF8 · TP9 · TP10",
  },
  {
    // A look ahead, not a step: the field's traces curl into an ear with an earbud.
    key: "ear",
    label: "Ahead",
    title: "EEG is coming to the\u00a0ear.",
    body: "Consumer EEG is already here. Ear-worn sensing points toward a future that fits into everyday life.",
    proof: (
      <a href="https://patents.google.com/patent/US20230225659A1/en">
        Apple patent application {"US\u00a02023/0225659\u00a0A1"}
        <Icon name="arrow-up-right" />
      </a>
    ),
    note: "An application, not a shipped product. Noha has no partnership with Apple and has not been tested with ear-worn sensors.",
  },
  {
    key: "unlock",
    label: "Unlock",
    title: "Only a match opens the\u00a0vault.",
    body: "A later recording has to match before the local vault releases your signing key.",
    proof: "Local vault · encrypted on your device",
  },
  {
    key: "sign",
    label: "Sign",
    title: "Signed on your\u00a0device.",
    body: "Once the vault opens, it signs the payment on your device. You review the recipient and the amount first.",
    proof: "ML-DSA-44 · FIPS 204",
  },
  {
    key: "settle",
    label: "Settle",
    title: "The ledger checks everything.",
    body: "Your Stellar smart account verifies the signature, a heartbeat from the last 90 seconds and your spending limits before any test XLM moves.",
    proof: "Soroban smart account · Stellar testnet",
  },
];

// The particle field, the display type and the traces share one stacking context: the type
// sits behind the field's dark body, the traces cross it, and the copy stays in front.
function Stage() {
  return (
    <div className="stage theme-dark">
      <Field>
        <Poster />
      </Field>
      <section className="hero" aria-labelledby="hero-title">
        <HeroTraces />
        <h1 className="hero__title" id="hero-title">
          <span className="t-the">The</span>{" "}
          <span className="t-signal" data-signal>
            signal
          </span>{" "}
          <span className="t-key">is the key.</span>
        </h1>
        <div className="hero__foot">
          <p className="hero__lede">
            Noha is a Stellar testnet wallet you unlock with your brain signal.{" "}
            {hosted
              ? "Replay public recordings and simulated payments in your browser."
              : "Try it with public EEG recordings, no headset needed."}
          </p>
          <div className="actions">
            <Start />
            <a className="button button--ghost button--down" href="#flow">
              See the flow
              <Icon name="caret-down" />
            </a>
          </div>
        </div>
        <ul className="hero__meta mono" aria-label="Status">
          <li>Stellar testnet</li>
          <li>Unaudited</li>
          <li>No real funds</li>
        </ul>
      </section>
      <section className="beats" aria-labelledby="beats-title">
        <h2 className="sr-only" id="beats-title">
          From brain signal to ledger
        </h2>
        {beats.map(({ key, label, title, body, proof, note }) => (
          <article
            className={`beat beat--${key}`}
            id={key === "ear" ? "ear-eeg" : undefined}
            data-stage
            key={key}
          >
            <div className="beat__inner">
              <p className="beat__label mono">{label}</p>
              <h3 className="beat__title">{title}</h3>
              <p className="beat__body">{body}</p>
              <p className="beat__proof mono">{proof}</p>
              {note && <p className="beat__note">{note}</p>}
            </div>
          </article>
        ))}
      </section>
    </div>
  );
}

function Manifesto() {
  return (
    <section className="manifesto theme-light" aria-labelledby="manifesto-title">
      <div className="wrap">
        <p className="kicker mono">Why a brain signal</p>
        <h2 className="manifesto__title" id="manifesto-title" data-echoes>
          <span className="m-line">
            Keys get{" "}
            <span className="m-copied" data-echo="copied.">
              copied.
            </span>
          </span>{" "}
          <span className="m-line m-line--minds">
            Minds don’t<span className="m-dot">.</span>
          </span>
        </h2>
        <div className="manifesto__notes" data-reveal>
          <p className="manifesto__lead">
            Faces and voices can be copied. Noha compares a fresh reading with the brain signal you
            enrolled, on your device.
          </p>
          <div className="qa">
            <p className="qa__q mono">Can Noha read my thoughts?</p>
            <p className="qa__a">
              No. It compares features such as the strength of different frequencies, on your
              device.
            </p>
          </div>
          <div className="qa">
            <p className="qa__q mono">Do I need a headset to try it?</p>
            <p className="qa__a">
              No. The testnet wallet replays public Muse 2 recordings from the HEROIC study.
            </p>
          </div>
        </div>
        <div className="proof" data-reveal>
          <p className="proof__figure site-score">
            <strong>13–14/15</strong>
            <span>owners passed both readings a month later</span>
          </p>
          <p className="proof__figure">
            <strong>0/1,125</strong>
            <span>attempts by other people got in</span>
          </p>
          <p className="proof__source mono">
            Weighted model · 16 people · three runs ·{" "}
            <a href="/site/research">
              Compare all studies
              <Icon name="arrow-right" />
            </a>
          </p>
        </div>
      </div>
    </section>
  );
}

export default function Home() {
  return (
    <Site
      title={
        <>
          <span>See it for</span> <span>yourself.</span>
        </>
      }
      more={["/site/how-it-works", "Read the walkthrough"]}
    >
      <Stage />
      <Manifesto />
      <Flow />
      <Checks />
      <Lab />
      <Honest />
    </Site>
  );
}

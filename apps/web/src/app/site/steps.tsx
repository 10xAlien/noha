import { Blink, DefensePath, HeartbeatPulse } from "./charts";
import { StoryRail } from "./controls";
import { Icon, Notes, Rows } from "./kit";

const steps = [
  {
    label: "Learn your signal",
    title: "Noha learns how your signal looks.",
    text: "The replay starts with 60 seconds of eyes-open EEG. Three separate blocks of the recording help the engine find stable features for enrollment.",
    illustration: (
      <div className="site-study">
        <div className="site-imprint">
          <strong>60 s</strong>
          <small>Enrollment</small>
        </div>
        <Rows
          items={[
            ["Eyes open", "60 seconds"],
            ["First block", "0 – 20 s"],
            ["Second block", "20 – 40 s"],
            ["Third block", "40 – 60 s"],
          ]}
        />
      </div>
    ),
    outcome: "The engine builds its reference on this device.",
  },
  {
    label: "Unlock the key",
    title: "Your signal unlocks the key.",
    text: "The engine compares a new 20-second reading against the enrollment. BCH error correction recovers a secret. That secret and the device key can unwrap the signing key after the blink check.",
    illustration: (
      <>
        <div className="site-imprint">
          <Icon name="check" />
        </div>
        <DefensePath steps={["Signal", "You", "Blink"]} />
      </>
    ),
    outcome: "The signing key starts as a random seed protected by the local vault.",
  },
  {
    label: "Prove you’re here",
    title: "A blink answers a fresh challenge.",
    text: "A random sequence asks for one or two blinks in each of three slots. The detector checks the response within a six-second deadline. A replay supplies simulated blinks.",
    illustration: <Blink />,
    outcome: "A response must match the cue associated with this request.",
  },
  {
    label: "Sign the payment",
    title: "The key signs the payment.",
    text: "The ML-DSA-44 signature covers the exact request. The Stellar contract checks that signature before accepting a transfer. Here’s a payment from the testnet archive.",
    illustration: (
      <div className="site-request">
        <h2>
          1.00 <small>XLM</small>
        </h2>
        <Rows
          items={[
            ["From", "CBDW…ZKEY"],
            ["To", "GDJF…HHRY"],
            ["Ledger", "6,288,255"],
            [
              "Testnet",
              <a
                key="payment"
                className="site-link"
                href="https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12"
              >
                tx 0f7d…5b12
              </a>,
            ],
          ]}
        />
      </div>
    ),
    outcome: "The wallet returned one test XLM to the payer.",
  },
  {
    label: "Stay present",
    title: "Heartbeats keep the account open.",
    text: "A signed heartbeat starts a 90-second spending window. In the testnet replay, the wallet sent the payment five seconds after its heartbeat. Here’s how the window counts down.",
    illustration: <HeartbeatPulse active />,
    outcome: "A valid signature alone cannot extend the window on a transfer.",
  },
  {
    label: "Recover",
    title: "Recover on a new device.",
    text: "An encrypted recovery copy protects the local credential with ML-KEM-768. Restoring the backup requires a separate private key and the trusted account commitment.",
    illustration: (
      <div className="site-study">
        <div className="site-panel site-stack">
          <span className="site-orb">
            <Icon name="shield-keyhole" />
          </span>
          <h3>Encrypted backup</h3>
          <Rows
            items={[
              ["Recovery", "ML-KEM-768"],
              ["Signer", "ML-DSA-44"],
              ["Unlock", "Fresh reading"],
            ]}
          />
        </div>
        <div>
          <b>Restoring requires</b>
          <Notes>
            {[
              "The encrypted credential backup.",
              "The offline recovery key.",
              "The account’s public commitment.",
            ]}
          </Notes>
        </div>
      </div>
    ),
    outcome: "The vault checks the restored signer on a fresh unlock.",
  },
];
export function HowItWorks() {
  return (
    <div className="site-sidebar">
      <StoryRail labels={steps.map((step) => step.label)} />
      <div>
        {steps.map(({ label, title, text, illustration, outcome }, i) => (
          <section className="site-step" id={`step-${i + 1}`} key={label}>
            <small>
              0{i + 1} · {label}
            </small>
            <h2>{title}</h2>
            <p>{text}</p>
            <div className="site-panel site-stack">{illustration}</div>
            <p>
              <small>Result</small> <span className="site-rule" /> {outcome}
            </p>
          </section>
        ))}
      </div>
    </div>
  );
}

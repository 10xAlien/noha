import { DefensePath, HeartbeatPulse } from "./charts";
import { StoryRail } from "./controls";
import { Icon, Notes, Rows } from "./kit";

const steps = [
  {
    label: "Learn your signal",
    title: "Noha learns how your signal looks.",
    text: "Run make demo and choose Get started. Participant 46 is a selected example. Each of two first-day sessions pairs two minutes of eyes-open rest with two minutes of eyes-closed rest.",
    illustration: (
      <div className="site-study">
        <div className="site-imprint">
          <strong>8 min</strong>
          <small>Enrollment</small>
        </div>
        <Rows
          items={[
            ["Electrodes", "AF7 · AF8 · TP9 · TP10"],
            ["Eyes open", "120 s per session"],
            ["Eyes closed", "120 s per session"],
            ["Sessions", "2 on day one"],
          ]}
        />
      </div>
    ),
    outcome: "The local vault seals a random signing key with the day-one signal and a device key.",
  },
  {
    label: "Unlock the key",
    title: "Your signal unlocks the key.",
    text: "Choose Minute 4 from the same participant a month later. The engine uses 60 s eyes open and 60 s eyes closed with the device key to recover the signer and verify a fresh challenge.",
    illustration: (
      <>
        <div className="site-imprint">
          <Icon name="check" />
        </div>
        <DefensePath steps={["Signal", "Identity", "Key"]} />
      </>
    ),
    outcome: "Verifying the original signer opens a local 90-second window.",
  },
  {
    label: "Create the account",
    title: "Create a testnet account.",
    text: "Select Open Stellar testnet in the console. Choose Create and fund to deploy an account with your enrolled signer. The fee payer provides one test XLM.",
    illustration: (
      <Rows
        items={[
          ["Network", "Stellar testnet"],
          ["Initial transfer", "1 test XLM"],
          ["Signing key", "ML-DSA-44"],
          ["Network fees", "Disposable Ed25519 account"],
        ]}
      />
    ),
    outcome: "The console lists the account address and the funding receipt.",
  },
  {
    label: "Sign the payment",
    title: "The key signs the payment.",
    text: "Review the amount and recipient. Choose Minute 5 for payment approval. The engine signs a heartbeat, then the transfer. The example below comes from the testnet archive.",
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
    text: "A signed heartbeat starts a 90-second spending window on Stellar. In this archived example the payment arrived five seconds later, with 85 seconds left.",
    illustration: <HeartbeatPulse active />,
    outcome: "A valid signature alone cannot extend the window on a transfer.",
  },
  {
    label: "Recover",
    title: "Restore the local signer.",
    text: "In Security, choose Restore backup. The local vault opens its ML-KEM-768 backup and binds the same signer to a fresh device key. The default backup lasts until the engine stops.",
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
              "The local session’s recovery key.",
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

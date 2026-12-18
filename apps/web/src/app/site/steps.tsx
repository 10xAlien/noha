import { DefensePath, HeartbeatPulse } from "./charts";
import { StoryRail } from "./controls";
import { Icon, Notes, Rows } from "./kit";

const steps = [
  {
    label: "Learn your signal",
    title: "Noha learns how your signal looks.",
    text: "Open the testnet wallet. Choose participant 5 and Visit 2, then select Enroll. The browser saves two sets of features from that recording.",
    illustration: (
      <div className="site-study">
        <div className="site-imprint">
          <strong>Visit 2</strong>
          <small>Enrollment</small>
        </div>
        <Rows
          items={[
            ["Electrodes", "AF7 · AF8 · TP9 · TP10"],
            ["Study", "HEROIC"],
            ["Headband", "Muse 2"],
            ["Readings", "Visit 2 A and B"],
          ]}
        />
      </div>
    ),
    outcome: "The local vault encrypts your enrollment and a random signing key.",
  },
  {
    label: "Unlock the key",
    title: "Your signal unlocks the key.",
    text: "Choose Visit 4 from the same participant. Noha checks reading A against both enrollment readings and checks wake evidence from a separate recording.",
    illustration: (
      <>
        <div className="site-imprint">
          <Icon name="check" />
        </div>
        <DefensePath steps={["Signal", "Identity", "Key"]} />
      </>
    ),
    outcome: "Unlocking restores access to the same signer until you sign out or reload.",
  },
  {
    label: "Create the account",
    title: "Create a testnet account.",
    text: "Set your daily agent allowance. Choose Create and fund to deploy your smart account. Friendbot funds a helper that deposits 10 test XLM.",
    illustration: (
      <Rows
        items={[
          ["Network", "Stellar testnet"],
          ["Initial transfer", "10 test XLM"],
          ["Signing key", "ML-DSA-44"],
          ["Network fees", "Disposable Ed25519 account"],
        ]}
      />
    ),
    outcome: "Receive shows the account address and QR code. History links to the funding receipt.",
  },
  {
    label: "Sign the payment",
    title: "The key signs the payment.",
    text: "Choose Send, enter the recipient and amount, then review. Approve with EEG checks reading B and the wake evidence before signing a heartbeat and the transfer. Below is an archived testnet example.",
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
    text: "A signed heartbeat starts a 90-second spending window on Stellar. Each owner payment requests a new heartbeat. An idle wallet sends none. Try Stale heartbeat in Attack Lab to check expiry.",
    illustration: <HeartbeatPulse active />,
    outcome: "A valid signature alone cannot extend the window on a transfer.",
  },
  {
    label: "Recover",
    title: "Restore the local signer.",
    text: "In Security, choose Export backup. Save the recovery code separately from the encrypted file. In an empty browser profile, select Restore backup and supply both.",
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
              "The separate recovery code.",
              "A later recording for unlock.",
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

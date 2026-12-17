import type { EngineEvent } from "@noha/protocol";
import { SignatureMatrix, StatBlock } from "./charts";
import { CodeBlock, FAQItem } from "./controls";
import { Features, LinkButton, Notes, Receipt, Rows, SectionHeader } from "./kit";

export function About() {
  return (
    <>
      <section>
        <SectionHeader number="01" eyebrow="Principles" title="What we hold to.">
          Four rules guide the product.
        </SectionHeader>
        <Features
          items={[
            [
              "info-circle",
              "Honest by default",
              "The console identifies the source of each session and labels simulated responses.",
              "LIVE · REPLAYED · MOCK",
            ],
            [
              "shield-check",
              "Your signal stays with you",
              "The engine handles raw EEG locally. The Stellar account receives signed requests.",
              "On device",
            ],
            [
              "lock-keyhole-minimalistic",
              "Fail safe",
              "Removing the headset locks the mock session. The spending window lasts 90 seconds after the last heartbeat.",
              "Enforced by the account contract",
            ],
            [
              "atom",
              "Quantum-safe from the start",
              "The account checks an ML-DSA-44 signature for each payment.",
              "NIST FIPS 204",
            ],
          ]}
        />
      </section>
      <section id="credits">
        <SectionHeader number="02" eyebrow="Status" title="Where it stands.">
          What you can run today.
        </SectionHeader>
        <div className="site-panel">
          <Notes>
            {[
              "Stellar testnet only. No real funds.",
              "The software is unaudited.",
              "The month-apart study used public recordings from 16 people.",
              "The guarded account tests passkey and guardian signers on a local ledger.",
            ]}
          </Notes>
          <small>
            <a
              className="site-link"
              href="https://www.figma.com/community/file/1166831539721848736"
            >
              Solar icons by 480 Design
            </a>{" "}
            ·{" "}
            <a className="site-link" href="https://creativecommons.org/licenses/by/4.0/">
              CC BY 4.0
            </a>{" "}
            · Geist and Readex Pro · SIL Open Font License
          </small>
        </div>
      </section>
    </>
  );
}

export function Security() {
  return (
    <>
      <section>
        <SectionHeader
          number="01"
          eyebrow="Four checks"
          title={
            <>
              Four checks,
              <br />
              one payment.
            </>
          }
        >
          Each check can stop a payment. Two run on your device and two run inside the account
          contract on Stellar.
        </SectionHeader>
        <Features
          items={[
            [
              "user-check-rounded",
              "It’s you",
              "The engine compares a new reading with your enrolled signal.",
              "On device · signal match",
            ],
            [
              "eye",
              "You’re here",
              "A new blink cue must match a response before the six-second deadline.",
              "On device · blink detector",
            ],
            [
              "atom",
              "A quantum-safe signature",
              "The account verifies ML-DSA-44 before it accepts a request.",
              "On chain · signature check",
            ],
            [
              "heart-pulse",
              "Present, and within limits",
              "The contract requires a heartbeat within 90 seconds and room under the cap.",
              "On chain · spending policy",
            ],
          ]}
        />
      </section>
      <section id="threats">
        <SectionHeader number="02" eyebrow="Threats" title="What we defend against.">
          Follow a threat through the checks, then inspect two refused testnet payments.
        </SectionHeader>
        <div className="site-panel">
          <Rows
            items={[
              [
                "Someone else wears the headset",
                "Signal comparison · 0/675 other-person passes in one four-channel study",
              ],
              ["A recording of your signal", "A fresh blink cue tied to this request"],
              [
                "A damaged signature",
                <>
                  Contract refusal · <Receipt kind="invalid" />
                </>,
              ],
              [
                "Spending after you leave",
                <>
                  Expired heartbeat · <Receipt kind="expired" />
                </>,
              ],
              [
                "The fee payer’s key is compromised",
                "Separate account signature · simulated quantum break",
              ],
              [
                "Your recovery kit is stolen",
                "A separate ML-KEM recovery key and a fresh signal check",
              ],
            ]}
          />
        </div>
        <LinkButton href="/?view=attacks" icon="test-tube">
          Open the Attack Lab
        </LinkButton>
      </section>
      <section id="limits">
        <SectionHeader number="03" eyebrow="Limitations" title="What the tests show.">
          Read the observations alongside the setup that produced them.
        </SectionHeader>
        <div className="site-panel">
          <Notes>
            {[
              "Four laboratory channels verified 31 of 45 owner attempts a month later.",
              "The 61-channel cap accepted 1 of 675 attempts by other people.",
              "The live inlet validates stream metadata. It cannot authenticate a headset.",
              "The replay trial uses a real signal match and simulated blinks.",
              "The software is unaudited and runs on Stellar testnet.",
            ]}
          </Notes>
        </div>
      </section>
    </>
  );
}

const groups = [
  [
    "The basics",
    [
      [
        "Can Noha read my thoughts?",
        "No. It measures features such as how strongly each frequency band appears in the signal. The engine processes EEG on your device.",
      ],
      [
        "Do I need a headset to try it?",
        "No. Run make demo with public EEG recordings. The blink response in this replay is simulated.",
      ],
      ["Why the name?", "Noha is Arabic for mind or intellect."],
    ],
  ],
  [
    "Security",
    [
      [
        "What happens if I take the headset off?",
        "The mock session locks immediately. Live acquisition needs a usable signal for each proof. Spending stops when the last signed heartbeat is over 90 seconds old.",
      ],
      [
        "What if someone steals my recovery kit?",
        "The vault needs the ML-KEM private key to restore an encrypted backup. A fresh signal check gates signing. Keep the recovery key separate from the backup.",
      ],
      [
        "Is it safe against quantum computers?",
        "The smart account uses ML-DSA-44, a post-quantum signature scheme. The testnet fee payer still uses Ed25519. The Attack Lab simulates its compromise.",
      ],
      [
        "How accurate is it?",
        "In one month-apart study with four laboratory channels, 31 of 45 owner attempts verified and 0 of 675 other-person attempts verified. These counts describe the tested recordings. See Research for the other configurations.",
      ],
    ],
  ],
  [
    "Using it",
    [
      ["Can I use real money?", "No. Noha runs on Stellar testnet and on local ledgers."],
      [
        "Can an AI agent spend for me?",
        "The local guarded account allows one merchant within a budget. Larger payments need owner approval. Run make proof-agent to inspect the checks.",
      ],
      [
        "Do I need a passkey?",
        "You can add a passkey in Security after unlocking the replay vault. Once added, payments over 100 XLM need both a passkey and EEG. The testnet account uses ML-DSA alone.",
      ],
    ],
  ],
] as const;
export function FAQ() {
  return (
    <div className="site-sidebar faq">
      <aside className="site-stack">
        <h3>Still unsure?</h3>
        <p>See the recordings, comparisons and observed results.</p>
        <LinkButton href="/site/research" icon="chart-2">
          Read the research
        </LinkButton>
      </aside>
      <div>
        {groups.map(([name, items], index) => (
          <section key={name}>
            <small>{name}</small>
            {items.map(([question, answer], i) => (
              <FAQItem key={question} question={question} answer={answer} initial={!index && !i} />
            ))}
          </section>
        ))}
      </div>
    </div>
  );
}

const events = {
  "system.mode": "Mode and labels",
  "eeg.frame": "Four-channel synthetic samples",
  "eeg.quality": "Signal quality",
  "eeg.bands": "Band power",
  "eeg.alpha": "Replay history of relative alpha power",
  "auth.score": "Match confidence and decision",
  "auth.trial": "A local replay trial",
  "vault.state": "Refresh the local vault after a change",
  "liveness.challenge": "Blink pattern and deadline",
  "liveness.result": "Outcome and simulation flag",
  "presence.state": "Presence state and reason",
  "alertness.state": "Mock alertness state",
  "chain.heartbeat": "Heartbeat timing",
  "chain.tx": "Transfer status",
  "agent.request": "An agent request",
  "attack.step": "One step of a test",
} satisfies Record<EngineEvent["type"], string>;
const example = {
  type: "presence.state",
  mode: "mock",
  ts: 1760000000000,
  data: { state: "LOCKED", reason: "headset_off", since: 1760000000000 },
} satisfies EngineEvent;
export function Developers() {
  return (
    <>
      <section>
        <SectionHeader number="01" eyebrow="Quick start" title="Two commands.">
          Run from the repository root. The web app talks to the engine on port 8787.
        </SectionHeader>
        <div className="site-dev">
          <CodeBlock
            language="Shell"
            code={`# Install dependencies and the commit hook
make setup

# Launch the mock server and web app
make dev

# To use public EEG, stop the mock and run
# make demo`}
          />
          <div className="site-panel site-stack">
            <b>Three modes</b>
            <div className="site-mode">
              <span className="site-tag">MOCK · Local</span>Synthetic data and approval controls.
            </div>
            <div className="site-mode">
              <span className="site-tag">REPLAYED · Local</span>Separate EEG visits and local ML-DSA
              approval.
            </div>
            <div className="site-mode">
              <span className="site-tag">LIVE · Local</span>Muse S Athena over LSL in the terminal.
            </div>
          </div>
        </div>
      </section>
      <section id="protocol">
        <SectionHeader number="02" eyebrow="Event stream" title="One stream of events.">
          The console listens on a local WebSocket. Each event carries its mode so the app can
          identify the source.
        </SectionHeader>
        <div className="site-dev">
          <div className="site-panel">
            <Rows
              items={Object.entries(events).map(([key, desc]) => [
                desc,
                <code key={key}>{key}</code>,
              ])}
            />
          </div>
          <div className="site-stack">
            <small>Example</small>
            <CodeBlock language="JSON" code={JSON.stringify(example, null, 2)} />
            <p>
              Types live in @noha/protocol. Presence states include LOCKED, ACQUIRING, CHALLENGE,
              PRESENT and DEGRADED.
            </p>
          </div>
        </div>
      </section>
      <section id="contracts">
        <SectionHeader number="03" eyebrow="Where it runs" title="Device and chain.">
          The engine handles EEG locally. Stellar receives signatures, heartbeats and payments.
        </SectionHeader>
        <div className="site-grid">
          <div className="site-panel site-stack">
            <h3>On your device</h3>
            <Notes>
              {[
                "Signal comparison and blink challenge",
                "BCH error correction",
                "ML-DSA-44 signing",
                "Local processing of raw recordings",
              ]}
            </Notes>
          </div>
          <div className="site-panel site-stack">
            <h3>On Stellar testnet</h3>
            <Notes>
              {[
                "ML-DSA-44 verification",
                "A 90-second heartbeat window",
                "A spending cap per period",
                "A separate Ed25519 fee payer",
              ]}
            </Notes>
          </div>
        </div>
      </section>
    </>
  );
}

const comparisons = [
  ["Four channels", "In memory · 3 readings", "31/45", "0/675", "8/15"],
  ["Full cap, 61 channels", "In memory · 3 readings", "33/45", "1/675", "9/15"],
  ["Four channels, sealed", "Joint model · 5 readings", "49–52/75", "1–3/1,125", "6–7/15"],
  ["Four channels, sealed", "Paired model · 5 readings", "46–47/75", "0/1,125", "4–5/15"],
  ["Shape and phase", "Four channels · 5 readings", "56/75", "2/1,125", "8/15"],
];
// Use the low endpoint when a study reports a range. Keep the full count alongside each mark.
function fraction(count: string) {
  const [passed, total] = count.split("/");
  return `${(Number.parseInt(passed, 10) * 100) / Number(total.replaceAll(",", ""))}%`;
}
export function Research() {
  return (
    <>
      <div className="site-stats">
        <StatBlock
          value="0/675"
          label="Other-person attempts accepted. Four channels, a month apart."
          source="OpenNeuro ds004148"
        />
        <StatBlock
          value="31/45"
          label="Owner attempts accepted a month later."
          source="Four channels · 3 readings"
        />
        <StatBlock
          value="1/675"
          label="Other-person attempts accepted with a 61-channel cap."
          source="Full cap · 3 readings"
        />
        <StatBlock
          value="2.1×"
          label="ML-DSA-44 verification cost against Ed25519 on a local Soroban host."
          source="1,574,740 vs 752,576 instructions"
        />
      </div>
      <section>
        <SectionHeader
          number="02"
          eyebrow="Evidence"
          title={
            <>
              Five ways to compare
              <br />
              the same recordings.
            </>
          }
        >
          Fifteen of 16 people enrolled. Each row reports successful attempts and the owners who
          passed every reading. Ranges span three runs.
        </SectionHeader>
        <div className="site-panel site-evidence">
          <table>
            <thead>
              <tr>
                <th>Model</th>
                <th>Owner passed</th>
                <th>Others passed</th>
                <th>Passed every time</th>
              </tr>
            </thead>
            <tbody>
              {comparisons.map(([label, detail, owner, others, every]) => (
                <tr key={label + detail}>
                  <th>
                    {label}
                    <small>{detail}</small>
                  </th>
                  <td>
                    <span
                      className="site-fraction"
                      aria-hidden="true"
                      style={{ "--amount": fraction(owner) } as React.CSSProperties}
                    />
                    {owner}
                  </td>
                  <td>{others}</td>
                  <td>
                    <span
                      className="site-dots"
                      aria-hidden="true"
                      style={{ "--amount": fraction(every) } as React.CSSProperties}
                    />
                    {every}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="site-lab">
          <SignatureMatrix />
          <div className="site-panel site-stack">
            <b>Verify cost on Soroban</b>
            {[
              ["ML-DSA-44", 1574740],
              ["Ed25519", 752576],
            ].map(([name, value]) => (
              <div key={name}>
                <div className="site-between">
                  {name}
                  <code>{value.toLocaleString("en-US")}</code>
                </div>
                <meter
                  min="0"
                  max={1574740}
                  value={value}
                  aria-label={`${name} CPU instructions`}
                />
              </div>
            ))}
            <small>CPU instructions per verification · host 30.0.1</small>
            <Rows
              items={[
                ["Signature", "2,420 B vs 64 B"],
                ["Public key", "1,312 B vs 32 B"],
              ]}
            />
          </div>
        </div>
      </section>
      <section>
        <SectionHeader number="03" eyebrow="Method" title="How we measured it.">
          Reproduce the month-apart test with <code>make eval-crossday</code> and{" "}
          <code>make eval-phase</code>.
        </SectionHeader>
        <Features
          items={[
            [
              "database",
              "Dataset",
              "The public dataset includes EEG from 16 people with sessions about a month apart.",
              "OpenNeuro ds004148",
            ],
            [
              "repeat",
              "Protocol",
              "Enroll on the first visit and test on the return visit. Compare each enrolled person with everyone else.",
              "Held-out recordings",
            ],
            [
              "info-circle",
              "Scope",
              "This small laboratory study measures repeated attempts. Headset performance requires testing with wearers.",
              "Laboratory cap",
            ],
          ]}
        />
      </section>
    </>
  );
}

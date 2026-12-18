import type { EngineEvent } from "@noha/protocol";
import v6 from "../../../../../ml/metrics/muse-v6.json";
import { SignatureMatrix, StatBlock } from "./charts";
import { CodeBlock, FAQItem } from "./controls";
import { Features, LinkButton, Notes, Receipt, Rows, SectionHeader } from "./kit";
import { consoleLink } from "./links";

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
              "Noha processes EEG on your device. The Stellar account receives signed requests.",
              "On device",
            ],
            [
              "lock-keyhole-minimalistic",
              "Fail safe",
              "The account checks for a signed heartbeat within 90 seconds before allowing an owner payment.",
              "Enforced by the account contract",
            ],
            [
              "atom",
              "Post-quantum owner signatures",
              "The account checks an ML-DSA-44 signature for each owner payment.",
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
              "Guarded checks agent spending and revocation on testnet. Its admin factors use software credentials.",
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
          <small>
            Replay features adapted from{" "}
            <a className="site-link" href="https://doi.org/10.5281/zenodo.11493897">
              Richard Sugden’s HEROIC recordings
            </a>{" "}
            · CC BY 4.0 · Wake checks adapted from{" "}
            <a className="site-link" href="https://doi.org/10.18112/openneuro.ds005555.v1.1.3">
              Bitbrain Open Access Sleep by López-Larraz et al.
            </a>{" "}
            · CC0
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
              "Recover the signer",
              "The return recording and device key must recover the signer from enrollment.",
              "On device · EEG match",
            ],
            [
              "eye",
              "Check the instruction",
              "Check the full recipient and amount. Your signature binds both to this payment.",
              "On device · payment review",
            ],
            [
              "atom",
              "Verify the owner signature",
              "The account verifies ML-DSA-44 before it accepts an owner payment.",
              "On chain · signature check",
            ],
            [
              "heart-pulse",
              "Present, and within limits",
              "The account checks the owner’s heartbeat and enforces a separate daily limit for the agent.",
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
                "Weighted model · 0/1,125 other-person signatures observed per lab run",
              ],
              [
                "A recording of your signal",
                "Replay accepts stored EEG. The separate blink trial tests a fresh cue.",
              ],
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
                "A backup is copied",
                "The encrypted file needs its recovery code. Store them separately.",
              ],
            ]}
          />
        </div>
        <LinkButton href={consoleLink("attacks")} icon="test-tube">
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
              "The Weighted model verified 65 to 67 of 75 owner attempts a month later.",
              "The lab model accepted 2 to 3 of 231 other-person attempts on Muse 2. With a signal check, the wearable model accepted 0 of 440 on later visits.",
              "The earlier joint model verified 1 to 3 of 1,125 attempts by other people.",
              "The 61-channel cap accepted 1 of 675 attempts by other people.",
              "The live inlet validates stream metadata. It cannot authenticate a headset.",
              "The wallet matches recorded EEG. A separate blink trial simulates responses.",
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
        "No. It compares features such as the strength of different frequencies on your device.",
      ],
      [
        "Do I need a headset to try it?",
        "No. The testnet wallet uses public Muse 2 recordings. Enroll participant 5 with Visit 2. Unlock with Visit 4. Noha checks a second reading from that visit before signing.",
      ],
      ["Why the name?", "Noha is Arabic for mind or intellect."],
    ],
  ],
  [
    "Security",
    [
      [
        "What happens if I take the headset off?",
        "The local headset trial requires a usable signal. In browser replay, Noha checks public recordings. The contract refuses owner payments when the last signed heartbeat is over 90 seconds old.",
      ],
      [
        "How do I restore my vault?",
        "In Security, export a backup and keep the code separately. In a fresh browser profile, choose Restore backup, select the file and enter the code. Unlock with a later visit of the enrolled participant.",
      ],
      [
        "Is it safe against quantum computers?",
        "The smart account uses ML-DSA-44, a post-quantum signature scheme. The testnet fee payer still uses Ed25519. The Attack Lab simulates its compromise.",
      ],
      [
        "How accurate is it?",
        "The Weighted model verified 65 to 67 of 75 owner attempts and 0 of 1,125 other-person attempts a month after enrollment. The three runs used the same lab recordings. On Muse 2 recordings, 8 of 12 people completed both checks on at least one later visit. The research page reports both wearable studies.",
      ],
    ],
  ],
  [
    "Using it",
    [
      [
        "Can I use real money?",
        "No. The wallet uses Stellar testnet only. You can send up to your available test XLM balance. The helper pays network fees.",
      ],
      [
        "How do I try a testnet payment?",
        "Enroll, unlock and choose Create and fund. In Send, enter a testnet G or C address and amount. Review the payment and choose Approve with EEG. Open History to inspect the receipt.",
      ],
      [
        "Can an AI agent spend for me?",
        "In Agent guardrails, the demo agent can pay only your helper. Its budget resets daily at midnight UTC. Revoking the agent permanently disables those payments.",
      ],
      [
        "Do I need a passkey?",
        "No. Owner payments use ML-DSA-44 and a fresh heartbeat. Revoking the agent uses software admin credentials. A separate local experiment tests browser passkeys.",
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
        <SectionHeader number="01" eyebrow="Quick start" title="One command.">
          Start Docker with Compose, then run this from the repository root. Open the local URL
          printed in the terminal.
        </SectionHeader>
        <div className="site-dev">
          <CodeBlock
            language="Shell"
            code={`make demo

# Without Make, use this instead
# docker compose up`}
          />
          <div className="site-panel site-stack">
            <b>Three modes</b>
            <div className="site-mode">
              <span className="site-tag">REPLAYED · Browser</span>Public EEG features and real
              Stellar testnet transfers.
            </div>
            <div className="site-mode">
              <span className="site-tag">MOCK · Local</span>Run NOHA_MOCK=1 make demo for offline
              controls and simulated payments.
            </div>
            <div className="site-mode">
              <span className="site-tag">LIVE · Local</span>
              <span>Run make live on the host for the Muse headset console over LSL.</span>
            </div>
          </div>
        </div>
      </section>
      <section id="protocol">
        <SectionHeader number="02" eyebrow="Event stream" title="One stream of events.">
          The native research console listens on a local WebSocket. The hosted and Docker wallets
          match recordings and sign directly in the browser.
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
          The browser matches EEG features locally. Stellar receives signatures, heartbeats and
          payments.
        </SectionHeader>
        <div className="site-grid">
          <div className="site-panel site-stack">
            <h3>On your device</h3>
            <Notes>
              {[
                "Signal comparison and payment review",
                "Encrypted storage in IndexedDB",
                "ML-DSA-44 signing",
                "ML-KEM-768 backup and recovery",
              ]}
            </Notes>
          </div>
          <div className="site-panel site-stack">
            <h3>On Stellar testnet</h3>
            <Notes>
              {[
                "ML-DSA-44 verification",
                "A 90-second heartbeat window",
                "A daily agent allowance",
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
  [
    "Weighted model",
    "Current replay model for lab caps · 5 readings",
    "65–67/75",
    "0/1,125",
    "10/15",
  ],
  ["Extended model", "Earlier study · 5 readings", "62–63/75", "0/1,125", "9–10/15"],
  ["Margin model", "Shorter enrollment · 5 readings", "57–58/75", "0/1,125", "9/15"],
  ["Mixed spectral model", "Prior replay · 5 readings", "51–52/75", "0/1,125", "8/15"],
  ["Four channels", "In memory · 3 readings", "31/45", "0/675", "8/15"],
  ["Full cap, 61 channels", "In memory · 3 readings", "33/45", "1/675", "9/15"],
  ["Four channels, sealed", "Earlier joint model · 5 readings", "49–52/75", "1–3/1,125", "6–7/15"],
  ["Four channels, sealed", "Paired model · 5 readings", "46–47/75", "0/1,125", "4–5/15"],
  ["Shape and phase", "Research · 5 readings", "56/75", "2/1,125", "8/15"],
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
          value="0/1,125"
          label="Other-person signatures observed in each run."
          source="Weighted model · 3 runs"
        />
        <StatBlock
          value="65–67/75"
          label="Owner signatures verified a month later."
          source="Weighted model · 5 readings"
        />
        <StatBlock
          value="13–14/15"
          label="Owners who passed both final readings in each run."
          source="Weighted model · Minutes 4 and 5"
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
              Nine trials on
              <br />
              one public cohort.
            </>
          }
        >
          Fifteen of 16 people enrolled. Ranges span three runs on the same recordings. The Weighted
          totals include 1 owner attempt and 14 other-person attempts with unusable signals. Zero
          observed false accepts on these recordings cannot establish zero risk.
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
            <b>Verification cost on Soroban</b>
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
          Run <code>make eval-weighted</code> for the public lab-cap model. Compare the same
          enrollment with <code>make eval-extended</code> and a shorter one with{" "}
          <code>make eval-margin</code>.
        </SectionHeader>
        <Features
          items={[
            [
              "database",
              "Enroll on day one",
              "Weighted uses two sessions. Each includes 120 seconds with eyes open and 120 seconds with eyes closed. Four channels supply eight minutes of EEG.",
              "OpenNeuro ds004148",
            ],
            [
              "repeat",
              "Return a month later",
              "Each of five readings pairs 60 seconds with eyes open and 60 seconds with eyes closed. The vault restores its backup before the fifth reading.",
              "One return visit",
            ],
            [
              "info-circle",
              "Verify signatures",
              "Each run issues fresh keys and tests each enrolled signer against the owner and everyone else. We reused this cohort to compare models.",
              "ML-DSA-44 · lab recordings",
            ],
          ]}
        />
      </section>
      <section>
        <SectionHeader
          number="04"
          eyebrow="Independent recordings"
          title="How well does it travel?"
        >
          All four tests use the same cutoff of 1.35, chosen on a separate group of 16 people.
          Extended and Weighted use the same 24 new participants. Each result covers three runs. The
          original headset transfer recorded false acceptances in every run.
        </SectionHeader>
        <div className="site-grid">
          <article className="site-panel site-stack">
            <small>Dortmund · Longer enrollment</small>
            <h3>Extended</h3>
            <p>Lab cap, five to six calendar years apart. Two owner readings were unusable.</p>
            <Rows
              items={[
                ["Enrolled", "24/24"],
                ["Owner passed", "37–38/48"],
                ["Others passed", "0/1,104"],
                ["Passed both", "18/24"],
              ]}
            />
            <code>make eval-reserved</code>
          </article>
          <article className="site-panel site-stack">
            <small>Dortmund · Longer enrollment</small>
            <h3>Weighted</h3>
            <p>
              Same people, same readings. Both models include 46 unusable other-person attempts.
            </p>
            <Rows
              items={[
                ["Enrolled", "24/24"],
                ["Owner passed", "33–34/48"],
                ["Others passed", "0/1,104"],
                ["Passed both", "14/24"],
              ]}
            />
            <code>make eval-reserved</code>
          </article>
          <article className="site-panel site-stack">
            <small>OpenNeuro ds005385 · Margin</small>
            <h3>Dortmund</h3>
            <p>A separate group with shorter enrollment and a return visit several years later.</p>
            <Rows
              items={[
                ["Enrolled", "23/24"],
                ["Owner passed", "33–37/46"],
                ["Others passed", "0/1,058"],
                ["Passed both", "14–16/23"],
              ]}
            />
            <code>make eval-dortmund</code>
          </article>
          <article className="site-panel site-stack">
            <small>Muse 2 · Margin</small>
            <h3>HEROIC</h3>
            <p>
              Three return days. Totals include 6 unusable owner and 57 unusable other-person
              attempts.
            </p>
            <Rows
              items={[
                ["Enrolled", "7/12"],
                ["Owner passed", "4–5/21"],
                ["Others passed", "2–3/231"],
                ["Passed all three", "0/7"],
              ]}
            />
            <code>make eval-heroic</code>
          </article>
        </div>
      </section>
      <section>
        <SectionHeader
          number="05"
          eyebrow="Muse 2 replay"
          title="Returning home with the headband."
        >
          Twelve people enrolled on Visit 2. Two separate recordings tested unlock and approval on
          each return date, seven to nine days later. Both studies repeated the checks with five
          fresh sets of credentials.
        </SectionHeader>
        <div className="site-grid">
          <article className="site-panel site-stack">
            <small>v3.1 · Two dates for calibration</small>
            <h3>Later visits</h3>
            <p>
              The default model learned from Visits 2 and 3. Eight people passed both checks on a
              later date. Three of the eight with two return dates passed on both.
            </p>
            <Rows
              items={[
                ["Enrolled", "12/12"],
                ["Owner passed", "22/40"],
                ["Others passed", "0/440"],
                ["Visits with both", "11/20"],
              ]}
            />
            <code>make eval-muse-v3-1</code>
          </article>
          <article className="site-panel site-stack">
            <small>v5 · One date for calibration</small>
            <h3>Unlock and sign</h3>
            <p>
              Visit 2 supplied calibration and enrollment. Nine wearers completed a later visit. Six
              passed every available date. These recordings informed development.
            </p>
            <Rows
              items={[
                ["Enrolled", "12/12"],
                ["Owner passed", "26/40"],
                ["Others passed", "0/440"],
                ["Visits with both", "13/20"],
              ]}
            />
            <code>make eval-muse-v5</code>
          </article>
          <article className="site-panel site-stack">
            <small>UNIVERSE · Muse S v6</small>
            <h3>From lab to field</h3>
            <p>
              One lab visit set up each vault. A later field recording supplied separate unlock and
              signing intervals. The local replay uses this fixed calibration group.
            </p>
            <Rows
              items={[
                ["Enrolled", `${v6.field.enrolled}/${v6.field.people}`],
                [
                  "Completed both steps",
                  `${v6.field.verified_pairs_every_run.length}/${v6.field.people}`,
                ],
                [
                  "Held out of v6 development",
                  `${v6.field.held_out_verified}/${v6.field.held_out}`,
                ],
                ["Wrong signatures per run", "0/882"],
              ]}
            />
            <code>make muse-v6-local</code>
          </article>
          <article className="site-panel site-stack">
            <small>Independent Muse 2 recordings · Ahn and Lee</small>
            <h3>Unfamiliar signals</h3>
            <p>
              A shorter clip test exposed five wrong-person signatures on v3. The v3.1 controls
              rejected every tested clip from another wearer. Nine people informed development. The
              other 18 supplied 66 comparison recordings.
            </p>
            <Rows
              items={[
                ["People", "27"],
                ["Recordings", "102"],
                ["Full recording matches", "0/1,224"],
                ["Confirmation matches", "0/792"],
              ]}
            />
            <code>make eval-muse-v3-1</code>
          </article>
        </div>
      </section>
    </>
  );
}

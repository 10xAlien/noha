import { Blink, DefensePath, Signal, SignatureMatrix, StatBlock } from "./charts";
import { PresenceToggle } from "./controls";
import { Hero3D } from "./Hero3D";
import {
  Features,
  Icon,
  LinkButton,
  Notes,
  Receipt,
  Rows,
  SectionHeader,
  TestnetBadge,
} from "./kit";
import { consoleLink, hosted } from "./links";
import { Actions, Site } from "./Site";

export const metadata = { title: "Noha · Your mind is the key" };

function Hero() {
  return (
    <section className="site-intro">
      <div className="site-wrap">
        <div className="site-lead">
          <small>
            <span className="site-tag">
              <Icon name="atom" /> Quantum-safe <code>ML-DSA</code>
            </span>{" "}
            Smart account on Stellar
          </small>
          <h1>
            Your mind
            <br />
            is the key.
          </h1>
          <p>
            Enroll with one day’s brain signal. Unlock on a later visit and use a separate reading
            to sign a payment locally.{" "}
            {hosted
              ? "Replay recorded band power with simulated payments in your browser."
              : "Try public EEG recordings without a headset."}
          </p>
          <Actions />
        </div>
        <div className="site-visual">
          <Hero3D interactive />
          <small>● Move your pointer to tilt the four signal rings.</small>
        </div>
        <small className="site-facts">
          ML-DSA-44 signatures <span /> 90 s presence window <span /> Stellar testnet
        </small>
        <a href="#problem" className="site-scroll">
          Scroll
        </a>
      </div>
    </section>
  );
}

function AttackLab() {
  return (
    <section className="site-stack">
      <SectionHeader number="08" eyebrow="Attack Lab" title="Try to break it.">
        In the connected demo, each check submits a separate transfer on Stellar testnet. The
        receipt shows whether the contract accepted it.
      </SectionHeader>
      <div className="site-lab">
        <div className="site-panel site-stack">
          <div className="site-between">
            <div>
              <small>Attack Lab</small>
              <h3>Explore the controls</h3>
            </div>
            <LinkButton href={consoleLink("attacks")} icon="test-tube">
              Open the lab
            </LinkButton>
          </div>
          <div className="site-checks">
            {[
              ["user-cross", "Impostor", "Local"],
              ["repeat", "Repeated timestamps", "Local"],
              ["soundwave", "Flat signal", "Local"],
              ["pulse", "Edited signal", "Local"],
              ["lock-keyhole-minimalistic", "Locked device", "Local"],
              ["database", "Modified helper", "Local"],
              ["pen-new-square", "Damaged signature", "Testnet"],
              ["history", "Signature replay", "Testnet"],
              ["stopwatch", "Stale heartbeat", "Testnet"],
              ["atom", "Quantum break", "Simulated"],
            ].map(([icon, label, detail]) => (
              <p key={label}>
                <Icon name={icon} />
                {label}
                <small>{detail}</small>
              </p>
            ))}
          </div>
          <div>
            <div className="site-between">
              <span>Testnet · Damaged signature</span>
              <small>Stopped by the account contract</small>
            </div>
            <DefensePath />
          </div>
        </div>
        <Features
          items={[
            [
              "pen-new-square",
              "Damaged signature",
              "A modified signature reached the account contract. The contract rejected it.",
              <Receipt key="invalid" kind="invalid" />,
            ],
            [
              "stopwatch",
              "Stale heartbeat",
              "A payment arrived 100 seconds after the last heartbeat. The contract refused it.",
              <Receipt key="expired" kind="expired" />,
            ],
            [
              "user-cross",
              "Impostor",
              "The Weighted model accepted 0 of 1,125 other-person attempts in each run. The earlier joint model accepted one to three.",
              "OpenNeuro ds004148 · 16 people",
            ],
          ]}
        />
      </div>
    </section>
  );
}
function Sources() {
  const facts = [
    ["EEG signal", "Replayed", "Public HEROIC Muse 2 recordings"],
    ["Unlock", "Local", "Return EEG must recover the enrolled signer"],
    ["Blink trial", "Simulated", "A separate PhysioNet trial supplies blink responses"],
    ["Key and signature", "Local", "BCH recovery and ML-DSA-44 signing"],
    ["Testnet payment", "Opt in", "A signed heartbeat and up to 1 test XLM"],
    ["Attack Lab", "Controls", "Local checks and disposable testnet transfers"],
    ["Quantum break", "Simulated", "The fee payer is assumed compromised"],
    ["Passkey", "Optional", "Adds a second factor above 100 local XLM"],
  ];
  return (
    <section className="site-stack site-sources">
      <SectionHeader
        center
        number="09"
        eyebrow="Honest by default"
        title="What’s real, what’s replayed."
      >
        The console labels each source. Here’s what runs in the demo, on the test network and in the
        local tests.
      </SectionHeader>
      <div className="site-panel">
        {facts.map(([name, kind, detail]) => (
          <div key={name}>
            <b>{name}</b>
            <span>
              <Icon name={kind === "Simulated" ? "test-tube" : "check-circle"} />
              {kind}
            </span>
            <p>{detail}</p>
          </div>
        ))}
      </div>
      <a className="site-ghost" href={consoleLink("transparency")}>
        <Icon name="chart-2" /> See the evidence
      </a>
    </section>
  );
}

export default function Home() {
  return (
    <Site>
      <Hero />
      <div className="site-wrap site-sections">
        <section id="problem" className="site-stack">
          <SectionHeader
            number="01"
            eyebrow="The problem"
            title="Faces can be faked. Keys can be broken."
          >
            A copied face can look convincing. A stolen signing key can move money. Noha checks the
            signal, the signature and the account rules separately.
          </SectionHeader>
          <Features
            items={[
              [
                "face-scan-circle",
                "Faces and voices can be cloned",
                "Noha checks each payment with a different reading from the one that opened the vault.",
                "→ A separate reading for approval",
              ],
              [
                "key-minimalistic",
                "Keys get phished",
                "A leaked signing key can authorize a transfer. The contract checks the amount and the last heartbeat too.",
                "→ Limits checked on Stellar",
              ],
              [
                "atom",
                "Signatures change over time",
                "Noha uses a post-quantum signature for the smart account. A separate key pays the network fee.",
                "→ ML-DSA-44 · FIPS 204",
              ],
            ]}
          />
        </section>
        <section className="site-split" id="signal">
          <div className="site-stack">
            <SectionHeader number="02" eyebrow="The signal" title="One signal, read four ways.">
              A headband reads four channels, two over your forehead and two behind your ears. Noha
              compares a new reading with your enrolled signal.
            </SectionHeader>
            <Notes>
              {[
                "The raw signal stays on your device.",
                "Use a local LSL stream or replay a public recording.",
              ]}
            </Notes>
          </div>
          <Signal />
        </section>
        <section className="site-stack">
          <SectionHeader
            center
            number="03"
            eyebrow="Identity and presence"
            title={
              <>
                Can you unlock it?
                <br />
                Are you here?
              </>
            }
          >
            The wallet checks your return recording against enrollment. A separate trial tests how a
            blink response can follow an unpredictable cue.
          </SectionHeader>
          <div className="site-grid site-factor">
            <div className="site-panel">
              <div>
                <small>Weighted model</small>
                <h3>Is it you?</h3>
              </div>
              <div className="site-score">
                <strong>13–14/15</strong>Passed both
              </div>
              <p>
                A month later, 13 to 14 of 15 enrolled owners passed both final readings. The range
                spans three runs on the same recordings.{" "}
                <a href="/site/research" className="site-link">
                  Compare all studies
                </a>
                .
              </p>
            </div>
            <div className="site-panel">
              <div>
                <small>Blink trial</small>
                <h3>Are you here?</h3>
              </div>
              <Blink />
              <p>
                The trial checks three cues in 4.5 seconds. The simulated response shows how the
                detector works. Recorded EEG cannot establish live presence.
              </p>
            </div>
          </div>
        </section>
        <section className="site-split reverse">
          <div className="site-stack">
            <SectionHeader
              number="04"
              eyebrow="Quantum-safe"
              title={
                <>
                  Signed with
                  <br />
                  ML-DSA-44.
                </>
              }
            >
              Noha signs with ML-DSA-44, a post-quantum signature scheme in FIPS 204. The Stellar
              smart account checks that signature before it accepts a transfer.
            </SectionHeader>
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
          <SignatureMatrix />
        </section>
        <section className="site-stack">
          <SectionHeader
            center
            number="05"
            eyebrow="Present to pay"
            title={
              <>
                No more heartbeats.
                <br />
                Spending stops.
              </>
            }
          >
            The mock session locks on headset removal. On Stellar, the account checks for a
            heartbeat within 90 seconds. Toggle either example to compare.
          </SectionHeader>
          <div className="site-grid">
            <PresenceToggle initial />
            <PresenceToggle initial={false} />
          </div>
        </section>
        <section className="site-stack">
          <SectionHeader
            number="06"
            eyebrow="Limits"
            title={
              <>
                Your rules,
                <br />
                enforced on chain.
              </>
            }
          >
            A spending cap lives in the account contract. The contract checks how much the account
            has already spent in this period before every transfer.
          </SectionHeader>
          <div className="site-panel site-stack">
            <div className="site-between">
              <div>
                <small>Testnet receipt · 26</small>
                <h3>1 XLM requested</h3>
              </div>
              <TestnetBadge />
            </div>
            <div className="site-lab">
              <div className="site-gauge">
                <div className="site-between">
                  Signature rejected
                  <Receipt kind="invalid" />
                </div>
                <meter min="0" max="1" value="0" aria-label="Transferred amount" />
                <small>0 XLM transferred</small>
              </div>
              <Notes>
                {[
                  "The account contract checks every payment.",
                  "Spending needs a fresh heartbeat.",
                  "The testnet walkthrough sends up to 1 test XLM to the reviewed account.",
                ]}
              </Notes>
            </div>
          </div>
        </section>
        <section className="site-split reverse">
          <SectionHeader
            number="07"
            eyebrow="Agents"
            title={<>Let an agent spend. Within reason.</>}
          >
            Give an agent a small budget. A request above the budget waits for the account owner to
            approve it.
          </SectionHeader>
          <div className="site-panel site-stack">
            <div className="site-between">
              <div>
                <small>Guarded account</small>
                <h3>Agent budget</h3>
              </div>
              <span className="site-tag">Local ledger</span>
            </div>
            <div className="site-request">
              <h3>Over budget</h3>
              <p>The owner reviews the merchant and the amount.</p>
              <LinkButton icon="branching-paths-up" href={consoleLink("agents")} primary>
                Review agent requests
              </LinkButton>
            </div>
            <Rows
              items={[
                ["Within allowance", "Agent can sign"],
                ["Over budget", "Owner approval"],
                ["Unknown merchant", "Refused"],
              ]}
            />
            <small>
              Enroll to see the sample order. Run make proof-agent to check the local contract.
            </small>
          </div>
        </section>
        <AttackLab />
        <Sources />
      </div>
    </Site>
  );
}

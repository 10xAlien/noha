import type { ReactNode } from "react";
import { MiniTraces, Print } from "./art";
import { Icon, receipts, Tx } from "./kit";
import { consoleLink, hosted } from "./links";
import { signature, signatureTx } from "./signature";
import "./sections.css";

// Sections shared by the landing and the pages. Screens drawn here are illustrations of the
// wallet, not the wallet; every link to a working flow opens the wallet itself.

function Result({ children, wide = false }: { children: ReactNode; wide?: boolean }) {
  return (
    <p className={wide ? "result result--wide" : "result"}>
      <span className="mono">Result</span> {children}
    </p>
  );
}
function StepText({
  n,
  label,
  title,
  children,
}: {
  n: number;
  label: string;
  title: string;
  children: ReactNode;
}) {
  return (
    <div className="step__text" data-reveal>
      <p className="step__no" aria-hidden="true">
        0{n}
      </p>
      <p className="step__label mono">{label}</p>
      <h3 className="step__title">{title}</h3>
      {children}
    </div>
  );
}

/** The six steps of the testnet wallet, from enrollment to recovery. */
export function Flow({ head = true, rail }: { head?: boolean; rail?: ReactNode }) {
  return (
    <section
      className="flow theme-light"
      id="flow"
      aria-labelledby={head ? "flow-title" : undefined}
      aria-label={head ? undefined : "Six steps"}
    >
      <div className="wrap">
        {rail}
        {head && (
          <header className="flow__head" data-reveal>
            <p className="kicker mono">How it works · the testnet wallet in six steps</p>
            <h2 className="flow__title" id="flow-title">
              From a brain signal to a signed payment.
            </h2>
            <div className="flow__intro">
              <p>
                Follow two public visits from enrollment to a verified Stellar testnet payment.
                Matching and signing run in your browser.
              </p>
              <p className="flow__demo mono">
                <a href={consoleLink("onboarding")}>
                  {hosted ? "Use the real flow in the demo" : "Use the real flow in the wallet"}
                  <Icon name="arrow-right" />
                </a>
              </p>
            </div>
          </header>
        )}
        <ol className="steps">
          <li className="step step--enroll" id="step-1" data-step>
            <StepText n={1} label="Enroll" title="Noha learns how your signal looks.">
              <p>
                Open the testnet wallet. Choose participant 5 and Visit 2, then select Enroll. The
                browser saves two sets of features from that recording.
              </p>
              <dl className="specs">
                <div>
                  <dt>Study</dt>
                  <dd>HEROIC</dd>
                </div>
                <div>
                  <dt>Headband</dt>
                  <dd>Muse 2</dd>
                </div>
                <div>
                  <dt>Electrodes</dt>
                  <dd>AF7 · AF8 · TP9 · TP10</dd>
                </div>
                <div>
                  <dt>Readings</dt>
                  <dd>Visit 2 A and B</dd>
                </div>
              </dl>
              <Result>The local vault encrypts your enrollment and a random signing key.</Result>
            </StepText>
            <figure className="step__figure" data-reveal>
              <div
                className="device"
                role="img"
                aria-label="Illustration of the enrollment screen: participant 5, visit 2, four channel traces and an Enroll action."
              >
                <div className="device__bar">
                  <span className="mono">Enroll the owner</span>
                </div>
                <p className="device__meta mono">
                  HEROIC · Muse 2 · <span className="nowrap">Participant 5</span> ·{" "}
                  <span className="nowrap">Visit 2</span>
                </p>
                <MiniTraces />
                <div className="device__row">
                  <span className="chip mono">Reading A</span>
                  <span className="chip mono">Reading B</span>
                  <span className="fake-button" aria-hidden="true">
                    Enroll
                  </span>
                </div>
              </div>
            </figure>
          </li>

          <li className="step step--unlock" id="step-2" data-step>
            <StepText n={2} label="Unlock" title="A matching visit unlocks the key.">
              <p>
                Choose Visit 4 from the same participant. Noha checks reading A against both
                enrollment readings and checks wake evidence from a separate recording.
              </p>
            </StepText>
            <figure
              className="prints"
              aria-label="Illustration: the enrolled signal next to two later readings, one ring per channel."
              data-reveal
            >
              <div className="prints__pair">
                <div className="print print--owner">
                  <Print who="owner" />
                  <p className="print__who mono">Same person, later visit</p>
                  <p className="print__verdict">Unlocks.</p>
                </div>
                <div className="print print--other">
                  <Print who="other" />
                  <p className="print__who mono">Someone else</p>
                  <p className="print__verdict">Stays locked.</p>
                </div>
              </div>
            </figure>
            <ol className="chain mono" aria-label="Checks in order" data-reveal>
              <li>Signal</li>
              <li>Identity</li>
              <li>Key</li>
            </ol>
            <Result wide>
              Unlocking restores access to the same signer until you sign out or reload.
            </Result>
          </li>

          <li className="step step--create" id="step-3" data-step>
            <StepText n={3} label="Create" title="Create a testnet account.">
              <p>
                Set your daily agent allowance. Choose Create and fund to deploy your smart account.
                Friendbot funds a helper that deposits 10 test XLM.
              </p>
            </StepText>
            <dl className="sheet" data-reveal>
              {[
                ["Network", "Stellar testnet"],
                ["Initial transfer", "10 test XLM"],
                ["Signing key", "ML-DSA-44"],
                ["Network fees", "Disposable Ed25519 account"],
              ].map(([name, value]) => (
                <div className="sheet__cell" key={name}>
                  <dt className="mono">{name}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
            <Result wide>
              Receive shows the account address and QR code. History links to the funding receipt.
            </Result>
          </li>

          <li className="step step--sign" id="step-4" data-step>
            <StepText n={4} label="Sign" title="The key signs the payment.">
              <p>
                Choose Send, enter the recipient and amount, then review. Approve with EEG checks
                reading B and the wake evidence before signing a heartbeat and the transfer.
              </p>
            </StepText>
            <figure className="step__figure step__figure--review" data-reveal>
              <div
                className="device device--review"
                role="img"
                aria-label="Illustration of the payment review: 1.00 XLM from CBDW…ZKEY to GDJF…HHRY, approved with EEG."
              >
                <div className="device__bar">
                  <span className="mono">Review payment</span>
                </div>
                <p className="device__amount">
                  1.00 <span>XLM</span>
                </p>
                <dl className="device__rows mono">
                  {[
                    ["From", "CBDW…ZKEY"],
                    ["To", "GDJF…HHRY"],
                    ["Ledger", "6,288,255"],
                    ["Network", "Stellar testnet"],
                  ].map(([name, value]) => (
                    <div key={name}>
                      <dt>{name}</dt>
                      <dd>{value}</dd>
                    </div>
                  ))}
                </dl>
                <span className="fake-button fake-button--wide" aria-hidden="true">
                  Approve with EEG
                </span>
              </div>
              <figcaption className="mono">
                Values from an archived testnet payment in which the wallet returned one test XLM to
                the payer. <Tx id={receipts.payment} />
              </figcaption>
            </figure>
            <figure className="sigwall" data-reveal>
              <div className="sigwall__text mono" aria-hidden="true">
                {signature}
              </div>
              <figcaption>
                <p className="sigwall__size">
                  <span>2,420</span> bytes
                </p>
                <p>
                  A real ML-DSA-44 signature from Stellar testnet, shown as base64. Ed25519 uses 64
                  bytes. The smart account verifies it before it accepts the transfer.
                </p>
                <p className="mono">
                  <Tx id={signatureTx}>Testnet tx</Tx>
                </p>
              </figcaption>
            </figure>
            <Result wide>The wallet returned one test XLM to the payer.</Result>
          </li>

          <li className="step step--present" id="step-5" data-step>
            <StepText n={5} label="Heartbeat" title="A heartbeat opens owner payments.">
              <p>
                A signed heartbeat starts a 90-second spending window on Stellar. Each owner payment
                requests a new heartbeat. An idle wallet sends none. The wake check before it
                replays a recorded sample, so it says nothing about you now. The agent’s own
                payments need no heartbeat.
              </p>
            </StepText>
            <p className="window__big" aria-hidden="true">
              90<span>s</span>
            </p>
            <figure className="window" data-reveal>
              <div
                className="window__track"
                role="img"
                aria-label="Diagram: a signed heartbeat opens a 90-second window for owner payments; after 90 seconds the window is closed."
              >
                <div className="window__open">
                  <span className="mono">Owner payments open</span>
                </div>
                <div className="window__closed">
                  <span className="mono">Closed</span>
                </div>
                <span className="window__beat" aria-hidden="true" />
                <ol className="window__ticks mono" aria-hidden="true">
                  <li>0 s</li>
                  <li>30 s</li>
                  <li>60 s</li>
                  <li>90 s</li>
                </ol>
              </div>
              <figcaption className="mono">
                Diagram. Try “Stale heartbeat” in the Attack Lab to check expiry.
              </figcaption>
            </figure>
            <Result wide>A valid signature alone cannot extend the window on a transfer.</Result>
          </li>

          <li className="step step--recover" id="step-6" data-step>
            <StepText n={6} label="Recover" title="Restore the local signer.">
              <p>
                In Security, choose Export backup. Save the recovery code separately from the
                encrypted file. In an empty browser profile, select Restore backup and supply both.
              </p>
            </StepText>
            <figure className="equation" aria-label="Restoring requires three things" data-reveal>
              <div className="term">
                <span className="mono">File</span>
                <strong>Encrypted backup</strong>
                <small className="mono">ML-KEM-768</small>
              </div>
              <span className="op" aria-hidden="true">
                +
              </span>
              <div className="term">
                <span className="mono">Kept apart</span>
                <strong>Recovery code</strong>
                <small className="mono">Store separately</small>
              </div>
              <span className="op" aria-hidden="true">
                +
              </span>
              <div className="term">
                <span className="mono">Later recording</span>
                <strong>Matching reading</strong>
                <small className="mono">For unlock</small>
              </div>
              <span className="op op--eq" aria-hidden="true">
                =
              </span>
              <div className="term term--result">
                <span className="mono">Back</span>
                <strong>Your signer</strong>
                <small className="mono">ML-DSA-44</small>
              </div>
            </figure>
            <Result wide>The vault checks the restored signer on a fresh unlock.</Result>
          </li>
        </ol>
      </div>
    </section>
  );
}

const checks = [
  [
    "device",
    "Recover the signer",
    "The return recording and device key must recover the signer from enrollment.",
    "EEG match",
  ],
  [
    "device",
    "Check the instruction",
    "Check the full recipient and amount. Your signature binds both to this payment.",
    "Payment review",
  ],
  [
    "chain",
    "Verify the owner signature",
    "The account verifies the owner’s signature before it accepts a payment.",
    "ML-DSA-44",
  ],
  [
    "chain",
    "Check the heartbeat",
    "The account refuses an owner payment without a signed heartbeat from the last 90 seconds.",
    "90-second window",
  ],
];

/** Two checks on the device, two in the account contract, then the agent's spending rules. */
export function Checks({ kicker = "Security" }: { kicker?: string }) {
  return (
    <section className="checks theme-dark" id="checks" aria-labelledby="checks-title">
      <div className="wrap">
        <header className="checks__head" data-reveal>
          <p className="kicker mono">{kicker}</p>
          <h2 className="checks__title" id="checks-title">
            Four checks on owner payments.
          </h2>
          <p className="checks__intro">
            Each check can stop a payment you approve. Two run on your device and two run inside the
            account contract on Stellar testnet. The software is unaudited.
          </p>
        </header>
        <div className="lanes" data-reveal>
          <p className="lane-label lane-label--device mono">On your device</p>
          <p className="lane-label lane-label--chain mono">On Stellar testnet</p>
          <ol className="lane-steps">
            {checks.map(([where, name, body, tag], i) => (
              <li className={`check check--${where}`} key={name}>
                <span className="check__no mono">{i + 1}</span>
                <h3>{name}</h3>
                <p>{body}</p>
                <span className="check__tag mono">{tag}</span>
              </li>
            ))}
          </ol>
        </div>
        <div className="rules" data-reveal>
          <div className="rules__text">
            <h3 className="rules__title">Your rules, enforced on chain.</h3>
            <p>
              Choose a daily allowance for one agent and one merchant when you create the account.
              The agent pays with its own key and needs no heartbeat. The contract checks the
              merchant, the expiry and what the agent already spent that day. Your own payments can
              use the full balance.
            </p>
            <p className="rules__link mono">
              <a href={consoleLink("agents")}>
                Open agent guardrails
                <Icon name="arrow-right" />
              </a>
            </p>
          </div>
          <dl className="rules__table">
            {[
              ["Within allowance", "Pays without a heartbeat"],
              ["Over budget", "Requires owner approval"],
              ["Unknown merchant", "Refused"],
              ["After revocation", "Refused permanently"],
            ].map(([name, value]) => (
              <div key={name}>
                <dt>{name}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </section>
  );
}

type Scope = "Local" | "Testnet" | "Simulated" | "Replayed";
const scopeClass: Record<Scope, string> = {
  Local: "scope scope--local",
  Testnet: "scope scope--testnet",
  Simulated: "scope scope--sim",
  Replayed: "scope scope--replayed",
};
export function ScopeTag({ scope }: { scope: Scope }) {
  return <span className={scopeClass[scope]}>{scope}</span>;
}

const attacks: [string, ReactNode, string, Scope][] = [
  [
    "Impostor",
    "Another participant’s recording tries to open the vault. The match fails.",
    "Identity",
    "Local",
  ],
  [
    "Replayed EEG",
    "The enrollment recording comes back as a new reading. The browser rejects it.",
    "Identity",
    "Local",
  ],
  [
    "Synthetic EEG",
    "A zero feature vector stands in for a brain signal. The browser rejects it.",
    "Sensor",
    "Local",
  ],
  [
    "Edited signal",
    "Reordered features pose as a fresh reading. The browser rejects them.",
    "Sensor",
    "Local",
  ],
  [
    "Locked device",
    "A payment arrives after the vault locks. The vault refuses to sign.",
    "Key",
    "Local",
  ],
  [
    "Helper integrity",
    "Someone changes the encrypted record on the device. The browser rejects it.",
    "Key",
    "Local",
  ],
  [
    "Forged signature",
    <>
      An altered ML-DSA signature reaches Stellar. The verifier rejects it.{" "}
      <Tx id={receipts.invalid} className="receipt mono">
        Refused · tx
      </Tx>
    </>,
    "Account",
    "Testnet",
  ],
  [
    "Signature replay",
    "A second invocation reuses authorization that was already consumed. It fails.",
    "Account",
    "Testnet",
  ],
  [
    "Stale heartbeat",
    <>
      A signed transfer arrives outside the 90-second window. The contract refuses it.{" "}
      <Tx id={receipts.expired} className="receipt mono">
        Expired · tx
      </Tx>
    </>,
    "Account",
    "Testnet",
  ],
  [
    "Quantum break",
    "An attacker controls the fee payer. That key alone can’t authorize a wallet payment.",
    "Account",
    "Simulated",
  ],
];

/** The ten attacks in the Attack Lab, where each one stops and where it runs. */
export function Lab() {
  return (
    <section className="lab theme-dark" id="attack-lab" aria-labelledby="lab-title">
      <div className="wrap">
        <header className="lab__head" data-reveal>
          <p className="kicker mono">Attack Lab</p>
          <h2 className="lab__title" id="lab-title">
            Don’t trust us. Attack it.
          </h2>
          <p className="lab__intro">
            Six attacks are refused in your browser. Three are real attempts against your own
            testnet account. One is simulated. All ten leave a failed testnet transaction, which
            shows that Stellar refused it, not why.
          </p>
          <a className="button button--primary" href={consoleLink("attacks")}>
            Open the Attack Lab
            <Icon name="arrow-right" />
          </a>
        </header>
        <table className="attacks" data-reveal>
          <caption className="sr-only">
            The ten attacks in the Attack Lab, where each one stops, and where it runs
          </caption>
          <thead className="mono">
            <tr>
              <th scope="col">No.</th>
              <th scope="col">Attack</th>
              <th scope="col">What happens</th>
              <th scope="col">Stops at</th>
              <th scope="col">Runs</th>
            </tr>
          </thead>
          <tbody>
            {attacks.map(([name, body, stop, scope], i) => (
              <tr key={name}>
                <td className="mono">{String(i + 1).padStart(2, "0")}</td>
                <th scope="row">{name}</th>
                <td>{body}</td>
                <td className="mono">{stop}</td>
                <td>
                  <ScopeTag scope={scope} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

const sources: [string, Scope, string][] = [
  ["EEG signal", "Replayed", "Public HEROIC Muse 2 recordings"],
  ["Unlock", "Local", "A later recording unlocks the enrolled signer"],
  [
    "Wake check",
    "Replayed",
    "80 seconds from BOAS participant 8, a different person in a sleep study",
  ],
  ["Key and signature", "Local", "A random ML-DSA-44 key in an encrypted vault"],
  ["Owner payment", "Testnet", "A signed heartbeat and any amount up to the balance"],
  [
    "Agent payment",
    "Testnet",
    "One merchant and a daily limit until it expires. Needs no heartbeat",
  ],
  ["Attack Lab", "Testnet", "Local checks and real testnet refusal receipts"],
  ["Quantum break", "Simulated", "The fee payer is assumed compromised"],
  ["Admin factors", "Simulated", "Software credentials authorize agent revocation"],
];

/** Where each part of the wallet comes from, and what the tests do not show. */
export function Honest() {
  return (
    <section className="honest theme-light" id="honest" aria-labelledby="honest-title">
      <div className="wrap">
        <header className="honest__head" data-reveal>
          <p className="kicker mono">Honest by default</p>
          <h2 className="honest__title" id="honest-title">
            What’s real, what’s replayed.
          </h2>
          <p>
            The wallet labels every source. The demo replays public recordings. A native mode reads
            a Muse S Athena over a local LSL stream; physical headset validation is still open.
          </p>
        </header>
        <table className="sources" data-reveal>
          <caption className="sr-only">Where each part of the wallet comes from</caption>
          <thead className="mono">
            <tr>
              <th scope="col">Part</th>
              <th scope="col">Source</th>
              <th scope="col">Detail</th>
            </tr>
          </thead>
          <tbody>
            {sources.map(([name, scope, detail]) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                <td>
                  <ScopeTag scope={scope} />
                </td>
                <td>{detail}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="limits" data-reveal>
          <h3 className="limits__title">What the tests show, and what they don’t.</h3>
          <ul className="limits__list">
            <li>
              With a lab cap, the Weighted model verified 65 to 67 of 75 owner attempts and 0 of
              1,125 other-person attempts a month after enrollment. The three runs used the same
              recordings of 16 people.
            </li>
            <li>
              On Muse 2 recordings, 8 of 12 people completed both checks on at least one later
              visit. The wallet offers only visits that succeeded. With a Muse S, 3 of 21 people
              completed both checks on both dates.
            </li>
            <li>
              The wallet matches recorded EEG. The live inlet validates stream metadata; it cannot
              authenticate a headset.
            </li>
            <li>
              The testnet fee payer still uses Ed25519. The Attack Lab simulates its compromise.
            </li>
            <li>The software is unaudited and runs on Stellar testnet only.</li>
          </ul>
          <p className="mono">
            <a href="/site/research">
              Read the research
              <Icon name="arrow-right" />
            </a>
          </p>
        </div>
      </div>
    </section>
  );
}

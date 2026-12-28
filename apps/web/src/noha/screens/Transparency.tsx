/* The one page for every disclaimer. It is paper, not black, and nothing on it is repeated anywhere else. */
import { pitchDeck } from "@/app/site/links";
import { VERIFIER } from "../facts";
import { contractLink } from "../format";
import { cx, type Part, shown, sweep } from "../view";

type Source = "Replayed" | "Local" | "Testnet" | "Simulated" | "Drawn";
const MARK: Record<Source, string> = {
  Testnet: "net2",
  Simulated: "sim",
  Replayed: "rep",
  Local: "",
  Drawn: "sim",
};

const SOURCES: [part: string, source: Source, detail: string][] = [
  ["EEG signal", "Replayed", "Public HEROIC recordings, made with a Muse 2 headband"],
  ["Unlock", "Local", "Reading A of a later visit opens the vault, reading B authorizes signing"],
  [
    "Wake check",
    "Replayed",
    "80 seconds from BOAS participant 8, a different person in a sleep study",
  ],
  ["Rings and traces", "Drawn", "An illustration for each participant and visit, not raw EEG"],
  ["Key and signature", "Local", "A random ML-DSA-44 key in an encrypted vault"],
  [
    "Owner payment",
    "Testnet",
    "Rechecks the recording and signs a new heartbeat, good for 90 seconds",
  ],
  [
    "Agent payment",
    "Testnet",
    "One merchant and a daily limit until it expires. Needs no heartbeat",
  ],
  [
    "Attack Lab",
    "Testnet",
    "The first six run in this browser. Their receipts show that Stellar refuses an unsigned transaction",
  ],
  ["Quantum break", "Simulated", "The fee payer is assumed compromised"],
  ["Admin factors", "Simulated", "A software assertion and guardian key authorize revocation"],
];

const LIMITS = [
  "Public recordings can be replayed by anyone with access to this browser. They cannot prove physical presence.",
  "The examples in this demo were selected for successful returns.",
  "With a lab cap, the Weighted model verified 65 to 67 of 75 owner attempts and 0 of 1,125 other-person attempts a month after enrollment. The same 16 people supplied every attempt.",
  "On Muse 2 recordings, 8 of 12 people completed both checks on at least one later visit. With a Muse S, 3 of 21 did so on both dates.",
  "The live inlet checks stream metadata. It cannot authenticate a headset.",
  "The testnet fee payer still uses Ed25519.",
];

const MORE: [name: string, href: string][] = [
  ["Features and credits", "/evidence/replay-v1.json"],
  ["Original v4.2 study", "/evidence/muse-v4.2.json"],
  ["Research", "/site/research"],
  ["Pitch deck", pitchDeck],
  ["About Noha", "/site/about#credits"],
];

export function Transparency({ d, s }: Part) {
  const way = sweep(s, "transparency");
  if (!shown(s, "transparency") && !s.over) return null;
  const { unlocked, enrolled, visit, day, payer } = s.data;
  const verifier = s.data.verifier || VERIFIER;
  return (
    <>
      <section
        className={cx("real", s.over || (way === "in" ? "open" : way === "out" ? "shut" : ""))}
        aria-label="What’s real, what’s replayed"
      >
        <div className="real-top">
          <h2 className="head">
            What’s real,
            <br />
            what’s replayed.
          </h2>
          <p>
            Noha is a demo on Stellar testnet. The software is unaudited and moves no real funds.
          </p>
        </div>
        <table>
          <thead>
            <tr>
              <th scope="col" style={{ width: "26%" }}>
                Part
              </th>
              <th scope="col" style={{ width: "19%" }}>
                Source
              </th>
              <th scope="col" style={{ width: "55%" }}>
                Detail
              </th>
            </tr>
          </thead>
          <tbody>
            {SOURCES.map(([part, source, detail]) => (
              <tr key={part}>
                <th scope="row">{part}</th>
                <td>
                  <span className={cx("runs", MARK[source])}>{source}</span>
                </td>
                <td>{detail}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="real-two">
          <h3>What the tests show, and what they don’t.</h3>
          <ul>
            {LIMITS.map((l) => (
              <li key={l}>{l}</li>
            ))}
          </ul>
        </div>
        <div className="real-two">
          <h3>Verify it yourself.</h3>
          <dl>
            {unlocked && (
              <div className="fact">
                <dt>This session</dt>
                <dd className="t">
                  Participant {enrolled}, Visit {visit}, {day} days after enrollment
                </dd>
              </div>
            )}
            <div className="fact">
              <dt>Replay asset, SHA-256</dt>
              <dd>{d.wallet.replay}</dd>
            </div>
            <div className="fact">
              <dt>On-chain ML-DSA verifier</dt>
              <dd>
                <a href={contractLink(verifier)} target="_blank" rel="noreferrer">
                  {verifier}
                </a>
              </dd>
            </div>
            {payer && (
              <div className="fact">
                <dt>Fee payer</dt>
                <dd>{payer}</dd>
              </div>
            )}
          </dl>
        </div>
        <p className="real-f mono">
          {MORE.map(([name, url]) => (
            <a key={url} href={url} target="_blank" rel="noreferrer">
              {name}
            </a>
          ))}
        </p>
      </section>
      {s.over === "open" && (
        <button type="button" className="close" onClick={d.closePaper}>
          Close
        </button>
      )}
    </>
  );
}

/* The right-hand pill (landing links, then the three steps), the dashboard's top line and Judge Mode. */
import { isApp, type Screen } from "../poses";
import { TOUR } from "../tour";
import { cx, group, type Links, type Part } from "../view";
import { Arrow } from "./icons";
import { Ledger } from "./Ledger";

const STEPS = ["Enroll", "Unlock", "Create"];
const STEP: Partial<Record<Screen, number>> = { enroll: 0, restore: 0, unlock: 1, create: 2 };

/** On the landing page this pill waits, unseen, right under the page's own: both hold the same links. */
export function Nav({ d, s, links }: Part & { links: Links }) {
  const landing = s.screen === "landing";
  const now = STEP[s.screen] ?? -1;
  return (
    <nav
      className="nav"
      aria-label={landing ? "Main" : "Setup"}
      ref={(el) => {
        d.nav = el;
      }}
    >
      <div className="nav-in mono">
        {landing ? (
          <>
            <a href={links.how}>How it works</a>
            <a href={links.security}>Security</a>
            <a className="start" href={links.start}>
              <span className="long">{links.label}</span>
              <span className="short" aria-hidden="true">
                {links.short}
              </span>
              <Arrow />
            </a>
          </>
        ) : (
          <>
            <ol className="steps">
              {STEPS.map((name, i) => (
                <li
                  key={name}
                  className={i === now ? "now" : i < now ? "done" : ""}
                  aria-current={i === now ? "step" : undefined}
                >
                  <i />
                  {name}
                </li>
              ))}
            </ol>
            <button type="button" className="ghost jm" onClick={d.judge}>
              Judge Mode
            </button>
          </>
        )}
      </div>
    </nav>
  );
}

const TITLES: Partial<Record<Screen, string>> = {
  wallet: "Wallet",
  send: "Send",
  review: "Send",
  sent: "Send",
  receive: "Receive",
  history: "History",
  security: "Security",
  agent: "Agent guardrails",
  lab: "Attack Lab",
  transparency: "Transparency",
};

export function TopBar({ d, s }: Part) {
  const rail = group(s, isApp);
  if (!rail.on) return null;
  const before = s.prev && TITLES[s.prev];
  const now = TITLES[s.screen] ?? before;
  const changing = !!before && before !== now;
  const who = s.data.enrolled ?? s.person;
  return (
    <div className={cx("top", rail.cls)}>
      {changing && (
        <span key={before} className="title out" aria-hidden="true">
          {before}
        </span>
      )}
      <h1 key={now} className={cx("title", changing && "in")} tabIndex={-1}>
        {now}
      </h1>
      <Ledger d={d} s={s} />
      <button type="button" className="net mono" onClick={(e) => d.openPaper(e.currentTarget)}>
        <i />
        Testnet
      </button>
      <button
        type="button"
        className="slot2"
        aria-label={`Participant ${who} menu`}
        aria-expanded={s.menu === "person"}
        ref={(el) => {
          d.slotPhone = el;
        }}
        onClick={() => d.toggle("person")}
      >
        {who}
      </button>
    </div>
  );
}

/** Judge Mode: a card beside the wallet, so every step can be tried while it is being read. */
export function Tour({ d, s }: Part) {
  const step = TOUR[s.tour];
  if (!step) return null;
  const last = s.tour === TOUR.length - 1;
  return (
    <dialog open className="tour" aria-label="Judge Mode">
      <p className="mono" aria-live="polite">
        Judge Mode
        <span>
          Step {s.tour + 1} of {TOUR.length}
        </span>
      </p>
      <h2>{step.title}</h2>
      <p>{step.text}</p>
      <div>
        {s.tour > 0 && (
          <button type="button" onClick={() => d.tour(s.tour - 1)}>
            Back
          </button>
        )}
        <button
          type="button"
          className="go"
          onClick={() => (last ? d.judge() : d.tour(s.tour + 1))}
        >
          {last ? "Finish tour" : "Next"}
        </button>
        {!last && (
          <button type="button" className="end" onClick={d.judge}>
            Close
          </button>
        )}
      </div>
    </dialog>
  );
}

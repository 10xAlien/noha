import { moment } from "../format";
import { sizeOf } from "../poses";
import { cx, type Part, shown, sweep } from "../view";

const RULES = [
  { when: "Within allowance", what: "Pays without a heartbeat", yes: true },
  { when: "Over budget", what: "Needs your approval" },
  { when: "Unknown merchant", what: "Refused" },
  { when: "After revocation", what: "Refused for good" },
];

export function AgentFacts({ d, s }: Part) {
  const { agent } = s.data;
  if (!shown(s, "agent") || !agent) return null;
  return (
    <section
      className={cx("low two", sweep(s, "agent"))}
      aria-label="Agent rules"
      // It scrolls on phones, and Safari's keyboard only scrolls what has the focus.
      tabIndex={sizeOf(d.w) === "phone" ? 0 : undefined}
    >
      <div>
        <h2>What the contract enforces</h2>
        {RULES.map((r) => (
          <p key={r.when} className={cx("rule", r.yes && "yes")}>
            <span>{r.when}</span>
            <span>{r.what}</span>
          </p>
        ))}
      </div>
      <div>
        <h2>One agent, one merchant</h2>
        <dl>
          <div className="fact">
            <dt>Allowed merchant, your funding helper</dt>
            <dd>{agent.merchant}</dd>
          </div>
          <div className="fact">
            <dt>{agent.until > Date.now() ? "Expires" : "Expired"}</dt>
            <dd className="t">{moment(agent.until)}</dd>
          </div>
        </dl>
      </div>
    </section>
  );
}

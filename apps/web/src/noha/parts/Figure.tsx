/* The number. One element from Create to Sent: it moves, scales and turns its wheels, and is never replaced. */
import { decimal } from "../../lib/amount";
import { ended } from "../director";
import { figure, STRIP } from "../figure";
import { money, typed } from "../format";
import { hasFigure, type Screen } from "../poses";
import { cx, enter, group, type Part } from "../view";
import { Details } from "./Details";
import { Eeg } from "./icons";

const WORDS: Partial<Record<Screen, string>> = {
  create: "Daily agent allowance",
  wallet: "Available balance",
  send: "Amount",
  review: "Review",
  sent: "Sent",
};

function Word({ d, s, screen }: Part & { screen: Screen }) {
  const { agent, balance, delayed } = s.data;
  const gone = agent && ended(agent);
  return (
    <>
      <b>
        {screen === "agent"
          ? gone
            ? agent.revoked
              ? "Agent revoked"
              : "Agent expired"
            : "Your agent can still spend today"
          : WORDS[screen]}
      </b>
      {screen === "agent" && <Details d={d} s={s} />}
      {screen === "wallet" && delayed && <span className="late">delayed, retrying</span>}
      {screen === "send" && (
        <>
          <span>{balance === null ? "Reading balance" : `${money(balance)} available`}</span>
          {!!balance && (
            <button type="button" onClick={() => d.set({ amount: decimal(balance), nudge: "" })}>
              Max
            </button>
          )}
        </>
      )}
    </>
  );
}

export function Figure({ d, s }: Part) {
  const { on, text } = d.figureText();
  if (!on) return null;
  const typing = s.screen === "send" || (s.screen === "create" && !s.data.planned);
  const labels =
    hasFigure(s.prev) && hasFigure(s.screen)
      ? [
          { key: 0, screen: s.prev as Screen, cls: "out" },
          { key: 1, screen: s.screen, cls: "in" },
        ]
      : [{ key: 0, screen: on, cls: "" }];
  return (
    <div className={cx("fig", group(s, hasFigure).cls)}>
      <div className="fig-l">
        {labels.map((l) => (
          <div key={l.key} className={l.cls}>
            <Word d={d} s={s} screen={l.screen} />
          </div>
        ))}
      </div>
      <div className={cx("num", typing && "typing", on === "send" && !s.amount && "blank")}>
        <p>
          <span className="vh">
            <span data-testid={on === "wallet" ? "balance" : "figure"}>{text || "Loading"}</span>
            {text && " XLM"}
          </span>
          {figure(text).wheels.map((w, i) => (
            <span
              // biome-ignore lint/suspicious/noArrayIndexKey: a wheel is its place, counted from the point
              key={i}
              className={cx("dg", w.comma && "k")}
              aria-hidden="true"
              style={{ width: `${w.w}em` }}
            >
              <span style={{ transform: `translateY(${w.y.toFixed(3)}%)` }}>{STRIP}</span>
            </span>
          ))}
          {text ? (
            <span className="unit" aria-hidden="true">
              XLM
            </span>
          ) : (
            <Eeg />
          )}
        </p>
        {typing && (
          <input
            type="text"
            inputMode="decimal"
            autoComplete="off"
            aria-label={s.screen === "send" ? "Amount in XLM" : "Daily agent limit in XLM"}
            ref={(el) => {
              d.input = el;
            }}
            value={s.screen === "send" ? s.amount : s.allowance}
            readOnly={!!s.busy}
            onKeyDown={enter(d.press)}
            onChange={(e) => {
              const value = typed(e.target.value);
              if (value === null) return;
              if (s.screen === "send") d.set({ amount: value, nudge: "" });
              else d.allow(value);
            }}
          />
        )}
      </div>
    </div>
  );
}

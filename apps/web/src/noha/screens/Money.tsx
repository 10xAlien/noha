/* What sits under the number on each money screen, and the presence beside it. */
import type { CSSProperties } from "react";
import { ended, presence } from "../director";
import { day, four, ledger, money, parse, short, typed, xlm } from "../format";
import { Copy, Eeg } from "../parts/icons";
import { Proof } from "../parts/Proof";
import { Why } from "../parts/Why";
import { isMoney } from "../poses";
import { cx, enter, type Part, shown, sweep } from "../view";

export function Under({ d, s }: Part) {
  const { error } = s;
  const { account, activity, planned, progress, notice } = s.data;
  // Only someone this wallet has paid. Anyone can send dust from an address that looks like theirs.
  const recent = activity.find(({ amount }) => amount !== null && amount < 0n)?.counterparty;
  const limit = Math.min(10, xlm(parse(s.allowance) ?? 0n));
  const at = (screen: typeof s.screen) => (s.screen === screen && error ? error : null);
  const create = at("create");
  const wallet = at("wallet");
  const review = at("review");
  return (
    <div className="under">
      {shown(s, "create") && (
        <section className={cx("scr", sweep(s, "create"))}>
          {!planned && (
            <div className="slide" style={{ "--at": `${limit * 10}%` } as CSSProperties}>
              <input
                type="range"
                min={0.5}
                max={10}
                step={0.5}
                value={limit}
                disabled={!!s.busy}
                aria-label="Daily agent allowance in XLM"
                onChange={(e) => d.allow(Number(e.target.value).toFixed(2))}
              />
            </div>
          )}
          <p className="hint" aria-live="polite">
            {create ? (
              <Why error={create} />
            ) : (
              (s.busy && progress) ||
              s.nudge ||
              notice ||
              (planned
                ? "Your account plan is saved. Pick up where it stopped."
                : "The most your agent can spend in a day without you.")
            )}
          </p>
        </section>
      )}
      {shown(s, "wallet") && (
        <section className={cx("scr", sweep(s, "wallet"))}>
          {wallet ? (
            <p className="hint beside">
              <Why error={wallet} />
            </p>
          ) : (
            <button
              type="button"
              className="addr"
              title={account ?? ""}
              data-testid="wallet-address"
              onClick={() => d.copy("address")}
            >
              <span className="vh">Copy address </span>
              <span>
                {s.copied === "address"
                  ? "Copied"
                  : s.copied === "failed"
                    ? "Copy it from Receive"
                    : short(account ?? "")}
              </span>
              <Copy />
            </button>
          )}
        </section>
      )}
      {shown(s, "send") && (
        <section className={cx("scr", sweep(s, "send"))}>
          <div className="to-line">
            <label htmlFor="noha-to">To</label>
            <input
              id="noha-to"
              type="text"
              autoComplete="off"
              autoCapitalize="characters"
              spellCheck={false}
              placeholder="G… or C…"
              aria-label="Recipient address"
              value={s.to}
              onKeyDown={enter(d.press)}
              onChange={(e) => d.set({ to: e.target.value.replace(/\s/g, ""), nudge: "" })}
            />
            {!s.to && recent && (
              <button type="button" onClick={() => d.set({ to: recent, nudge: "" })}>
                Recent: {short(recent)}
              </button>
            )}
          </div>
          <p className="hint" aria-live="polite">
            {s.nudge}
          </p>
        </section>
      )}
      {shown(s, "review") && (
        <section className={cx("scr", sweep(s, "review"))}>
          {review ? (
            <>
              {/* The button offers the payment again, so who it pays stays beside it. */}
              <dl className="kv">
                <dt>To</dt>
                <dd title={s.to}>
                  <span className="whole">{s.to}</span>
                  <span className="late">{short(s.to)}</span>
                </dd>
              </dl>
              <p className="hint">
                <Why error={review} />
              </p>
            </>
          ) : (
            <dl className="kv">
              <dt>To</dt>
              <dd title={s.to}>{four(s.to)}</dd>
              <dt>From</dt>
              <dd>{short(account ?? "")}</dd>
            </dl>
          )}
        </section>
      )}
      {shown(s, "sent") && (
        <section className={cx("scr", sweep(s, "sent"))}>
          <dl className="kv">
            <dt>To</dt>
            <dd title={s.to}>{short(s.to)}</dd>
          </dl>
          {s.receipt?.from === "approve" && (
            <p className="hint" data-hash={s.receipt.hash}>
              Settled in ledger {ledger(s.receipt.ledger)}. <Proof of={s.receipt} />
            </p>
          )}
        </section>
      )}
      {shown(s, "agent") && (
        <section className={cx("scr", sweep(s, "agent"))}>
          <AgentLine d={d} s={s} />
        </section>
      )}
    </div>
  );
}

function AgentLine({ d, s }: Part) {
  const { receipt } = s;
  const { agent } = s.data;
  if (!agent) return null;
  if (ended(agent))
    return (
      <p className="hint">
        {agent.revoked
          ? "Disabled on chain. Its key is refused for good."
          : `Its key stopped working on ${day(agent.until)}.`}{" "}
        {receipt?.from === "revoke" && <Proof of={receipt} />}
      </p>
    );
  return (
    <>
      <p className="say">
        <label htmlFor="noha-agent">Try paying</label>
        <input
          id="noha-agent"
          type="text"
          inputMode="decimal"
          autoComplete="off"
          aria-label="Agent payment in XLM"
          value={s.agentAmount}
          readOnly={!!s.busy}
          // Never the one button: while it asks about revoking, that would be the answer.
          onKeyDown={enter(d.payAsAgent)}
          onChange={(e) => {
            const value = typed(e.target.value);
            if (value !== null) d.set({ agentAmount: value, note: "", error: null, asking: "" });
          }}
        />
        XLM<span className="slim">with its own signature.</span>
      </p>
      <p className="hint" aria-live="polite">
        {s.error ? (
          <Why error={s.error} />
        ) : s.asking ? (
          "This disables the agent on chain. It can’t be undone."
        ) : (
          s.note ||
          (agent.spent === null ? (
            "Reading the contract."
          ) : (
            <>
              {`${money(agent.spent)} of ${money(agent.limit)} XLM spent. `}
              {receipt?.from === "agent" ? <Proof of={receipt} /> : "Resets at 00:00 UTC."}
            </>
          ))
        )}
      </p>
    </>
  );
}

/** Beside the balance: who is awake, and the heartbeat. */
export function Presence({ d, s }: Part) {
  const renewing = s.busy === "renew";
  const again = s.error?.from === "renew" && s.error.retry;
  return (
    <>
      {shown(s, "wallet") && (
        <section className={cx("cap", sweep(s, "wallet"))} aria-label="Presence">
          <div>
            <p>Participant {s.data.enrolled ?? s.person} is awake</p>
            <p aria-live="polite">
              {s.beating && <i />}
              {presence(s)}
            </p>
          </div>
          <button type="button" className="renew" aria-disabled={renewing} onClick={d.renew}>
            {renewing ? (
              <>
                Reading
                <Eeg />
              </>
            ) : again ? (
              "Try again"
            ) : (
              "Renew heartbeat"
            )}
          </button>
        </section>
      )}
      {s.beating && isMoney(s.screen) && s.screen !== "send" && (
        <p className="clock" aria-hidden="true">
          {s.left}
          <b>s</b>
        </p>
      )}
    </>
  );
}

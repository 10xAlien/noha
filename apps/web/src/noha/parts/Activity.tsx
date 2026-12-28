/* Receipts, in Recent activity and in History. */
import { type CSSProperties, Fragment, useState } from "react";
import { ledger, moment, short, signed, txLink, when } from "../format";
import { isMoney, sizeOf } from "../poses";
import { cx, group, type Part } from "../view";
import type { Activity as Row } from "../wallet";
import { Out } from "./icons";

/** Never cut off, and never rounded: a long amount is set smaller instead. */
const Amount = ({ text }: { text: string }) => (
  <span className="amt" style={{ "--n": text.length } as CSSProperties}>
    {text}
  </span>
);

/**
 * What a row cuts short, for when the explorer has not caught up. Only a ledger's answer counts as a result:
 * a hash alone says nothing, and neither does the absence of a refusal.
 */
function Whole({ a, columns }: { a: Row; columns: number }) {
  const [copy, setCopy] = useState("Copy");
  return (
    <tr className="whole-row">
      <td colSpan={columns}>
        <dl>
          <div className="fact">
            <dt>Result</dt>
            <dd className="t">
              {a.ledger
                ? `${a.refused ? "Failed" : "Succeeded"} in ledger ${ledger(a.ledger)} on ${moment(a.at)}`
                : "No ledger has answered yet."}
            </dd>
          </div>
          <div className="fact">
            <dt>
              Transaction hash
              <button
                type="button"
                onClick={() =>
                  navigator.clipboard.writeText(a.hash).then(
                    () => setCopy("Copied"),
                    () => setCopy("Select it to copy"),
                  )
                }
              >
                {copy}
              </button>
            </dt>
            <dd>{a.hash}</dd>
          </div>
          {a.counterparty && (
            <div className="fact">
              <dt>{a.kind === "Received" ? "From" : "To"}</dt>
              <dd>{a.counterparty}</dd>
            </div>
          )}
        </dl>
      </td>
    </tr>
  );
}

/** With a number of `columns`, every row can open and show the whole receipt. */
export function Receipts({
  rows,
  fresh,
  columns,
}: {
  rows: Row[];
  fresh: string[];
  columns?: number;
}) {
  const [open, setOpen] = useState("");
  // A row gets its event ID a moment after its hash. It stays the same row, open and in focus.
  const keys = rows.map(({ hash, id }, i) =>
    rows.findIndex((row) => row.hash === hash) === i ? hash : id,
  );
  return (
    <table className="receipts">
      <thead>
        <tr>
          <th scope="col">What</th>
          <th scope="col">Counterparty</th>
          <th className="wide-only" scope="col">
            When
          </th>
          <th className="wide-only" scope="col">
            Ledger
          </th>
          <th className="tx" scope="col">
            Receipt
          </th>
          <th className="r" scope="col">
            XLM
          </th>
        </tr>
      </thead>
      <tbody>
        {rows.map((a, i) => (
          <Fragment key={keys[i]}>
            <tr data-hash={a.hash} className={fresh.includes(a.hash) ? "fresh" : undefined}>
              <th scope="row">
                {columns ? (
                  <button
                    type="button"
                    aria-expanded={open === keys[i]}
                    onClick={() => setOpen(open === keys[i] ? "" : (keys[i] ?? ""))}
                  >
                    {a.kind}
                    <svg viewBox="0 0 13 13" aria-hidden="true">
                      <path d="M3 5l3.5 3.5L10 5" />
                    </svg>
                  </button>
                ) : (
                  a.kind
                )}
                <span className="m narrow">{when(a.at)}</span>
              </th>
              <td>
                <span className="m" title={a.counterparty}>
                  {a.counterparty ? short(a.counterparty) : ""}
                </span>
              </td>
              <td className="wide-only">
                <span className="m">{when(a.at)}</span>
              </td>
              <td className="wide-only">
                <span className="m">{ledger(a.ledger)}</span>
              </td>
              <td className="tx">
                <a href={txLink(a.hash)} title={a.hash} target="_blank" rel="noreferrer">
                  <span>{short(a.hash)}</span> <Out />
                </a>
              </td>
              <td className="r">
                <Amount text={a.refused ? "Refused" : signed(a.amount)} />
              </td>
            </tr>
            {columns && open === keys[i] && <Whole a={a} columns={columns} />}
          </Fragment>
        ))}
      </tbody>
    </table>
  );
}

/** Before the first receipt there is either an answer to wait for or nothing yet. */
export const Nothing = ({ s }: { s: Part["s"] }) => (
  <p className="none">
    {s.data.ledger === null
      ? "Reading Stellar testnet."
      : "Receipts appear here after the next ledger closes."}
  </p>
);

/** The latest payments. Heartbeats, one for every owner payment, are in History. */
export function RecentActivity({ d, s }: Part) {
  const g = group(s, isMoney);
  if (!g.on) return null;
  const phone = sizeOf(d.w) === "phone";
  const rows = s.data.activity.filter(({ kind }) => kind !== "Heartbeat").slice(0, phone ? 2 : 3);
  return (
    <section className={cx("low", g.cls)}>
      <div className="low-h">
        <h2>Recent activity</h2>
        <button type="button" onClick={() => d.visit("history")}>
          See all
        </button>
      </div>
      {rows.length ? <Receipts rows={rows} fresh={s.fresh} /> : <Nothing s={s} />}
    </section>
  );
}

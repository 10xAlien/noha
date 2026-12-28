/* Receipts, in Recent activity and in History. */
import type { CSSProperties } from "react";
import { ledger, short, signed, txLink, when } from "../format";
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

export function Receipts({ rows, fresh }: { rows: Row[]; fresh: string[] }) {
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
        {rows.map((a) => (
          <tr
            key={a.id}
            data-hash={a.hash}
            className={fresh.includes(a.hash) ? "fresh" : undefined}
          >
            <th scope="row">
              {a.kind}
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

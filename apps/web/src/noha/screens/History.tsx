/* The account as a recording: the line is drawn by the signal, one spike per receipt, newest on the right. */
import { Nothing, Receipts } from "../parts/Activity";
import { cx, type Part, shown, sweep } from "../view";

export function History({ d, s }: Part) {
  if (!shown(s, "history")) return null;
  const cls = sweep(s, "history");
  const { activity } = s.data;
  return (
    <>
      {d.marks().map((m) => (
        <span
          key={m.key}
          className={cx("mark", cls)}
          aria-hidden="true"
          style={{ left: m.x, top: m.y }}
        >
          {m.text}
        </span>
      ))}
      <section className={cx("page hist", cls)}>
        {activity.length ? (
          // Two of the six columns leave the table where noha.css hides .wide-only.
          <Receipts rows={activity} fresh={s.fresh} columns={d.w > 859 ? 6 : 4} />
        ) : (
          <Nothing s={s} />
        )}
      </section>
    </>
  );
}

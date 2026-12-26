/* The ledger this wallet has read up to. In the dashboard's top line, and in the participant menu on phones. */
import { ledger } from "../format";
import { cx, type Part } from "../view";
import { Refresh } from "./icons";

export function Ledger({ d, s }: Part) {
  const { account, ledger: height, delayed, catchingUp } = s.data;
  if (!account) return null;
  return (
    <button type="button" className={cx("ledger mono", s.spin && "spin")} onClick={d.refresh}>
      <span aria-live={delayed ? "polite" : "off"}>
        {delayed
          ? "Delayed, retrying"
          : height === null
            ? "Connecting"
            : catchingUp
              ? "Loading older history"
              : `Ledger ${ledger(height)}`}
      </span>
      <span className="vh">Refresh ledger</span>
      <Refresh />
    </button>
  );
}

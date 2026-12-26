/* The landing hero. The signal behind it is the shell's own canvas, so leaving this screen is a move, not a page change. */
import { cx, type Links, type Part, shown, sweep } from "../view";

export function Hero({ s }: Part) {
  if (!shown(s, "landing")) return null;
  const cls = sweep(s, "landing");
  return (
    <>
      <div className={cx("hero", cls)}>
        <h1>
          <span className="h-the">The</span> <span className="h-signal">signal</span>{" "}
          <span className="vh">is the key.</span>
        </h1>
      </div>
      <p className={cx("h-key", cls)} aria-hidden="true">
        is the key.
      </p>
      <ul className={cx("status mono", cls)} aria-label="Status">
        <li>Stellar testnet</li>
        <li>Unaudited</li>
        <li>No real funds</li>
      </ul>
    </>
  );
}

export function HeroLead({ s, links }: Part & { links: Links }) {
  if (!shown(s, "landing")) return null;
  return (
    <section className={cx("scr hero-lead", sweep(s, "landing"))}>
      <p className="lead big">
        Noha is a Stellar testnet wallet you unlock with your brain signal. {links.lede}
      </p>
    </section>
  );
}

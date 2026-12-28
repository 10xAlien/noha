import { contractLink, four } from "../format";
import { Details } from "../parts/Details";
import { Why } from "../parts/Why";
import { cx, type Part, shown, sweep } from "../view";
import { loss } from "./SignIn";

export function SecurityWords({ d, s }: Part) {
  if (!shown(s, "security")) return null;
  const { backup, asking, error, screen } = s;
  return (
    <section className={cx("scr", sweep(s, "security"))}>
      {backup ? (
        <>
          <p className="cap-l">Your recovery code</p>
          <p className="code key" data-testid="recovery-code">
            {four(backup)}
          </p>
          <p className="lead">
            Write it down and keep it apart from the backup file. Restoring takes both.
          </p>
        </>
      ) : (
        <>
          <h2 className="head">
            {asking === "reset" ? "Erase this wallet?" : "Your key stays on this device."}
          </h2>
          <p className="lead" aria-live="polite">
            {screen === "security" && error ? (
              <Why error={error} />
            ) : asking === "reset" ? (
              loss(d.wallet.mirrored)
            ) : (
              "It’s random, not made from EEG. Anyone using this browser can replay the unlock. Back up before you clear its data."
            )}
          </p>
          {!asking && <Details d={d} s={s} />}
        </>
      )}
    </section>
  );
}

/** The numbers match the numbered rings: 1 is the innermost. */
const CHECKS = [
  { name: "EEG match", where: "On your device" },
  { name: "Payment review", where: "On your device" },
  { name: "ML-DSA-44 signature", where: "On Stellar testnet", live: true },
  { name: "Heartbeat within 90 seconds", where: "On Stellar testnet", live: true },
];

export function SecurityFacts({ s }: Part) {
  if (!shown(s, "security")) return null;
  const { enrolled, visit, commitment, account, planned } = s.data;
  return (
    <section className={cx("low two", sweep(s, "security"))}>
      <div>
        <h2>Four checks on owner payments</h2>
        {CHECKS.map((c, i) => (
          <p key={c.name} className={cx("rule", c.live && "live")}>
            <span>
              <em>{i + 1}</em>
              {c.name}
            </span>
            <span>{c.where}</span>
          </p>
        ))}
        <p className="rule">
          <span>
            <em />
            Agent payments
          </span>
          <span>Own limits, no heartbeat</span>
        </p>
      </div>
      <div>
        <h2>{`Participant ${enrolled}, Visit ${visit}`}</h2>
        <dl>
          <div className="fact">
            <dt>ML-DSA-44 commitment</dt>
            <dd>{commitment}</dd>
          </div>
          <div className="fact">
            <dt>{planned && !account ? "Planned account" : "Smart account"}</dt>
            <dd>
              {account ? (
                <a href={contractLink(account)} target="_blank" rel="noreferrer">
                  {account}
                </a>
              ) : (
                planned || "Not created yet"
              )}
            </dd>
          </div>
        </dl>
      </div>
    </section>
  );
}

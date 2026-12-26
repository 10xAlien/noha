import { ATTACKS, type Runs } from "../attacks";
import { short, txLink } from "../format";
import { Out } from "../parts/icons";
import { Why } from "../parts/Why";
import { cx, type Part, shown, sweep } from "../view";

/** Violet only for something that really reaches testnet. */
const MARK: Record<Runs, string> = {
  "Local + testnet": "net2",
  Testnet: "net2",
  Simulated: "sim",
};

/** Nothing said here while attacks run is longer, so its room is kept: see .page-h in noha.css. */
const REST = "Ten attempts against your own account. Testnet should refuse every one.";

export function AttackLab({ d, s }: Part) {
  if (!shown(s, "lab")) return null;
  const { queue, now, told, error } = s.lab;
  const { attempts, progress } = s.data;
  const said = told && attempts[told]?.detail;
  return (
    <section className={cx("page lab", sweep(s, "lab"))}>
      <div className="page-h">
        <div>
          <h2 className="head">{"Don’t trust\u00a0us. Attack\u00a0it."}</h2>
          <p className="lead" aria-live="polite" data-rest={REST}>
            <span>{error ? <Why error={error} /> : (now && progress) || said || REST}</span>
          </p>
        </div>
        <button type="button" className="solid" onClick={queue.length ? d.stopLab : d.attackAll}>
          {queue.length ? `Stop after this one` : "Run all ten"}
        </button>
      </div>
      <table>
        <thead>
          <tr>
            <th scope="col" style={{ width: "21%" }}>
              Attack
            </th>
            <th className="wide-only" scope="col" style={{ width: "38%" }}>
              What happens
            </th>
            <th className="slim stops" scope="col" style={{ width: "11%" }}>
              Stops at
            </th>
            <th className="slim" scope="col" style={{ width: "16%" }}>
              Runs
            </th>
            <th className="r" scope="col" style={{ width: "14%" }}>
              Result
            </th>
          </tr>
        </thead>
        <tbody>
          {ATTACKS.map(({ id, name, what, stops, runs }) => {
            const receipt = attempts[id];
            const running = now === id;
            const waiting = queue.includes(id);
            return (
              <tr key={id} data-scenario={id}>
                <th scope="row">
                  {name}
                  <span className="narrow">{what}</span>
                  <span className={cx("m runs", MARK[runs])}>{runs}</span>
                </th>
                <td className="wide-only">{what}</td>
                <td className="slim stops">
                  <span className="m">{stops}</span>
                </td>
                <td className="slim">
                  <span className={cx("m runs", MARK[runs])}>{runs}</span>
                </td>
                <td className="r">
                  <div className="result">
                    {receipt && !running && !waiting && (
                      <a
                        data-testid={`receipt-${id}`}
                        href={txLink(receipt.hash)}
                        title={`${receipt.detail} ${receipt.hash}`.trim()}
                        aria-label={`Refused on testnet, receipt ${short(receipt.hash)}`}
                        target="_blank"
                        rel="noreferrer"
                      >
                        Refused <Out />
                      </a>
                    )}
                    <button
                      type="button"
                      className={cx("try", !!receipt && !running && !waiting && "again")}
                      aria-disabled={running || waiting}
                      aria-label={`${receipt ? "Run again" : "Run"}: ${name}`}
                      onClick={() => d.attack(id)}
                    >
                      {running ? "Running" : waiting ? "Queued" : receipt ? "Again" : "Run"}
                    </button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}

/* The rings become the QR code. The SVG on the tile fades in over the points once they have arrived, so scanners get crisp edges. */
import { useMemo } from "react";
import { NATIVE_XLM } from "../facts";
import { four, ledger } from "../format";
import { Details } from "../parts/Details";
import { Proof } from "../parts/Proof";
import { Why } from "../parts/Why";
import { modules, path } from "../qr";
import { cx, type Part, shown, sweep } from "../view";

export function Address({ d, s }: Part) {
  if (!shown(s, "receive")) return null;
  const account = s.data.account ?? "";
  const { receipt } = s;
  const error = s.screen === "receive" && s.error;
  return (
    <section className={cx("scr", sweep(s, "receive"))}>
      <p className="cap-l">
        Your address
        <Details d={d} s={s} />
      </p>
      <p className="code addr-c" title={account} data-testid="wallet-address">
        {four(account)}
      </p>
      {error ? (
        <p className="hint">
          <Why error={error} />
        </p>
      ) : (
        receipt?.from === "fund" && (
          <p className="hint">
            Deposited in ledger {ledger(receipt.ledger)}. <Proof of={receipt} />
          </p>
        )
      )}
    </section>
  );
}

export function QrTile({ s }: Part) {
  const { account } = s.data;
  const code = useMemo(() => (account ? modules(account) : null), [account]);
  if (!shown(s, "receive") || !code) return null;
  return (
    <div className={cx("tile", sweep(s, "receive") === "out" && "out")}>
      <svg
        viewBox={`-4 -4 ${code.n + 8} ${code.n + 8}`}
        shapeRendering="crispEdges"
        role="img"
        aria-label="QR code for this address"
      >
        <path fill="#0b0a09" d={path(code)} />
      </svg>
    </div>
  );
}

export function ReceiveHelp({ s }: Part) {
  if (!shown(s, "receive")) return null;
  return (
    <section className={cx("low three", sweep(s, "receive"))}>
      <div>
        <h2>From another wallet</h2>
        <p>Switch it to Stellar testnet and send native XLM to this C address. No memo needed.</p>
      </div>
      <div>
        <h2>From Stellar Lab</h2>
        <p>
          In{" "}
          <a href="https://lab.stellar.org/" target="_blank" rel="noreferrer">
            Stellar Lab
          </a>
          , select testnet and invoke transfer on the native XLM contract, from your G address to
          this one. 10,000,000 stroops make 1 XLM.
        </p>
      </div>
      <div>
        <h2>Native XLM contract</h2>
        <p>
          <code>{NATIVE_XLM}</code>
        </p>
      </div>
    </section>
  );
}

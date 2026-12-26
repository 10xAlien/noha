/* Enroll, Restore and Unlock: words at the bottom left, the signal on the right. */
import { useState } from "react";
import { Why } from "../parts/Why";
import { cx, dead, enter, locked, type Part, shown, sweep } from "../view";

function Chips({
  values,
  on,
  off,
  name,
  pick,
}: {
  values: number[];
  on: number;
  off: boolean;
  name: string;
  pick?: (n: number) => void;
}) {
  return (
    <fieldset>
      <legend>{name}</legend>
      <div className="chips">
        {values.map((n) => (
          <button
            type="button"
            key={n}
            className="chip"
            aria-pressed={n === on}
            aria-label={`${name} ${n}`}
            disabled={off}
            onClick={() => pick?.(n)}
          >
            {n}
          </button>
        ))}
      </div>
    </fieldset>
  );
}

/** What Erase local data takes with it. */
export const loss = (mirrored: boolean) =>
  `This erases the vault, its key and the history in this browser${
    mirrored ? ", and the vault’s copy in Docker" : ""
  }. The account stays on testnet. Without a backup and its recovery code, you lose access.`;

export function SignIn({ d, s }: Part) {
  const [plain, show] = useState(false);
  const { participants, enrollVisit, visits } = d.wallet;
  const { enrolled } = s.data;
  const off = locked(s);
  const why = (screen: typeof s.screen) =>
    s.screen === screen && s.error ? <Why error={s.error} /> : null;
  const resetting = s.screen === "unlock" && s.asking === "reset";
  return (
    <>
      {shown(s, "open") && dead(s) && (
        <section className={cx("scr", sweep(s, "open"))}>
          <h2 className="head">{s.stopped ? "Testnet only." : "This vault can’t open."}</h2>
          <p className="lead" role="alert">
            {dead(s)}
          </p>
        </section>
      )}
      {shown(s, "enroll") && (
        <section className={cx("scr", sweep(s, "enroll"))}>
          <h2 className="head">Create a wallet.</h2>
          <p className="lead" aria-live="polite">
            {why("enroll") ?? "Pick a recording to enroll. No headset, email or payment."}
          </p>
          <div className="pick">
            <Chips
              name="Participant"
              values={participants}
              on={s.person}
              off={off}
              pick={(n) => d.pick(n)}
            />
            <Chips name="Visit" values={[enrollVisit]} on={enrollVisit} off />
          </div>
        </section>
      )}
      {shown(s, "restore") && (
        <section className={cx("scr", sweep(s, "restore"))}>
          <h2 className="head">Restore a wallet.</h2>
          <p className="lead" aria-live="polite">
            {why("restore") ?? "You need the backup file and its recovery code."}
          </p>
          <label className="file">
            <span aria-live="polite">
              {s.file?.name ??
                (s.missing === "file" ? "Add your backup file first" : "Backup file")}
            </span>
            <span className="mono">Choose</span>
            <input
              type="file"
              aria-label="Backup file"
              accept=".json,application/json"
              disabled={off}
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) d.set({ file, missing: "", error: null });
              }}
            />
          </label>
          <div className="field">
            <label htmlFor="noha-code" aria-live="polite">
              {s.missing === "code"
                ? "Enter all 64 characters of the recovery code"
                : "Recovery code"}
            </label>
            <input
              id="noha-code"
              type={plain ? "text" : "password"}
              autoComplete="off"
              autoCapitalize="off"
              spellCheck={false}
              readOnly={off}
              value={s.code}
              onKeyDown={enter(d.press)}
              onChange={(e) => d.set({ code: e.target.value, missing: "", error: null })}
            />
            <button type="button" aria-pressed={plain} onClick={() => show(!plain)}>
              {plain ? "Hide" : "Show"}
            </button>
          </div>
        </section>
      )}
      {shown(s, "unlock") && (
        <section className={cx("scr", sweep(s, "unlock"))}>
          <h2 className="head">
            {resetting ? "Erase this wallet?" : s.refused ? "Stays locked." : "Welcome back."}
          </h2>
          <p className="lead" aria-live="polite">
            {why("unlock") ??
              (resetting
                ? loss(d.wallet.mirrored)
                : !s.refused
                  ? "Choose a later recording to open this wallet."
                  : s.guest === enrolled
                    ? "That reading doesn’t fit. Try another visit."
                    : `Participant ${s.guest}’s signal doesn’t fit Participant ${enrolled}’s wallet.`)}
          </p>
          {!resetting && (
            <div className="pick">
              <Chips
                name="Participant"
                values={participants}
                on={s.guest}
                off={off}
                pick={(n) => d.present(n)}
              />
              <Chips
                name="Visit"
                values={visits(s.guest)}
                on={s.visit}
                off={off}
                pick={(visit) => d.set({ visit, refused: false, error: null })}
              />
            </div>
          )}
        </section>
      )}
    </>
  );
}

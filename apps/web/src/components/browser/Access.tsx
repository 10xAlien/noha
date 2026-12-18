import { useState } from "react";
import { Hero3D } from "@/app/site/Hero3D";
import { Button, Chip, GlassPanel } from "@/components/ui";
import { participants, visits } from "@/lib/browser/replay";
import type { Vault } from "@/lib/browser/vault";
import type { Account, Active, Run } from "./shared";

export function Access({
  vault,
  onUnlock,
  reset,
  run,
}: {
  vault: Vault<Account>;
  onUnlock: (session: Active) => void;
  reset: () => void;
  run: Run;
}) {
  const [person, select] = useState<number>(vault.person ?? participants[0]);
  const [visit, choose] = useState(visits(person)[0]);
  const [restoring, restore] = useState(false);
  const [file, upload] = useState<File>();
  const [code, enter] = useState("");
  const [saved, save] = useState(vault.person);
  const [enrolled, enroll] = useState(false);
  function change(next: number) {
    select(next);
    choose(visits(next)[0]);
  }
  return (
    <section className="welcome">
      <div className="intro">
        <div className="eyebrow">Noha wallet</div>
        <h1>
          Your mind
          <br />
          is the key.
        </h1>
        <p>
          Unlock a Stellar smart account with a public EEG recording. Receive test XLM and approve a
          payment with a second reading.
        </p>
        <Hero3D interactive />
      </div>
      <GlassPanel raised>
        {restoring ? (
          <form
            className="restore"
            onSubmit={(e) => {
              e.preventDefault();
              run("Restoring encrypted vault", async () => {
                if (!file || file.size > 2_000_000)
                  throw Error("Choose your encrypted Noha JSON file.");
                await vault.restore(await file.text(), code);
                enter("");
                upload(undefined);
                save(vault.person);
                change(vault.person as number);
                restore(false);
              });
            }}
          >
            <h2>Restore backup</h2>
            <p>Use the encrypted file and the recovery code you saved separately.</p>
            <label>
              Encrypted backup
              <input
                type="file"
                accept=".json,application/json"
                required
                onChange={(e) => upload(e.target.files?.[0])}
              />
            </label>
            <label>
              Recovery code
              <input
                type="password"
                required
                autoComplete="off"
                value={code}
                onChange={(e) => enter(e.target.value)}
              />
            </label>
            <Button type="submit" variant="primary">
              Restore wallet
            </Button>
            <Button
              onClick={() => {
                restore(false);
                enter("");
              }}
            >
              Cancel
            </Button>
          </form>
        ) : (
          <form
            className="enroll"
            onSubmit={(e) => {
              e.preventDefault();
              if (saved)
                run("Matching your return visit", async () =>
                  onUnlock(await vault.unlock(person, visit)),
                );
              else
                run("Sealing your ML-DSA key", async () => {
                  await vault.enroll(person);
                  save(vault.person);
                  enroll(true);
                });
            }}
          >
            <div className="between">
              <Chip icon="headphones-round" tone="info">
                HEROIC · Muse 2
              </Chip>
              <small>{saved ? "02" : "01"} / 02</small>
            </div>
            <h2>{saved ? (enrolled ? "Enrollment saved" : "Welcome back") : "Create a wallet"}</h2>
            <p>
              {saved
                ? `Participant ${saved} enrolled on Visit 2. Choose a later recording to unlock this wallet.`
                : "Start with an earlier visit. No headset, email or payment required."}
            </p>
            <label>
              Participant
              <select value={person} onChange={(e) => change(Number(e.target.value))}>
                {participants.map((n) => (
                  <option value={n} key={n}>
                    Participant {n}
                  </option>
                ))}
              </select>
            </label>
            <label>
              {saved ? "Return visit" : "Enrollment visit"}
              <select
                disabled={!saved}
                value={saved ? visit : 2}
                onChange={(e) => choose(Number(e.target.value))}
              >
                {(saved ? visits(person) : [2]).map((n) => (
                  <option key={n} value={n}>
                    Visit {n} · {saved ? "Return" : "Enrollment"}
                  </option>
                ))}
              </select>
            </label>
            <Button
              icon={saved ? "lock-keyhole-minimalistic-unlocked" : "fingerprint"}
              type="submit"
              variant="primary"
            >
              {saved ? "Unlock" : "Enroll"}
            </Button>
            {saved ? (
              <Button variant="ghost" onClick={reset}>
                Reset demo data
              </Button>
            ) : (
              <Button variant="ghost" onClick={() => restore(true)}>
                Restore backup
              </Button>
            )}
            <small>
              Public recordings can be replayed by anyone with access to this browser. Use test
              funds only.
            </small>
          </form>
        )}
      </GlassPanel>
    </section>
  );
}

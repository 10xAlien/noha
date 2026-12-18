import { useState } from "react";
import { Button, Chip, GlassPanel } from "@/components/ui";
import { decimal, stroops } from "@/lib/amount";
import type { AccountPlan, Testnet } from "@/lib/browser/chain";
import { replaySHA256 } from "@/lib/browser/replay";
import { type Active, Copy, type Run, type Scenario, Tx, time } from "./shared";

export function Backup({ session, run, reset }: { session: Active; run: Run; reset: () => void }) {
  const [code, reveal] = useState("");
  return (
    <GlassPanel className="backup">
      <h2>Recovery</h2>
      <p>
        Keep your encrypted ML-KEM-768 backup and recovery code separately. You’ll need both to
        restore in another browser. After restoration, unlock with a later visit.
      </p>
      <Button
        icon="download-minimalistic"
        variant="primary"
        onClick={() =>
          run("Encrypting backup", async () => {
            const result = await session.backup();
            const file = URL.createObjectURL(new Blob([result.json], { type: "application/json" }));
            const link = document.createElement("a");
            link.href = file;
            link.download = "noha-testnet-backup.json";
            link.click();
            setTimeout(() => URL.revokeObjectURL(file), 30000);
            reveal(result.code);
          })
        }
      >
        Export backup
      </Button>
      {code && (
        <>
          <h3>Save your recovery code now</h3>
          <code data-testid="recovery-code">{code}</code>
          <div className="actions">
            <Copy value={code} label="Copy code" />
            <Button onClick={() => reveal("")}>Hide code</Button>
          </div>
        </>
      )}
      <p>
        Restore backup is available on an empty device. Export your wallet before clearing this
        browser.
      </p>
      <Button variant="danger" onClick={reset}>
        Reset demo data
      </Button>
    </GlassPanel>
  );
}

export function Evidence({ session, plan }: { session: Active; plan?: AccountPlan }) {
  return (
    <GlassPanel className="evidence">
      <Chip tone="present" icon="fingerprint">
        EEG matched
      </Chip>
      <h2>
        Participant {session.person} · Visit {session.visit}
      </h2>
      <p>
        HEROIC Muse 2 · Visit 2 enrollment. The return recording is {session.day} days later.
        Reading A unlocks the vault and B authorizes signing.
      </p>
      <p>Wake check · {session.wakeSource}. Public signals cannot prove physical presence.</p>
      <h3>ML-DSA-44 commitment</h3>
      <code>{session.commitment}</code>
      {plan && (
        <>
          <h3>Smart account</h3>
          <code>{plan.wallet}</code>
        </>
      )}
    </GlassPanel>
  );
}

export function Transparency({ session, plan }: { session: Active; plan: AccountPlan }) {
  return (
    <div className="columns transparency">
      <Evidence session={session} plan={plan} />
      <GlassPanel className="verify">
        <h2>Verify the result</h2>
        <p>
          The browser compares two sets of HEROIC features against enrollment and checks eleven
          pairs of wake windows. These examples were selected for successful returns.
        </p>
        <p>
          <a href="/evidence/replay-v1.json">Features and credits</a> ·{" "}
          <a href="/evidence/muse-v4.2.json">Original v4.2 study</a> ·{" "}
          <a href="/site/research">Research</a>
        </p>
        <h3>Replay asset · SHA-256</h3>
        <code>{replaySHA256}</code>
        <h3>On-chain ML-DSA verifier</h3>
        <a
          href={`https://stellar.expert/explorer/testnet/contract/${plan.verifier}`}
          target="_blank"
          rel="noreferrer"
        >
          <code>{plan.verifier}</code>
        </a>
        <h3>Fee payer</h3>
        <code>{plan.payer}</code>
        <p>
          Stellar verifies signatures, rules and the heartbeat. Only the browser sees the EEG match.
          History links to the public transaction records.
        </p>
      </GlassPanel>
    </div>
  );
}

type Guard = Awaited<ReturnType<Testnet["state"]>>;
export function Agents({
  plan,
  net,
  run,
  guard,
}: {
  plan: AccountPlan;
  net: Testnet;
  run: Run;
  guard?: Guard;
}) {
  const [amount, set] = useState("0.10");
  const [confirm, warn] = useState(false);
  const expired = plan.agentUntil * 1000 <= Date.now();
  const disabled = !guard || guard.revoked || expired;
  return (
    <div className="columns agents">
      <GlassPanel className="allowance">
        <h2>Daily agent allowance</h2>
        <strong className="amount">
          {guard ? decimal(BigInt(guard.agentSpent)) : "…"} / {decimal(BigInt(plan.agentLimit))} XLM
        </strong>
        <p>
          Spent today · resets at 00:00 UTC. The contract permits this agent to pay only your
          helper. Payments above the remaining allowance require separate owner approval.
        </p>
        <h3>Allowed merchant</h3>
        <code>{plan.merchant}</code>
        <p>
          Expires {time(plan.agentUntil)} ·{" "}
          {guard?.revoked ? "Revoked" : expired ? "Expired" : guard ? "Active" : "Checking ledger…"}
        </p>
      </GlassPanel>
      <GlassPanel className="delegate">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run("Submitting agent payment", async () => {
              await net.agentPay(stroops(amount));
            });
          }}
        >
          <h2>Try a delegated payment</h2>
          <p>This sends real test XLM to the helper using the agent’s own signature.</p>
          <label>
            Agent payment in XLM
            <input
              required
              inputMode="decimal"
              maxLength={20}
              value={amount}
              onChange={(e) => set(e.target.value)}
            />
          </label>
          <Button type="submit" disabled={disabled} variant="primary">
            Pay as agent
          </Button>
        </form>
        <Chip tone="challenge">MOCK · Software admin factors</Chip>
        <p>
          Revocation really disables the agent on chain. This demo uses a software assertion and
          guardian key from the vault.
        </p>
        {confirm ? (
          <div className="actions">
            <Button
              variant="danger"
              onClick={() =>
                run("Revoking agent", async () => {
                  await net.revoke();
                  warn(false);
                })
              }
            >
              Revoke permanently
            </Button>
            <Button onClick={() => warn(false)}>Cancel</Button>
          </div>
        ) : (
          <Button variant="danger" disabled={disabled} onClick={() => warn(true)}>
            Revoke agent
          </Button>
        )}
      </GlassPanel>
    </div>
  );
}

const cases: Record<Scenario, [string, string]> = {
  impostor: ["Impostor", "Compare another participant with your enrollment."],
  replay: ["Replayed EEG", "Present the enrollment recording as a later visit."],
  synthetic: ["Synthetic EEG", "Replace the recorded features with a flat vector."],
  edited: ["Edited signal", "Alter the feature vector before the match."],
  stolen_device: ["Locked device", "Request a signature after locking a copy of the session."],
  helper_leak: [
    "Helper integrity",
    "Change the encrypted record and check its authentication tag.",
  ],
  forged_signature: ["Forged signature", "Change the ML-DSA proof before submission."],
  signature_replay: ["Signature replay", "Reuse an authorization already consumed on chain."],
  stale_heartbeat: [
    "Stale heartbeat",
    "Wait for the 90-second window to close, then try sending one stroop to the helper. Allow about two minutes.",
  ],
  fee_payer: ["Quantum break", "Simulate a compromised fee payer without the owner signature."],
};

export function Lab({ session, net, run }: { session: Active; net: Testnet; run: Run }) {
  const [scenario, select] = useState<Scenario>("impostor");
  const result = session.data?.attempts[scenario];
  const local = Object.keys(cases).indexOf(scenario) < 6;
  return (
    <div className="columns lab">
      <GlassPanel className="cases">
        {(Object.keys(cases) as Scenario[]).map((key) => (
          <button
            type="button"
            key={key}
            data-scenario={key}
            aria-pressed={key === scenario}
            onClick={() => select(key)}
          >
            {cases[key][0]}
            <small>{session.data?.attempts[key] ? "Blocked" : "→"}</small>
          </button>
        ))}
      </GlassPanel>
      <GlassPanel className="lab-detail">
        <h2>{cases[scenario][0]}</h2>
        {scenario === "fee_payer" && <Chip tone="challenge">MOCK · Compromised payer</Chip>}
        <p>{cases[scenario][1]}</p>
        <p>
          {local
            ? "The browser runs this control, then submits an unsigned attempt. The receipt verifies the missing wallet authorization."
            : "This submits a real testnet attempt against your smart account."}
        </p>
        <Button
          variant="primary"
          icon="play"
          onClick={() =>
            run("Testing account checks", async () => {
              const detail = await session.testAttack(scenario);
              const receipt = await net.attack(scenario);
              const saved = session.data;
              if (!saved || receipt.status !== "FAILED")
                throw Error("Check the transaction result in History.");
              await session.save({
                ...saved,
                attempts: { ...saved.attempts, [scenario]: { hash: receipt.hash, detail } },
              });
            })
          }
        >
          Run attack
        </Button>
        {result && (
          <div className="outcome" data-testid={`receipt-${scenario}`}>
            <h3 className="good">Blocked on chain</h3>
            <p>{result.detail}</p>
            <Tx hash={result.hash}>FAILED · Stellar Expert</Tx>
            <code>{result.hash}</code>
          </div>
        )}
      </GlassPanel>
    </div>
  );
}

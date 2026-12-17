"use client";

import { useState } from "react";
import { decimal, stroops } from "@/lib/amount";
import { shorten, useApp } from "@/lib/app";
import { type ContractResult, vaultApi } from "@/lib/vault";
import { Button, Chip, GlassPanel, Heading, Icon } from "./ui";

const labels = {
  missing_heartbeat: "Missing heartbeat",
  expired_91s: "Heartbeat aged 91 s",
  amount_edit: "Changed amount",
  repeat: "Duplicate payment",
};

export function GuardedChecks() {
  const { vault, go } = useApp();
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<ContractResult>();
  const [error, setError] = useState("");
  if (!vault?.guarded || !vault.headset) return null;
  const payment = vault.account?.history.find((row) => row.detail.startsWith("Guarded V2 · "));
  const verified = !!payment && result?.digest === payment.id;
  const run = async () => {
    if (!payment || running) return;
    setRunning(true);
    setResult(undefined);
    setError("");
    try {
      const report = await vaultApi.contractCheck(vault.revision, payment.id);
      if (
        report.digest !== payment.id ||
        BigInt(report.stroops) !== stroops(payment.amount) ||
        report.checks.length !== 4 ||
        !Object.keys(labels).every((key) => report.checks.includes(key))
      )
        throw Error("The result does not match this payment. Review wallet activity.");
      setResult(report);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not verify this payment.");
    } finally {
      setRunning(false);
    }
  };
  return (
    <GlassPanel className="guarded-checks">
      <div className="spread">
        <Heading as="h2" eyebrow="Guarded V2 · Local Stellar" title="Test your latest payment" />
        {payment ? (
          <Button onClick={run} disabled={running} icon="shield-check">
            {running ? "Checking…" : "Run contract checks"}
          </Button>
        ) : (
          <Button onClick={() => go("wallet")}>Open wallet</Button>
        )}
      </div>
      <p className="sub">
        {payment
          ? `${payment.amount} XLM to ${shorten(payment.party)} · ${shorten(payment.id)}. Replay the signed receipt in an isolated ledger. Your balance stays unchanged.`
          : "Sign a local payment to test its heartbeat, amount and replay protection."}
      </p>
      {error && <p role="alert">{error}</p>}
      {verified && (
        <div className="guarded-result" role="status">
          <div>
            <Icon name="check-circle" />
            Original verified · Rule {result.rule} · {decimal(BigInt(result.stroops))} XLM
          </div>
          {Object.entries(labels).map(([id, title]) => (
            <div key={id}>
              {title}
              <Chip tone="present" icon="shield-check">
                Blocked
              </Chip>
            </div>
          ))}
        </div>
      )}
    </GlassPanel>
  );
}

import { Asset, Networks, StrKey } from "@stellar/stellar-sdk";
import { QRCodeSVG } from "qrcode.react";
import { useState } from "react";
import { Button, Chip, GlassPanel } from "@/components/ui";
import { decimal, stroops } from "@/lib/amount";
import type { Testnet } from "@/lib/browser/chain";
import { type Active, Copy, type Run, type View } from "./shared";

const nativeToken = Asset.native().contractId(Networks.TESTNET);

export function Create({
  session,
  run,
  create,
}: {
  session: Active;
  run: Run;
  create: (amount: bigint) => Promise<void>;
}) {
  const plan = session.data?.plan;
  const [limit, set] = useState(plan ? decimal(BigInt(plan.agentLimit)) : "2.00");
  return (
    <div className="columns create">
      <GlassPanel className="setup">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            run("Preparing your account", () => create(stroops(limit)));
          }}
        >
          <h2>{plan ? "Resume setup" : "Create your smart account"}</h2>
          <p>
            Friendbot funds a separate helper. It pays network fees and deposits 10 test XLM in your
            wallet.
          </p>
          <label>
            Daily agent limit (test XLM)
            <input
              inputMode="decimal"
              required
              maxLength={18}
              disabled={!!plan}
              value={limit}
              onChange={(e) => set(e.target.value)}
            />
          </label>
          <p>
            For 30 days the demo agent can pay only this helper, up to your daily limit. You can
            revoke it in Agent guardrails. Your own payments can use the full wallet balance.
          </p>
          <Button type="submit" variant="primary" icon="wallet">
            {plan ? "Resume setup" : "Create and fund"}
          </Button>
        </form>
      </GlassPanel>
      <GlassPanel className="visual">
        <Chip tone="present" icon="check-circle">
          EEG matched
        </Chip>
        <h2>
          Participant {session.person} · Visit {session.visit}
        </h2>
        <p>
          You unlocked your signer with reading A, {session.day} days after enrollment. Each payment
          rechecks reading B and separate wake data.
        </p>
        <h3>Signer commitment</h3>
        <code>{session.commitment}</code>
        {plan && (
          <>
            <h3>Planned account</h3>
            <code>{plan.wallet}</code>
          </>
        )}
      </GlassPanel>
    </div>
  );
}

export function Receive({ wallet, fund }: { wallet: string; fund: () => void }) {
  return (
    <div className="columns receive">
      <GlassPanel className="qr">
        <QRCodeSVG
          value={wallet}
          size={192}
          level="M"
          marginSize={4}
          title="Stellar smart account address"
        />
        <h2>Receive test XLM</h2>
        <code data-testid="wallet-address">{wallet}</code>
        <Copy value={wallet} />
      </GlassPanel>
      <GlassPanel className="guide">
        <h2>Send from another wallet</h2>
        <p>
          Switch to Stellar testnet. In a wallet that supports contract addresses, send native XLM
          to the C address. No memo is needed.
        </p>
        <h3>Using Stellar Lab</h3>
        <p>
          In{" "}
          <a href="https://lab.stellar.org/" target="_blank" rel="noreferrer">
            Stellar Lab
          </a>
          , select testnet and invoke the native XLM contract’s <strong>transfer</strong> method.
          Use your funded G address as <strong>from</strong>, the C address as <strong>to</strong>{" "}
          and 10,000,000 stroops per XLM. Sign and submit.
        </p>
        <h3>Native XLM contract</h3>
        <code>{nativeToken}</code>
        <p>
          Or have your helper deposit another 10 test XLM. Incoming payments appear automatically in
          History.
        </p>
        <Button icon="arrow-down" variant="primary" onClick={fund}>
          Fund with Friendbot
        </Button>
      </GlassPanel>
    </div>
  );
}

export function Send({
  session,
  net,
  run,
  balance,
  go,
}: {
  session: Active;
  net: Testnet;
  run: Run;
  balance?: bigint;
  go: (view: View) => void;
}) {
  const [to, destination] = useState("");
  const [amount, set] = useState("");
  const [review, confirm] = useState<{ address: string; value: bigint }>();
  const [error, fail] = useState("");
  if (review)
    return (
      <GlassPanel className="narrow review">
        <h2>Review payment</h2>
        <div className="ticket">
          <strong className="amount">{decimal(review.value)} XLM</strong>
          <h3>To</h3>
          <code>{review.address}</code>
        </div>
        <p>
          Visit {session.visit} · Reading B. Noha will recheck the EEG match and wake evidence,
          submit a heartbeat and sign this transfer. The helper pays the fees.
        </p>
        <div className="actions">
          <Button
            variant="primary"
            icon="fingerprint"
            onClick={() =>
              run("Checking presence", async () => {
                await net.send(review.address, review.value);
                go("history");
              })
            }
          >
            Approve with EEG
          </Button>
          <Button onClick={() => confirm(undefined)}>Edit payment</Button>
        </div>
      </GlassPanel>
    );
  return (
    <GlassPanel className="narrow send">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const address = to.trim();
          if (
            (!StrKey.isValidContract(address) && !StrKey.isValidEd25519PublicKey(address)) ||
            address === session.data?.plan.wallet
          )
            return fail("Enter a different valid G or C address.");
          let value: bigint;
          try {
            value = stroops(amount.trim().replace(/^\./, "0."));
          } catch {
            return fail("Use up to seven decimal places.");
          }
          if (balance === undefined || value <= 0n || value > balance)
            return fail("Enter a positive amount up to your available balance.");
          fail("");
          confirm({ address, value });
        }}
      >
        <h2>Send test XLM</h2>
        <label>
          Recipient address
          <input
            placeholder="G… or C…"
            required
            autoComplete="off"
            spellCheck={false}
            value={to}
            onChange={(e) => destination(e.target.value)}
          />
        </label>
        <p>
          Use a funded Stellar testnet account or a contract that accepts XLM. Check the destination
          before signing.
        </p>
        <label className="amount-field">
          Amount in XLM
          <input
            inputMode="decimal"
            required
            maxLength={32}
            placeholder="0.00"
            value={amount}
            onChange={(e) => set(e.target.value)}
          />
        </label>
        <div className="between">
          <small>
            {balance === undefined ? "Reading balance…" : `Available · ${decimal(balance)} XLM`}
          </small>
          <Button disabled={!balance} onClick={() => set(decimal(balance ?? 0n))}>
            Max
          </Button>
        </div>
        {error && <p role="alert">{error}</p>}
        <Button variant="primary" type="submit" disabled={balance === undefined}>
          Review payment
        </Button>
      </form>
    </GlassPanel>
  );
}

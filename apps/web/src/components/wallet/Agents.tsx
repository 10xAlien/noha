import { useState } from "react";
import { Button, Dialog, GlassPanel, Heading, Icon } from "@/components/ui";
import { stroops } from "@/lib/amount";
import { useApp } from "@/lib/app";
import { mock } from "@/lib/engine";
import { vaultApi } from "@/lib/vault";
import { Avatar, available, EmptyState, MissingAccount, numeric, timeOfDay } from "./shared";
import s from "./wallet.module.css";

export function Agents() {
  const { mode, vault, setVault, account, request, present, approve, refresh, toast, unlock, go } =
    useApp();
  const [editor, edit] = useState<"order" | "revoke">();
  const [adding, setAdding] = useState(false);
  const [merchant, setMerchant] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const replay = mode === "replay";
  if (!account || (replay ? !vault : mode !== "mock")) return <MissingAccount />;
  const revoked = account.rules.includes("agent-revoked");
  const rows = account.history.filter(
    (item) =>
      item.kind === "agent" ||
      item.detail === "Agent request denied" ||
      item.detail === "Agent access revoked",
  );
  const cap = numeric(account.agentBudget);
  const exceeds = request && stroops(request.amount) > available(account);
  async function act(send: () => Promise<unknown>, message: string) {
    setPending(true);
    setError("");
    try {
      await send();
      if (mode === "mock") refresh();
      setAdding(false);
      edit(undefined);
      setMerchant("");
      toast(message);
    } catch (reason) {
      const report =
        reason instanceof Error ? reason.message : "Check the local engine connection.";
      if (adding || editor) setError(report);
      else toast(report);
    } finally {
      setPending(false);
    }
  }
  async function deny(id: string) {
    if (mode === "mock") await mock.resolve(id, "deny");
    else if (vault) setVault(await vaultApi.deny(vault.revision, id));
  }
  async function addMerchant() {
    if (mode === "mock") await mock.merchant(merchant);
    else if (vault) setVault(await vaultApi.merchant(vault.revision, merchant.trim()));
  }
  const open = (
    <Button
      icon={account.allowlist.length ? undefined : "arrow-right"}
      variant={account.allowlist.length ? "secondary" : "ghost"}
      disabled={!present}
      className={s.add}
      onClick={() => {
        setError("");
        setAdding(true);
      }}
    >
      Add merchant
    </Button>
  );
  return (
    <div className={s.grid}>
      <GlassPanel data-focus="agents">
        <Heading eyebrow="Waiting" title="Needs your mind" />
        {request ? (
          <div className={s.request}>
            <div className="flex-line">
              <Avatar name={request.merchant} />
              <div className={s.lines}>
                <h2>
                  {request.merchant} asks for {numeric(request.amount)} {request.asset}
                </h2>
                <p>
                  {request.reason} · over your {cap} XLM agent budget
                </p>
              </div>
            </div>
            <div className={s.footer}>
              {!present ? (
                <button type="button" className={s.unlock} onClick={unlock}>
                  Unlock to approve
                </button>
              ) : exceeds ? (
                <span className={s.error}>Over today’s limit</span>
              ) : null}
              <Button
                disabled={pending}
                onClick={() => void act(() => deny(request.id), "Request denied")}
              >
                Deny
              </Button>
              <Button
                disabled={pending || !present || exceeds}
                variant="primary"
                icon="pulse"
                onClick={() =>
                  approve({ recipient: request.merchant, amount: request.amount, agent: request })
                }
              >
                Approve with your mind
              </Button>
            </div>
          </div>
        ) : (
          <EmptyState title={revoked ? "Agent revoked" : "Nothing waiting"}>
            {revoked
              ? "This local agent can no longer request payments."
              : "Requests over the budget will wait here for your approval."}
          </EmptyState>
        )}
        {replay && !revoked && (
          <div className={s.footer}>
            <Button
              disabled={!present || pending}
              onClick={() => {
                setError("");
                edit("revoke");
              }}
            >
              Revoke local agent
            </Button>
            {!request && (
              <Button
                disabled={!present || pending}
                onClick={() => {
                  setError("");
                  edit("order");
                }}
              >
                Simulate request
              </Button>
            )}
          </div>
        )}
      </GlassPanel>
      <GlassPanel>
        <Heading eyebrow="Budget" title="Per payment" />
        <div className={s.budget}>
          <strong>{cap} XLM</strong>
          <span className="sub">then it asks you</span>
        </div>
        <p className={s.info}>
          <Icon name="info-circle" size="sm" />
          {replay
            ? "Signed requests count toward today’s limit. The balance is simulated."
            : "Mock approvals count toward the wallet’s daily limit."}
        </p>
      </GlassPanel>
      <GlassPanel>
        <Heading eyebrow="Activity" title="Agent requests" />
        {!request && !rows.length ? (
          <EmptyState title="No agent payments yet">Requests and payments appear here.</EmptyState>
        ) : (
          <div className={s.log}>
            {request && (
              <div>
                <span className="mono-note">Waiting</span>
                <Icon name="pulse" size="sm" />
                <span>
                  {request.merchant} asked for {numeric(request.amount)} {request.asset}
                </span>
                <span>
                  {numeric(request.amount)} {request.asset}
                </span>
              </div>
            )}
            {rows.map((row) => (
              <div key={row.id}>
                <span className="mono-note">{timeOfDay(row.at)}</span>
                <Icon size="sm" name={row.kind === "agent" ? "check" : "close-circle"} />
                <span>
                  {row.kind === "agent" ? (replay ? "Signed for" : "Paid") : "You denied"}{" "}
                  {row.party}
                </span>
                <span>
                  {numeric(row.amount)} {row.asset}
                </span>
              </div>
            ))}
            {replay && rows.length > 0 && (
              <Button icon="history" onClick={() => go("history")}>
                View history
              </Button>
            )}
          </div>
        )}
      </GlassPanel>
      <GlassPanel>
        <Heading eyebrow="Allowlist" title="Merchants" />
        {account.allowlist.length ? (
          <>
            {account.allowlist.map((name) => (
              <div className={s.contact} key={name}>
                <Avatar name={name} />
                <div className={s.lines}>
                  <span>{name}</span>
                  <span className="mono-note">Allowed</span>
                </div>
              </div>
            ))}
            {open}
          </>
        ) : (
          <EmptyState title="No merchants yet" action={open}>
            The agent can only pay merchants you add.
          </EmptyState>
        )}
        {!present && (
          <button className={s.unlock} type="button" onClick={unlock}>
            Unlock to add a merchant
          </button>
        )}
      </GlassPanel>
      {editor && vault && (
        <Dialog
          label={editor === "order" ? "Simulate request" : "Revoke local agent"}
          locked={pending}
          onClose={() => edit(undefined)}
        >
          <h2>{editor === "order" ? "Simulate request" : "Revoke local agent?"}</h2>
          <form
            className={s.merchant}
            onSubmit={(event) => {
              event.preventDefault();
              const form = new FormData(event.currentTarget);
              const value = (key: string) => String(form.get(key)).trim();
              const revoke = editor === "revoke";
              void act(
                async () =>
                  setVault(
                    await (revoke
                      ? vaultApi.revoke(vault.revision)
                      : vaultApi.request(
                          vault.revision,
                          value("merchant"),
                          value("amount"),
                          value("reason"),
                        )),
                  ),
                revoke ? "Local agent revoked" : "Request ready for review",
              );
            }}
          >
            {editor === "order" ? (
              <>
                <p>
                  Request more than {cap} XLM from an allowed merchant. The local wallet waits for
                  EEG approval.
                </p>
                <label htmlFor="agent-merchant">Merchant</label>
                <select id="agent-merchant" className={s.field} name="merchant">
                  {account.allowlist.map((name) => (
                    <option key={name}>{name}</option>
                  ))}
                </select>
                <label htmlFor="agent-amount">Amount in XLM</label>
                <input
                  id="agent-amount"
                  name="amount"
                  inputMode="decimal"
                  required
                  pattern="[0-9]{1,3}[.][0-9]{2}"
                  defaultValue="72.50"
                />
                <label htmlFor="agent-reason">Reason</label>
                <input
                  id="agent-reason"
                  name="reason"
                  required
                  maxLength={80}
                  defaultValue="Flight reschedule"
                />
              </>
            ) : (
              <p>
                Cancel the pending request and disable new requests for this local wallet. This
                leaves Stellar accounts unchanged.
              </p>
            )}
            {error && (
              <p role="alert" className={s.error}>
                {error}
              </p>
            )}
            <div className={s.footer}>
              <Button onClick={() => edit(undefined)} disabled={pending}>
                Cancel
              </Button>
              <Button
                type="submit"
                variant={editor === "order" ? "primary" : "danger"}
                disabled={!present || pending}
              >
                {editor === "order" ? "Queue for review" : "Revoke access"}
              </Button>
            </div>
          </form>
        </Dialog>
      )}
      {adding && (
        <Dialog label="Add merchant" onClose={() => setAdding(false)} locked={pending}>
          <h2>Add merchant</h2>
          <form
            className={s.merchant}
            onSubmit={(e) => {
              e.preventDefault();
              if (merchant.trim() && present && !pending) void act(addMerchant, "Merchant added");
            }}
          >
            <label htmlFor="merchant-name">{replay ? "Merchant name" : "Mock merchant name"}</label>
            <input
              id="merchant-name"
              maxLength={64}
              value={merchant}
              required
              onChange={(e) => {
                setMerchant(e.currentTarget.value);
                setError("");
              }}
            />
            {(error || !present) && (
              <p role="alert" className={s.error}>
                {!present ? "Unlock to add a merchant" : error}
              </p>
            )}
            <div className={s.footer}>
              <Button onClick={() => setAdding(false)} disabled={pending}>
                Cancel
              </Button>
              <Button
                type="submit"
                variant="primary"
                disabled={!present || pending || !merchant.trim()}
              >
                Add merchant
              </Button>
            </div>
          </form>
        </Dialog>
      )}
    </div>
  );
}

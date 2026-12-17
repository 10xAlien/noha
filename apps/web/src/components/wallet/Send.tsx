import type { Contact } from "@noha/protocol";
import { useRef, useState } from "react";
import { Button, GlassPanel, Heading, Icon } from "@/components/ui";
import { decimal, formatAmount, stroops } from "@/lib/amount";
import { shorten, useApp } from "@/lib/app";
import { Avatar, available, MissingAccount, numeric, ratio, TokenAvatar } from "./shared";
import s from "./wallet.module.css";

// G addresses encode a version byte, 32 public bytes and CRC-16/XMODEM (little endian).
// This is immediate form feedback. The service validates again with the Stellar SDK.
function validAddress(text: string) {
  if (!/^G[A-Z2-7]{55}$/.test(text)) return false;
  let data = 0n;
  for (const character of text)
    data = (data << 5n) | BigInt("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567".indexOf(character));
  if (data >> 272n !== 48n) return false;
  let crc = 0;
  for (let byte = 34; byte >= 2; byte--) {
    crc ^= Number((data >> BigInt(byte * 8)) & 255n) << 8;
    for (let bit = 0; bit < 8; bit++) crc = ((crc << 1) ^ (crc & 0x8000 ? 0x1021 : 0)) & 0xffff;
  }
  return ((crc >> 8) | ((crc & 255) << 8)) === Number(data & 65535n);
}

function ContactLabel({ contact }: { contact: Contact }) {
  return (
    <>
      <Avatar name={contact.name} />
      <span className={s.lines}>
        {contact.name}
        <span className="mono-note">{shorten(contact.address)}</span>
      </span>
    </>
  );
}

const presets = ["10", "25", "50", "Max"];

export function Send() {
  const { account, present, go, approve, unlock, latest } = useApp();
  const [amount, setAmount] = useState("25.00");
  const [choice, setChoice] = useState<string>();
  const [address, setAddress] = useState("");
  const recipientInput = useRef<HTMLInputElement>(null);
  if (!account) return <MissingAccount />;
  const contact =
    choice === undefined ? account.contacts[0] : account.contacts.find((c) => c.name === choice);
  const recipient = contact?.name ?? address;
  const validRecipient = Boolean(contact) || validAddress(address);
  const balance = account.balances.XLM ?? "0";
  const remaining = available(account);
  const parsed = /^[0-9]{1,12}(?:\.[0-9]{0,7})?$/.test(amount) ? stroops(amount) : 0n;
  const error =
    parsed <= 0n
      ? "Enter a positive amount with up to 7 decimals"
      : parsed > stroops(balance)
        ? "Insufficient XLM"
        : parsed > remaining
          ? "Over today’s limit"
          : "";
  const canReview = present && !error && validRecipient;
  const help =
    latest["presence.state"]?.reason === "headset_off"
      ? "Put your headset on to send"
      : "Finish unlocking to send";
  function clear() {
    setChoice("");
    setAddress("");
    requestAnimationFrame(() => recipientInput.current?.focus());
  }
  return (
    <div className={s.grid}>
      <GlassPanel>
        <form
          className={s.form}
          onSubmit={(e) => {
            e.preventDefault();
            if (canReview) approve({ recipient, amount: decimal(parsed) });
          }}
        >
          <div className={s.entry}>
            <div className="spread">
              <label htmlFor="wallet-amount">You send</label>
              <span className={s.switch}>
                <span>
                  <TokenAvatar asset="XLM" /> XLM
                </span>
                <span title="Only XLM transfers are enabled">
                  <TokenAvatar asset="USDC" />
                  USDC
                </span>
              </span>
            </div>
            <div className={s.balance}>
              <input
                id="wallet-amount"
                type="text"
                className={s.amount}
                maxLength={20}
                autoComplete="off"
                inputMode="decimal"
                placeholder="0.00"
                value={amount}
                aria-invalid={!!error}
                aria-describedby="payment-rule"
                data-long={amount.length > 7}
                onChange={(e) => setAmount(e.currentTarget.value)}
                onBlur={() => {
                  if (parsed > 0n) setAmount(decimal(parsed));
                }}
              />
              XLM
            </div>
            <p className={s.note}>{formatAmount(balance)} XLM available</p>
            <div className={s.filters}>
              {presets.map((label) => {
                const value = label === "Max" ? remaining : stroops(label);
                return (
                  <button
                    type="button"
                    key={label}
                    disabled={value <= 0n}
                    aria-pressed={parsed === value}
                    onClick={() => setAmount(decimal(value))}
                  >
                    {label}
                  </button>
                );
              })}
            </div>
          </div>
          <div className={s.recipient}>
            <span id="recipient-label">To</span>
            <div className={s.field} data-invalid={!!recipient && !validRecipient}>
              {contact ? (
                <ContactLabel contact={contact} />
              ) : (
                <input
                  ref={recipientInput}
                  type="text"
                  aria-labelledby="recipient-label"
                  autoComplete="off"
                  autoCapitalize="characters"
                  spellCheck={false}
                  placeholder="Stellar G address"
                  value={address}
                  aria-invalid={!!address && !validRecipient}
                  onChange={(e) => setAddress(e.currentTarget.value.trim())}
                />
              )}
              {!contact && address && (
                <span className={validRecipient ? s.valid : s.error}>
                  <Icon name={validRecipient ? "check-circle" : "close-circle"} size="sm" />
                  {validRecipient ? "Valid" : "Invalid"}
                </span>
              )}
              {recipient && (
                <button type="button" aria-label="Clear recipient" onClick={clear}>
                  <Icon name="close" />
                </button>
              )}
            </div>
          </div>
          <div className={s.gauge}>
            <div className="spread">
              <span id="payment-rule" aria-live="polite" className={error ? s.error : ""}>
                <Icon name={error ? "danger-triangle" : "pulse"} />
                {error || "Approve with your mind"}
              </span>
              <span className="mono-note">{numeric(decimal(remaining))} XLM left today</span>
            </div>
            <div className={s.track} data-error={!!error}>
              <span style={{ width: ratio(parsed, remaining) }} />
            </div>
            <p className="sub">XLM payments only</p>
          </div>
          <div className={s.footer}>
            {!present && (
              <button type="button" onClick={unlock} className={s.unlock}>
                <Icon name="lock-keyhole-minimalistic" size="sm" />
                {help}
              </button>
            )}
            <Button onClick={() => go("wallet")}>Cancel</Button>
            <Button type="submit" variant="primary" disabled={!canReview}>
              Review
            </Button>
          </div>
        </form>
      </GlassPanel>
      <GlassPanel>
        <Heading eyebrow="Contacts" title="Recent" />
        {account.contacts.map((c) => (
          <button
            className={s.contact}
            type="button"
            key={c.address}
            aria-pressed={contact === c}
            onClick={() => {
              setChoice(c.name);
              setAddress("");
            }}
          >
            <ContactLabel contact={c} />
            {contact === c && <Icon name="check" size="sm" />}
          </button>
        ))}
      </GlassPanel>
    </div>
  );
}

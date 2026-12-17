"use client";

import { validAddress } from "@/lib/address";
import { decimal, stroops } from "@/lib/amount";
import s from "./live.module.css";

// Pin named contacts to the same destinations as noha.allowance before enabling confirmation.
const destinations = new Map([
  ["Ada", "GBP7H5KFQCF7ID6NCYR7UIO42X7B5C6QR56Q6YMV6ZBXO3LSAOCQFKB3"],
  ["Leo", "GA2OEIQ4MZJWE5JZW2NPOOIKCHJY3ZXBNPNZ5D5MEROPQ4HDHIW2GOFV"],
  ["Orbit Books", "GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA"],
]);
const contacts = [...destinations.keys()];
export const initialDraft = { recipient: "Ada", amount: "1.00" };
export type Draft = typeof initialDraft;
export type Order = {
  scope: "offline-headset-v2";
  party: string;
  recipient: string;
  commitment: string;
  stroops: number;
  asset: "XLM";
  nonce: string;
};

export function paymentFields({ amount, recipient }: Draft, available?: number) {
  const units = /^\d{1,3}(?:\.\d{1,2})?$/.test(amount) ? stroops(amount) : 0n;
  return {
    display: decimal(units),
    units,
    issue:
      !contacts.includes(recipient) && !validAddress(recipient)
        ? "Choose a contact or enter a valid Stellar G address."
        : units <= 0n
          ? "Enter a positive amount with up to two decimals."
          : available != null && units > BigInt(available)
            ? "Choose an amount within your remaining balance."
            : "",
  };
}

export function matches(order: Order | undefined, draft: Draft, commitment: string | null) {
  return (
    !!order &&
    order.scope === "offline-headset-v2" &&
    order.asset === "XLM" &&
    order.commitment === commitment &&
    order.party === draft.recipient &&
    validAddress(order.recipient) &&
    (destinations.get(order.party) ?? order.party) === order.recipient &&
    Number.isSafeInteger(order.stroops) &&
    order.stroops > 0 &&
    paymentFields(draft).units === BigInt(order.stroops)
  );
}

export function PaymentFields({
  draft,
  change,
  issue,
  disabled,
}: {
  draft: Draft;
  change: (next: Draft) => void;
  issue: string;
  disabled: boolean;
}) {
  return (
    <fieldset className={s.payment} disabled={disabled}>
      <label>
        Recipient
        <input
          list="headset-contacts"
          autoComplete="off"
          spellCheck={false}
          maxLength={56}
          value={draft.recipient}
          placeholder="Contact or G address"
          onChange={(event) => change({ ...draft, recipient: event.target.value.trimStart() })}
        />
        <datalist id="headset-contacts">
          {contacts.map((name) => (
            <option key={name} value={name} />
          ))}
        </datalist>
      </label>
      <label>
        Amount (XLM)
        <input
          inputMode="decimal"
          maxLength={6}
          autoComplete="off"
          value={draft.amount}
          onChange={(event) => change({ ...draft, amount: event.target.value })}
        />
      </label>
      {issue && <p role="status">{issue}</p>}
    </fieldset>
  );
}

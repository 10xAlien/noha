import { decimal, stroops } from "../lib/amount";

const EXPLORER = "https://stellar.expert/explorer/testnet";
export const txLink = (hash: string) => `${EXPLORER}/tx/${hash}`;
export const contractLink = (address: string) => `${EXPLORER}/contract/${address}`;

const thousands = (digits: string) => digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",");

/** 12345000000n → 1,234.50. Every digit that the ledger keeps, and at least two after the point. */
export function money(amount: bigint) {
  const [whole, part] = decimal(amount).split(".");
  return `${thousands(whole)}.${part}`;
}
/** −1.00 or +10.00, with a real minus sign */
export const signed = (amount: bigint | null) =>
  amount === null ? "" : amount < 0n ? `−${money(-amount)}` : `+${money(amount)}`;
/** For drawing only. Money stays exact everywhere else. */
export const xlm = (amount: bigint) => Number(amount) / 10_000_000;

/** What someone typed, in stroops, or null while it is not an amount. */
export function parse(text: string): bigint | null {
  try {
    return stroops(text.replace(/^\./, "0."));
  } catch {
    return null;
  }
}
/** What a money field accepts: a comma counts as a point, everything else but digits is dropped. */
export function typed(text: string): string | null {
  const value = text.replace(",", ".").replace(/[^\d.]/g, "");
  return /^\d{0,12}(\.\d{0,7})?$/.test(value) ? value : null;
}

export const ledger = (n: number) => thousands(String(n));
/** CCNS…NQT6 */
export const short = (address: string) => `${address.slice(0, 4)}…${address.slice(-4)}`;
/** groups of four, for checking an address or a code by eye */
export const four = (text: string) => text.replace(/(.{4})(?=.)/g, "$1 ");

const clock = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  hour: "numeric",
  minute: "2-digit",
});
const calendar = new Intl.DateTimeFormat("en-US", {
  month: "long",
  day: "numeric",
  year: "numeric",
});
const deadline = new Intl.DateTimeFormat("en-US", { dateStyle: "long", timeStyle: "short" });
const plain = (text: string) => text.replace(/\u202f/g, " ");
export const when = (at: number) =>
  Date.now() - at < 60_000 ? "Just now" : plain(clock.format(at));
export const day = (at: number) => calendar.format(at);
/** January 25, 2027 at 4:12 AM */
export const moment = (at: number) => plain(deadline.format(at));

const BASE32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";

/**
 * A complete G or C address (SEP-23): 33 bytes and their CRC-16 in base32. The Stellar SDK checks it
 * again before anything is signed. This copy keeps the SDK out of the landing page.
 */
export function isAddress(text: string) {
  if (!/^[GC][A-Z2-7]{55}$/.test(text)) return false;
  const bytes: number[] = [];
  let bits = 0;
  let value = 0;
  for (const letter of text) {
    value = ((value << 5) | BASE32.indexOf(letter)) & 0xfff;
    bits += 5;
    if (bits < 8) continue;
    bits -= 8;
    bytes.push((value >> bits) & 0xff);
  }
  let crc = 0;
  for (const byte of bytes.slice(0, 33)) {
    crc ^= byte << 8;
    for (let i = 0; i < 8; i++) crc = (crc & 0x8000 ? (crc << 1) ^ 0x1021 : crc << 1) & 0xffff;
  }
  return bytes[33] === (crc & 0xff) && bytes[34] === crc >> 8;
}

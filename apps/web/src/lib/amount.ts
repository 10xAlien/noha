const scale = 10000000n;
export function stroops(input: string): bigint {
  if (!/^\d+(?:\.\d{0,7})?$/.test(input)) throw Error("Invalid XLM amount");
  const [whole, part = ""] = input.split(".");
  return BigInt(whole) * scale + BigInt(part.padEnd(7, "0"));
}
export function decimal(amount: bigint): string {
  if (amount < 0n) return `-${decimal(-amount)}`;
  const part = (amount % scale).toString().padStart(7, "0").replace(/0+$/, "");
  return `${String(amount / scale)}.${part.padEnd(2, "0")}`;
}
export function formatAmount(input: string) {
  if (!input) return "Unavailable";
  const [whole, part] = decimal(
    input.startsWith("-") ? -stroops(input.slice(1)) : stroops(input),
  ).split(".");
  return `${whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",")}.${part}`;
}

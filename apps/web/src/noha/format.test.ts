import { Keypair, StrKey } from "@stellar/stellar-sdk";
import { expect, test } from "vitest";
import { figure } from "./figure";
import { four, isAddress, money, parse, short, signed, typed } from "./format";

test("an address counts only when its checksum fits, exactly as the Stellar SDK decides", () => {
  for (let i = 0; i < 50; i++) {
    const { publicKey } = { publicKey: Keypair.random().rawPublicKey() };
    for (const address of [
      StrKey.encodeEd25519PublicKey(publicKey),
      StrKey.encodeContract(publicKey),
    ]) {
      expect(isAddress(address)).toBe(true);
      const at = 1 + (i % 55);
      const typo = address.slice(0, at) + (address[at] === "A" ? "B" : "A") + address.slice(at + 1);
      expect(isAddress(typo)).toBe(false);
      expect(StrKey.isValidContract(typo) || StrKey.isValidEd25519PublicKey(typo)).toBe(false);
    }
  }
  const secret = StrKey.encodeEd25519SecretSeed(new Uint8Array(32));
  for (const text of [
    "",
    "G",
    secret,
    `${secret} `,
    StrKey.encodeContract(new Uint8Array(32)).toLowerCase(),
  ])
    expect(isAddress(text)).toBe(false);
});

test("money keeps every stroop", () => {
  expect(money(0n)).toBe("0.00");
  expect(money(97_500_001n)).toBe("9.7500001");
  expect(money(12_345_678_900_000_000n)).toBe("1,234,567,890.00");
  expect(signed(-2_500_000n)).toBe("−0.25");
  expect(signed(100_000_000n)).toBe("+10.00");
  expect(signed(null)).toBe("");
});

test("a money field reads what people type", () => {
  expect(typed("1,5")).toBe("1.5");
  expect(typed("12 XLM")).toBe("12");
  expect(typed("0.12345678")).toBeNull();
  expect(typed("1.2.3")).toBeNull();
  expect(parse(".5")).toBe(5_000_000n);
  expect(parse("3.")).toBe(30_000_000n);
  expect(parse("")).toBeNull();
  expect(parse(".")).toBe(0n);
});

test("the wheels show every character of an amount, in order", () => {
  const read = (text: string) =>
    figure(text)
      .wheels.filter(({ w }) => w > 0)
      .map(({ y }) => "0123456789.,"[Math.round((-y / 100) * 12)])
      .join("");
  for (const text of ["0.00", "10.00", "9.7500001", "105,443,902,087.4720871", "12.", "7"])
    expect(read(text)).toBe(text);
  // The point stays on the same wheel, so a longer number never moves a shorter one sideways.
  const point = (text: string) => figure(text).wheels.findIndex(({ y }) => Math.round(y) === -83);
  expect(point("2.00")).toBe(point("1,000.0000001"));
  expect(figure("")).toMatchObject({ em: 0 });
  expect(figure("").wheels).toHaveLength(figure("1.00").wheels.length);
});

test("addresses shorten and group for reading", () => {
  expect(short("CCNSAAAANQT6")).toBe("CCNS…NQT6");
  expect(four("ABCDEFGHI")).toBe("ABCD EFGH I");
});

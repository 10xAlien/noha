import { Asset, Networks } from "@stellar/stellar-sdk";
import { encode } from "uqr";
import { expect, test } from "vitest";
import { planAccount } from "../lib/browser/chain";
import { ATTACKS } from "./attacks";
import { NATIVE_XLM, VERIFIER } from "./facts";
import { modules, path } from "./qr";
import { TOUR } from "./tour";

test("the interface shows the contracts that the wallet really uses", () => {
  const keys = {
    seed: new Uint8Array(32).fill(7),
    publicKey: new Uint8Array(1312),
    sign: (digest: Uint8Array) => digest,
  };
  expect(VERIFIER).toBe(planAccount(keys).verifier);
  expect(NATIVE_XLM).toBe(Asset.native().contractId(Networks.TESTNET));
});

test("the points and the tile draw every module of the address's QR code once", () => {
  const { n, cells } = modules(NATIVE_XLM);
  const { size, data } = encode(NATIVE_XLM, { ecc: "M", border: 0 });
  expect(n).toBe(size);
  expect(new Set(cells.map(String)).size).toBe(cells.length);
  expect(cells.every(([x, y]) => data[y]?.[x])).toBe(true);
  expect(cells.length).toBe(data.flat().filter(Boolean).length);
  expect(path({ n, cells }).match(/M\d+ \d+h1v1h-1z/g)).toHaveLength(cells.length);
});

test("the lab lists ten different attacks and the tour ends in the wallet", () => {
  expect(new Set(ATTACKS.map(({ id }) => id)).size).toBe(10);
  expect(TOUR).toHaveLength(11);
  expect(TOUR.at(-1)?.screen).toBe("wallet");
});

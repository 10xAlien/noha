import { chmodSync, lstatSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { Networks, type rpc } from "@stellar/stellar-sdk";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { loadPayer, readTestnet } from "./testnet-payer.mjs";

let directory: URL;
beforeEach(() => {
  directory = pathToFileURL(`${mkdtempSync(join(tmpdir(), "noha-payer-"))}/`);
});

afterEach(() => {
  vi.unstubAllGlobals();
  rmSync(directory, { recursive: true, force: true });
});

function mockServer(funded: () => boolean, passphrase: string = Networks.TESTNET) {
  return {
    getNetwork: async () => ({ passphrase }),
    getLedgerEntries: async () => ({ entries: funded() ? [{}] : [] }),
  } as unknown as rpc.Server;
}

test("a funded payer reopens privately and wallet and lab sequence numbers are separate", async () => {
  const request = vi.fn();
  vi.stubGlobal("fetch", request);
  const server = mockServer(() => true);
  const wallet = await loadPayer(server, "wallet", directory);
  const lab = await loadPayer(server, "lab", directory);
  expect(lab.publicKey()).not.toEqual(wallet.publicKey());
  expect((await loadPayer(server, "wallet", directory)).publicKey()).toEqual(wallet.publicKey());
  const path = new URL("wallet.key", directory);
  expect(lstatSync(path).mode & 0o777).toEqual(0o600);
  chmodSync(path, 0o644);
  await expect(loadPayer(server, "wallet", directory)).rejects.toThrow("private testnet key");
  expect(request).not.toHaveBeenCalled();
});

test("a Friendbot outage retries the same public key and waits for the ledger", async () => {
  let funded = false;
  const request = vi
    .fn()
    .mockRejectedValueOnce(Error("timeout"))
    .mockImplementationOnce(() => {
      funded = true;
      return Response.json({});
    });
  vi.stubGlobal("fetch", request);
  const payer = await loadPayer(
    mockServer(() => funded),
    "deploy",
    directory,
  );
  expect(request).toHaveBeenCalledTimes(2);
  for (const [url] of request.mock.calls)
    expect(url).toEqual(`https://friendbot.stellar.org/?addr=${payer.publicKey()}`);
  const journal = readFileSync(new URL("funding.local.md", directory), "utf8");
  expect(journal).toContain(payer.publicKey());
  expect(journal).not.toContain(payer.secret());
});

test("the payer refuses other Stellar networks before generating keys or sending requests", async () => {
  const request = vi.fn();
  vi.stubGlobal("fetch", request);
  const server = mockServer(() => true, Networks.PUBLIC);
  await expect(loadPayer(server, "wallet", directory)).rejects.toThrow("Expected Stellar testnet");
  expect(request).not.toHaveBeenCalled();
});

test("a failed ledger read retries, and a missing contract returns immediately", async () => {
  const read = vi.fn().mockRejectedValueOnce(Error("timeout")).mockResolvedValue(7);
  expect(await readTestnet(read)).toBe(7);
  expect(read).toHaveBeenCalledTimes(2);
  const missing = vi.fn().mockRejectedValue({ code: 404 });
  await expect(readTestnet(missing)).rejects.toMatchObject({ code: 404 });
  expect(missing).toHaveBeenCalledTimes(1);
});

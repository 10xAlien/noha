import { createHash, randomBytes } from "node:crypto";
import { appendFileSync, cpSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { Address, Keypair, xdr } from "@stellar/stellar-sdk";
import { expect, test, vi } from "vitest";
import { checkedRelease, reconcileContracts } from "./deploy.mjs";

const release = new URL("../../../contracts/release/", import.meta.url);
const manifest = new URL("../../../deployments/testnet.json", import.meta.url);
const hex = (bytes) => Buffer.from(bytes).toString("hex");

test("the deployed manifest pins the release and byte corruption fails before RPC", () => {
  const { contracts } = JSON.parse(readFileSync(manifest, "utf8"));
  for (const { name, wasmHash } of checkedRelease()) {
    expect(contracts[name].wasmHash).toBe(wasmHash);
    expect(Address.fromString(contracts[name].contractId).toString()).toBe(
      contracts[name].contractId,
    );
  }
  const copy = pathToFileURL(`${mkdtempSync(join(tmpdir(), "noha-wasm-"))}/`);
  try {
    cpSync(release, copy, { recursive: true });
    appendFileSync(new URL("noha_factory.wasm", copy), "corrupt");
    expect(() => checkedRelease(copy)).toThrow("Checksum mismatch");
  } finally {
    rmSync(copy, { recursive: true, force: true });
  }
});

// Empty ledger after a reset. Retain the actual SDK operation encodings and ledger keys.
function resetLedger() {
  const code = new Map();
  const instances = new Map();
  const key = Keypair.random();
  const files = checkedRelease();
  const { contracts } = JSON.parse(readFileSync(manifest, "utf8"));
  const submit = vi.fn(async (label, operation) => {
    const fn = operation.body.invokeHostFunctionOp.hostFunction;
    const result = { hash: hex(randomBytes(32)), deployer: key.publicKey() };
    if (label.startsWith("Upload")) {
      expect(fn.type).toEqual("hostFunctionTypeUploadContractWasm");
      const wasm = fn.value;
      code.set(createHash("sha256").update(wasm).digest("hex"), wasm);
      return result;
    }
    const id = Address.contract(randomBytes(32));
    const name = label.slice("Deploy ".length);
    const storage = [];
    if (name === "account") {
      expect(fn.type).toBe("hostFunctionTypeInvokeContract");
      expect(Address.fromScAddress(fn.value.contractAddress).toString()).toBe(
        contracts.factory.contractId,
      );
    } else {
      expect(fn.type).toBe("hostFunctionTypeCreateContractV2");
      expect(hex(fn.value.executable.value.value)).toBe(contracts[name].wasmHash);
      if (name === "factory") {
        storage.push({ key: xdr.ScVal.scvSymbol("template"), val: fn.value.constructorArgs[0] });
      }
    }
    const hash = Buffer.from(contracts[name].wasmHash, "hex");
    instances.set(id.toString(), {
      executable: { type: "contractExecutableWasm", value: { value: hash } },
      storage,
    });
    return { ...result, value: id.toScVal() };
  });
  const server = {
    getContractWasmByHash: async (hash) => code.get(hash),
    getContractInstance: async (id) => instances.get(id),
    getLedgerEntries: async (...keys) => {
      const entries = [];
      for (const key of keys) {
        if (key.type === "contractCode") {
          const wasm = code.get(hex(key.value.hash.value));
          if (wasm) entries.push({ key, val: { type: "contractCode", value: { code: wasm } } });
        } else {
          const value = instances.get(Address.fromScAddress(key.value.contract).toString());
          if (value)
            entries.push({
              key,
              val: {
                type: "contractData",
                value: { val: { type: "scvContractInstance", value } },
              },
            });
        }
      }
      return { entries: entries.reverse() };
    },
  };
  const run = () =>
    reconcileContracts({
      contracts,
      files,
      server,
      signer: async () => key,
      submit,
      persist: vi.fn(),
    });
  return { instances, contracts, submit, run };
}

test("a reset restores all six contracts, and repeated startup makes zero writes", async () => {
  const { run, submit, contracts, instances } = resetLedger();
  await run();
  expect(submit).toHaveBeenCalledTimes(12);
  expect(instances.size).toBe(6);
  submit.mockClear();
  await run();
  expect(submit).not.toHaveBeenCalled();
  // Losing one policy must also rebind the factory template and its reference wallet.
  instances.delete(contracts.presence.contractId);
  await run();
  expect(submit.mock.calls.map(([label]) => label)).toEqual([
    "Deploy presence",
    "Deploy factory",
    "Deploy account",
  ]);
  expect(contracts.account.factory).toBe(contracts.factory.contractId);
});

test("a code substitution at an existing address stops deployment", async () => {
  const { run, contracts, instances, submit } = resetLedger();
  await run();
  submit.mockClear();
  instances.get(contracts.verifier.contractId).executable.value.value = Buffer.alloc(32);
  await expect(run()).rejects.toThrow("Unexpected executable");
  expect(submit).not.toHaveBeenCalled();
});

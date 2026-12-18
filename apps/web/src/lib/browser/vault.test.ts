import "fake-indexeddb/auto";
import { readFileSync } from "node:fs";
import { ml_dsa44 } from "@noble/post-quantum/ml-dsa.js";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { awake, cutoff, enrollment, participants, replayProbe, visits } from "./replay";
import { openVault } from "./vault";
import { vaultStore } from "./vault-store";

const asset = readFileSync(new URL("../../../public/evidence/replay-v1.json", import.meta.url));
beforeEach(() => {
  vi.stubGlobal("fetch", async () => new Response(asset));
});
afterEach(async () => {
  await (await openVault()).reset();
  vi.unstubAllGlobals();
});

it("requires the pinned replay checksum", async () => {
  vi.resetModules();
  const { enrollment } = await import("./replay");
  vi.stubGlobal("fetch", async () => new Response("{}"));
  await expect(enrollment(5)).rejects.toThrow(/checksum/);
});

it("checks the whole replayed wake interval through confirmation", () => {
  const { wake } = JSON.parse(asset.toString());
  expect(awake(wake)).toBe(true);
  expect(awake({ ...wake, pairs: wake.pairs.slice(1) })).toBe(false);
  wake.pairs[10][1] = wake.cutoff - 0.001;
  expect(awake(wake)).toBe(false);
});

it("matches both independent readings for every listed visit and rejects the other participants", async () => {
  for (const participant of participants) {
    const template = await enrollment(participant);
    await expect(replayProbe(template, participant, 2)).rejects.toThrow(/did not match/);
    for (const candidate of participants) {
      for (const visit of visits(candidate)) {
        const probe = replayProbe(template, candidate, visit);
        if (candidate === participant) {
          const match = await probe;
          expect(match.score).toBeGreaterThanOrEqual(cutoff);
          expect(match.checkSigning()).toBeGreaterThanOrEqual(cutoff);
          expect(match.day).toBeGreaterThan(0);
        } else await expect(probe).rejects.toThrow(/did not match/);
      }
    }
  }
});

it("persists only sealed records and restores the same signer after reload and ML-KEM recovery", async () => {
  const mirror = {
    read: vi.fn(async () => null),
    write: vi.fn(async (_data: string | null) => {}),
  };
  type Data = { wallet: string };
  const vault = await openVault<Data>(mirror);
  expect(vault.person).toBeNull();
  await vault.enroll(5);
  const session = await vault.unlock(5, 4);
  const helperSeed = session.seed.slice();
  const wallet = "test smart account";
  await session.save({ wallet });
  expect((await vaultStore()).key.extractable).toBe(false);
  const stored = (await vaultStore()).record;
  expect(stored).toEqual(mirror.write.mock.calls.at(-1)?.[0]);
  expect(stored).not.toContain(wallet);
  expect(stored).not.toContain(session.commitment);
  const { json, code } = await session.backup();
  expect(json).not.toContain(code);
  expect(json).not.toContain(wallet);
  expect(json).not.toContain(session.commitment);
  expect(JSON.parse(json).kem).toHaveLength(2176);
  session.lock();
  expect(session.seed.every((v) => v === 0)).toBe(true);
  expect(() => session.sign(new Uint8Array(32))).toThrow(/Unlock/);
  await expect(session.backup()).rejects.toThrow(/Unlock/);
  const reopened = await openVault<Data>(mirror);
  expect(reopened.person).toBe(5);
  const next = await reopened.unlock(5, 5);
  expect(next.commitment).toBe(session.commitment);
  expect(next.seed).toEqual(helperSeed);
  expect(next.data).toEqual({ wallet });
  await expect(reopened.restore(json, code)).rejects.toThrow(/replacing/);
  await reopened.reset();
  expect(mirror.write).toHaveBeenLastCalledWith(null);
  expect(next.awake).toBe(false);
  await expect(reopened.restore(json, "0".repeat(64))).rejects.toThrow(/recovery code/);
  const altered = JSON.parse(json);
  altered.kem = (altered.kem[0] === "a" ? "b" : "a") + altered.kem.slice(1);
  await expect(reopened.restore(JSON.stringify(altered), code)).rejects.toThrow(/recovery code/);
  expect(reopened.person).toBeNull();
  await reopened.restore(json, code);
  await expect(reopened.unlock(2, 4)).rejects.toThrow(/did not match/);
  const recovered = await reopened.unlock(5, 4);
  expect(recovered.seed).toEqual(helperSeed);
  expect(recovered.data).toEqual({ wallet });
  const digest = crypto.getRandomValues(new Uint8Array(32));
  const signature = recovered.sign(digest);
  expect(
    ml_dsa44.verify(signature, digest, session.publicKey, {
      context: new TextEncoder().encode("noha:auth:v1"),
    }),
  ).toBe(true);
  expect(ml_dsa44.verify(signature, digest, session.publicKey)).toBe(false);
  expect(() => recovered.sign(new Uint8Array(31))).toThrow(/Invalid account digest/);
});

it("runs six negative controls without modifying the active vault", async () => {
  const vault = await openVault();
  await vault.enroll(5);
  const session = await vault.unlock(5, 4);
  const before = (await vaultStore()).record;
  for (const scenario of [
    "impostor",
    "replay",
    "synthetic",
    "edited",
    "stolen_device",
    "helper_leak",
  ] as const) {
    expect(await session.testAttack(scenario)).toBeTruthy();
  }
  expect((await vaultStore()).record).toBe(before);
  expect(session.sign(new Uint8Array(32))).toHaveLength(2420);
});

it("refuses a stale write from another tab", async () => {
  const vault = await openVault();
  await vault.enroll(2);
  const other = await openVault();
  const session = await other.unlock(2, 5);
  await vault.reset();
  await expect(session.save({})).rejects.toThrow(/another tab/);
  expect((await openVault()).person).toBeNull();
});

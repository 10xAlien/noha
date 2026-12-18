import { hkdf } from "@noble/hashes/hkdf.js";
import { sha256 } from "@noble/hashes/sha2.js";
import { bytesToHex, hexToBytes, randomBytes, utf8ToBytes } from "@noble/hashes/utils.js";
import { ml_dsa44 } from "@noble/post-quantum/ml-dsa.js";
import { ml_kem768 } from "@noble/post-quantum/ml-kem.js";
import type { Attack } from "@noha/protocol";
import { enrollment, replayProbe, wakeSource } from "./replay";
import { type Box, open, seal } from "./vault-crypto";
import { type Mirror, vaultStore } from "./vault-store";

export type { Mirror };

const version = "noha.replay.1";
const backupVersion = "noha.replay.ml-kem-768.1";
const context = utf8ToBytes("noha:auth:v1");

type Credential<T> = {
  template: Awaited<ReturnType<typeof enrollment>>;
  commitment: string;
  entropy: string;
  wrapped: Box;
  data: T | null;
};

export type Session<T> = {
  readonly person: number;
  readonly visit: number;
  readonly data: T | null;
  readonly commitment: string;
  readonly publicKey: Uint8Array;
  readonly seed: Uint8Array;
  readonly score: number;
  readonly awake: boolean;
  readonly day: number;
  readonly epochs: [number, number];
  readonly wakeSource: string;
  lock(): void;
  sign(digest: Uint8Array): Uint8Array;
  save(data: T): Promise<void>;
  backup(): Promise<{ json: string; code: string }>;
  testAttack(scenario: Attack["scenario"]): Promise<string>;
};

export type Vault<T> = {
  readonly person: number | null;
  enroll(person: number): Promise<void>;
  unlock(person: number, visit: number): Promise<Session<T>>;
  restore(json: string, code: string): Promise<void>;
  reset(): Promise<void>;
};

async function derive(secret: Uint8Array, salt: Uint8Array, domain: string) {
  const material = hkdf(sha256, secret, salt, utf8ToBytes(domain), 32);
  try {
    return await crypto.subtle.importKey("raw", material, "AES-GCM", false, ["encrypt", "decrypt"]);
  } finally {
    material.fill(0);
    secret.fill(0);
  }
}

// The public replay is a local matching gate. The device key protects a random
// wrapping secret. Public EEG and participant numbers supply no secret entropy.
function wrapKey<T>(entry: Omit<Credential<T>, "wrapped">) {
  const salt = sha256(utf8ToBytes(JSON.stringify(entry.template.vectors)));
  return derive(hexToBytes(entry.entropy), salt, `${version}/wrap`);
}

async function issue<T>(person: number): Promise<Credential<T>> {
  const template = await enrollment(person);
  const signer = randomBytes(32);
  const helper = randomBytes(32);
  const { publicKey, secretKey } = ml_dsa44.keygen(signer);
  secretKey.fill(0);
  try {
    const commitment = bytesToHex(sha256(publicKey));
    const entry = { template, commitment, entropy: bytesToHex(randomBytes(32)), data: null };
    const wrapped = await seal(
      await wrapKey(entry),
      { signer: bytesToHex(signer), helper: bytesToHex(helper) },
      commitment,
    );
    return { ...entry, wrapped };
  } finally {
    signer.fill(0);
    helper.fill(0);
  }
}

async function recoverKeys<T>(entry: Credential<T>) {
  const keys = await open<{ signer: string; helper: string }>(
    await wrapKey(entry),
    entry.wrapped,
    entry.commitment,
  );
  const signer = hexToBytes(keys.signer);
  const seed = hexToBytes(keys.helper);
  try {
    const pair = ml_dsa44.keygen(signer);
    if (seed.length !== 32 || bytesToHex(sha256(pair.publicKey)) !== entry.commitment) {
      pair.secretKey.fill(0);
      seed.fill(0);
      throw Error("Signer does not match the saved commitment.");
    }
    return { ...pair, seed };
  } finally {
    signer.fill(0);
  }
}

// One-use portable recovery recipient. Keep the random recovery code separate
// from the encrypted file. The file never contains its ML-KEM private key.
function recipient(code: string) {
  const material = hexToBytes(code.trim());
  if (material.length !== 32) throw Error("Invalid recovery code.");
  const seed = hkdf(sha256, material, undefined, utf8ToBytes(backupVersion), 64);
  try {
    return ml_kem768.keygen(seed);
  } finally {
    material.fill(0);
    seed.fill(0);
  }
}

async function backup<T>(entry: Credential<T>) {
  const code = bytesToHex(randomBytes(32));
  const { publicKey, secretKey } = recipient(code);
  secretKey.fill(0);
  const { cipherText, sharedSecret } = ml_kem768.encapsulate(publicKey);
  const key = await derive(sharedSecret, cipherText, backupVersion);
  const box = await seal(key, entry, backupVersion);
  const json = JSON.stringify({ version: backupVersion, kem: bytesToHex(cipherText), ...box });
  return { json, code };
}

async function restore<T>(json: string, code: string) {
  try {
    const file = JSON.parse(json);
    if (file.version !== backupVersion || file.kem.length !== 2176) throw Error();
    const kem = hexToBytes(file.kem);
    const { secretKey } = recipient(code);
    try {
      const shared = ml_kem768.decapsulate(kem, secretKey);
      const key = await derive(shared, kem, backupVersion);
      return await open<Credential<T>>(key, file, backupVersion);
    } finally {
      secretKey.fill(0);
    }
  } catch {
    throw Error("Check the encrypted Noha backup and its recovery code.");
  }
}

function requireOpen(active: boolean) {
  if (!active) throw Error("Unlock the wallet first.");
}

export async function openVault<T>(mirror?: Mirror): Promise<Vault<T>> {
  const store = await vaultStore(mirror);
  let person: number | null = null;
  let active: Session<T> | null = null;
  async function read(): Promise<Credential<T>> {
    const box = JSON.parse(store.record ?? "null");
    if (box?.version !== version) throw Error("No compatible replay vault found.");
    return open<Credential<T>>(store.key, box, version);
  }
  if (store.record) person = (await read()).template.person;
  async function persist(entry: Credential<T>) {
    const box = await seal(store.key, entry, version);
    await store.write(JSON.stringify({ version, ...box }));
    person = entry.template.person;
  }
  function requireEmpty() {
    if (store.record) throw Error("Export a backup and reset this wallet before replacing it.");
  }
  return {
    get person() {
      return person;
    },
    async enroll(person: number) {
      requireEmpty();
      await persist(await issue<T>(person));
    },
    async restore(json: string, code: string) {
      requireEmpty();
      const entry = await restore<T>(json, code);
      const expected = await enrollment(entry.template.person);
      if (JSON.stringify(entry.template) !== JSON.stringify(expected))
        throw Error("Backup uses a different replay model.");
      await persist(entry);
    },
    async reset() {
      active?.lock();
      await store.write(null);
      person = null;
    },
    async unlock(person: number, visit: number) {
      const entry = await read();
      const probe = await replayProbe(entry.template, person, visit);
      const { secretKey, publicKey, seed } = await recoverKeys(entry);
      active?.lock();
      const session: Session<T> = {
        person,
        visit,
        publicKey,
        seed,
        wakeSource,
        commitment: entry.commitment,
        score: probe.score,
        epochs: probe.epochs,
        day: probe.day,
        get awake() {
          return active === session && probe.awake();
        },
        get data() {
          return entry.data;
        },
        sign(digest) {
          requireOpen(active === session);
          if (digest.length !== 32) throw Error("Invalid account digest.");
          probe.checkSigning();
          return ml_dsa44.sign(digest, secretKey, { context });
        },
        lock() {
          if (active === session) active = null;
          secretKey.fill(0);
          seed.fill(0);
          entry.entropy = "";
          entry.data = null;
        },
        async save(data) {
          requireOpen(active === session);
          await persist({ ...entry, data });
          if (active === session) entry.data = data;
        },
        async backup() {
          requireOpen(active === session);
          return backup(entry);
        },
        async testAttack(scenario) {
          requireOpen(active === session);
          switch (scenario) {
            case "impostor":
            case "replay":
            case "synthetic":
            case "edited":
              return probe.checkInput(scenario);
            case "stolen_device": {
              // Exercise the same signer on a separately opened and locked session.
              const copy = await (await openVault<T>()).unlock(person, visit);
              copy.lock();
              try {
                copy.sign(randomBytes(32));
              } catch (error) {
                if (!(error instanceof Error) || error.message !== "Unlock the wallet first.")
                  throw error;
                return "A locked session could not request an ML-DSA signature.";
              }
              throw Error("Unexpected locked-device acceptance.");
            }
            case "helper_leak": {
              const box = JSON.parse(store.record ?? "null");
              await open(store.key, box, version);
              box.ciphertext = (box.ciphertext[0] === "A" ? "B" : "A") + box.ciphertext.slice(1);
              try {
                await open(store.key, box, version);
              } catch (error) {
                if (error instanceof DOMException && error.name === "OperationError")
                  return "AES-GCM rejected an altered copy of the encrypted vault.";
                throw error;
              }
              throw Error("Unexpected acceptance of modified ciphertext.");
            }
            default:
              return "";
          }
        },
      };
      active = session;
      return session;
    },
  };
}

import { aesKey } from "./vault-crypto";

export type Mirror = {
  read(): Promise<string | null>;
  write(value: string | null): Promise<void>;
};

const database = "noha-replay-testnet";
const bucket = "vault";

async function connect(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(database, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(bucket);
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
  });
}

async function read(): Promise<{ key?: CryptoKey; record?: string }> {
  const db = await connect();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction(bucket, "readonly");
    const store = transaction.objectStore(bucket);
    const key = store.get("device");
    const record = store.get("record");
    transaction.oncomplete = () => resolve({ key: key.result, record: record.result });
    transaction.onabort = () => reject(transaction.error);
    db.close();
  });
}

// Compare before replacing so a stale tab cannot overwrite a new enrollment or reset.
async function replace(expected: string | undefined, key: CryptoKey, record: string | null) {
  const db = await connect();
  return new Promise<void>((resolve, reject) => {
    const transaction = db.transaction(bucket, "readwrite");
    const store = transaction.objectStore(bucket);
    const current = store.get("record");
    current.onsuccess = () => {
      if (current.result !== expected) {
        transaction.abort();
      } else if (record === null) {
        store.clear();
      } else {
        store.put(key, "device");
        store.put(record, "record");
      }
    };
    transaction.oncomplete = () => resolve();
    transaction.onabort = () =>
      reject(transaction.error ?? Error("Wallet changed in another tab. Reload to continue."));
    db.close();
  });
}

export async function vaultStore(mirror?: Mirror) {
  const saved = await read();
  let key = saved.key ?? (await aesKey());
  let record = saved.record;
  if (!record && saved.key && mirror) {
    const recovered = await mirror.read();
    if (recovered) {
      await replace(undefined, key, recovered);
      record = recovered;
    }
  }
  return {
    get key() {
      return key;
    },
    get record() {
      return record;
    },
    async write(value: string | null) {
      await replace(record, key, value);
      record = value ?? undefined;
      if (value === null) key = await aesKey();
      // A failed mirror must never make a confirmed ledger action look retryable.
      if (mirror) {
        try {
          await mirror.write(value);
        } catch {
          console.warn("Docker vault mirror unavailable. Your wallet is saved in this browser.");
        }
      }
    },
  };
}

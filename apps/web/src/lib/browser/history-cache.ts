import type { HistoryEntry } from "./history";
import { aesKey, type Box, open, seal } from "./vault-crypto";

export type Snapshot = { first: number; last: number; entries: HistoryEntry[] };
type Record = { key: CryptoKey; box: Box };

// Keep public receipts separate from the signing vault so polling never overwrites
// a concurrent key or account change. The index contains no plaintext addresses.
const name = "noha-testnet-history-v1";
const store = "snapshots";

async function access<T>(
  mode: IDBTransactionMode,
  action: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  const db = await new Promise<IDBDatabase>((resolve, reject) => {
    const request = indexedDB.open(name, 1);
    request.onupgradeneeded = () => request.result.createObjectStore(store);
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
  });
  try {
    return await new Promise<T>((resolve, reject) => {
      const transaction = db.transaction(store, mode);
      const request = action(transaction.objectStore(store));
      transaction.onabort = () => reject(transaction.error);
      transaction.oncomplete = () => resolve(request.result);
    });
  } finally {
    db.close();
  }
}

function index(wallet: string) {
  return crypto.subtle.digest("SHA-256", new TextEncoder().encode(wallet));
}

// Serialize polls across tabs and resets so a late poll cannot recreate erased history.
export function exclusive<T>(task: () => Promise<T>, lock = name): Promise<T> {
  return globalThis.navigator?.locks ? navigator.locks.request(lock, task) : task();
}

export async function cache(wallet: string) {
  const id = await index(wallet);
  const domain = `${name}/${wallet}`;
  const record: Record | undefined = await access("readonly", (store) => store.get(id));
  const key = record?.key ?? (await aesKey());
  const snapshot = record && (await open<Snapshot>(key, record.box, domain));
  return {
    snapshot,
    async save(next: Snapshot) {
      const box = await seal(key, next, domain);
      await access("readwrite", (store) => store.put({ key, box }, id));
    },
  };
}

export function clearHistory(wallet: string) {
  return exclusive(async () => {
    const id = await index(wallet);
    await access("readwrite", (store) => store.delete(id));
  });
}

export function clearAllHistory() {
  return exclusive(async () => {
    await access("readwrite", (store) => store.clear());
  });
}

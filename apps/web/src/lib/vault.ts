import type {
  Alertness,
  Attack,
  EnrollmentQuality,
  TestnetPayment,
  TestnetSetup,
  TestnetState,
  VaultSnapshot,
} from "@noha/protocol";
import { stroops } from "./amount";
import type { Payment } from "./app";
import { engineOrigin, pairedHeaders, pairing } from "./loopback";
import { getAssertion, type PublicKeyCredentialJSON, passkeyRequired } from "./passkey";

export type { LocalProof, VaultSnapshot } from "@noha/protocol";

const url = `${engineOrigin}/vault`;
export const receiptUrl = (id: string) => `${url}/receipts/${encodeURIComponent(id)}`;

export function downloadReceipt(event: React.MouseEvent<HTMLAnchorElement>) {
  if (!pairing()) return;
  event.preventDefault();
  const link = event.currentTarget;
  void fetch(link.href, { headers: pairedHeaders(), cache: "no-store" })
    .then(async (response) => {
      if (!response.ok) throw Error();
      const receipt = await response.json();
      if (!link.href.endsWith(`/${receipt.digest}`) || !/^[a-f0-9]{64}$/.test(receipt.digest))
        throw Error();
      saveReceipt(receipt, receipt.digest);
    })
    .catch(() => {
      link.textContent = "Receipt unavailable · Retry";
    });
}

export function saveReceipt(receipt: object, digest: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([JSON.stringify(receipt)], { type: "application/json" }),
  );
  link.download = `noha-${digest.slice(0, 12)}.json`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
}

async function send(route: string, body?: object, timeout = 180_000) {
  const response = await fetch(url + route, {
    method: body ? "POST" : "GET",
    headers: { ...pairedHeaders(), "Content-Type": "application/json", "X-Noha-Vault": "1" },
    body: body && JSON.stringify(body),
    cache: "no-store",
    signal: AbortSignal.timeout(timeout),
  }).catch(() => {
    throw Error("Check the engine connection and activity before trying again.");
  });
  const data = await response.json();
  if (response.status === 404 && route === "") return undefined;
  if (!response.ok)
    throw Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Vault unavailable. Start make demo and retry.",
    );
  return data;
}

async function action(route: string, body?: object): Promise<VaultSnapshot> {
  const data = await send(route, body);
  if (data?.mode !== "replay" || typeof data.revision !== "string")
    throw Error("Invalid replay response.");
  return data;
}

export const stellarApi = {
  state: (): Promise<TestnetState> => send("/testnet"),
  create: (body: TestnetSetup): Promise<TestnetState> => send("/testnet/create", body),
  pay: (body: TestnetPayment): Promise<TestnetState> => send("/testnet/pay", body),
  async download(session: string) {
    const response = await fetch(`${url}/testnet/receipt/${session}`, {
      cache: "no-store",
      headers: { "X-Noha-Vault": "1" },
    });
    if (!response.ok) throw Error("Could not download the testnet receipt.");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await response.blob());
    a.download = `noha-testnet-${session}.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  },
};
export type ContractResult = {
  digest: string;
  rule: number;
  recipient: string;
  stroops: number;
  spentStroops: number;
  balanceStroops: number;
  ageMs: number;
  checks: string[];
};

export const vaultApi = {
  contractCheck: (revision: string, id: string): Promise<ContractResult> =>
    send(`/guarded/${encodeURIComponent(id)}`, { revision }),
  alertness: (state: Alertness["state"]): Promise<unknown> => send("/alertness", { state }),
  async attack(scenario: Attack["scenario"]): Promise<Attack> {
    const row: Attack = await send(`/attacks/${scenario}`, {}, 300_000);
    if (
      row?.scenario !== scenario ||
      row.step !== "finish" ||
      !["accepted", "blocked", "error"].includes(row.status) ||
      typeof row.detail !== "string" ||
      ((row.status !== "error" || row.hash != null) && !/^[0-9a-f]{64}$/.test(row.hash ?? ""))
    )
      throw Error("Invalid testnet result.");
    return row;
  },
  control: (name: Attack["scenario"]): Promise<Attack> => send(`/controls/${name}`, {}),
  exportKit: (revision: string): Promise<{ archive: string; code: string }> =>
    send("/export", { revision }),
  importKit: (revision: string, archive: string, code: string) =>
    action("/import", { revision, archive, code }),
  erase: (revision: string, commitment: string) =>
    action("/erase", { revision, commitment, confirm: "DELETE" }),
  request: (revision: string, merchant: string, amount: string, reason: string) =>
    action("/request", { revision, merchant, amount, reason }),
  revoke: (revision: string) => action("/revoke", { revision }),
  state: (): Promise<VaultSnapshot | undefined> => send(""),
  preview: (revision: string, person: number): Promise<EnrollmentQuality> =>
    send("/preview", { revision, person }),
  registration: (revision: string): Promise<PublicKeyCredentialCreationOptionsJSON> =>
    send("/registration", { revision }),
  register: (revision: string, credential: PublicKeyCredentialJSON) =>
    action("/register", { revision, credential: JSON.stringify(credential) }),
  enroll: (revision: string, person: number) => action("/enroll", { revision, person }),
  unlock: (revision: string, person: number, minute: number) =>
    action("/unlock", { revision, person, minute }),
  freeze: (revision: string) => action("/freeze", { revision }),
  resume: (revision: string) => action("/resume", { revision }),
  lock: (revision: string) => action("/lock", { revision }),
  restore: (revision: string) => action("/restore", { revision }),
  reissue: (revision: string, minute: number) => action("/reissue", { revision, minute }),
  sign: async (review: VaultSnapshot, person: number, minute: number, payment: Payment) => {
    const draft = {
      revision: review.revision,
      person,
      minute,
      amount: payment.amount,
      recipient: payment.recipient,
      agentId: payment.agent?.id,
    };
    const options: PublicKeyCredentialRequestOptionsJSON | null = passkeyRequired(
      review,
      stroops(payment.amount),
    )
      ? await send("/challenge", draft)
      : null;
    const assertion = options ? JSON.stringify(await getAssertion(options)) : undefined;
    return action("/sign", { ...draft, assertion });
  },
  deny: (revision: string, requestId: string) => action("/deny", { revision, requestId }),
  merchant: (revision: string, name: string) => action("/merchant", { revision, name }),
};

/*
 * The one place where the interface meets the wallet. lib/browser/wallet.ts implements it over the
 * encrypted vault, the smart account and Stellar testnet. The interface never calls the network itself
 * and never shows a number that the wallet has not reported.
 *
 * Three rules keep the motion honest:
 *  1. The real work starts as soon as a method is called. The choreography runs alongside it and waits at
 *     marked beats, so a slow network stretches a pause instead of breaking a morph.
 *  2. `reached(stage)` is called the moment that stage is true, not before.
 *  3. A failure rejects with a `Failure`: a message for people, the exact code and whether to try again.
 *     A recording that belongs to someone else is not a failure: it resolves with 'refused'.
 */
import type { Attack } from "@noha/protocol";

export type Scenario = Attack["scenario"];

export interface Recording {
  participant: number;
  visit: number;
}

export interface Problem {
  message: string;
  /** the exact Stellar, RPC or Friendbot code, for anyone checking */
  code?: string;
  /** running the same step again is safe and can help */
  retry?: boolean;
}

export interface Activity {
  /** event or transaction ID. Also the row's key */
  id: string;
  hash: string;
  /** 'Sent', 'Received', 'Heartbeat', 'Account created' … */
  kind: string;
  counterparty?: string;
  /** milliseconds since 1970 */
  at: number;
  ledger: number;
  /** stroops, negative when they leave the account, null when no money moved */
  amount: bigint | null;
  /** a ledger holds this transaction and refused it */
  refused: boolean;
}

export interface Receipt {
  hash: string;
  ledger: number;
}

export interface AgentState {
  /** stroops a day */
  limit: bigint;
  /** stroops spent since 00:00 UTC, null until the contract has answered */
  spent: bigint | null;
  merchant: string;
  /** milliseconds since 1970 */
  until: number;
  revoked: boolean;
}

export interface WalletState {
  /** false until this browser's vault has been read */
  ready: boolean;
  /** why the vault cannot be read, or '' */
  fatal: string;
  /** the participant whose signal opens this browser's vault, or null when nobody has enrolled */
  enrolled: number | null;
  /** true while the vault is open */
  unlocked: boolean;
  /** the visit that opened it, and the days since enrollment */
  visit: number;
  day: number;
  /** SHA-256 of the ML-DSA-44 public key */
  commitment: string;
  /** the address of the account whose keys and limits are saved, so an interrupted setup resumes, or '' */
  planned: string;
  /** the smart account's C… address, or null while testnet does not hold it */
  account: string | null;
  verifier: string;
  payer: string;
  /** stroops, null until testnet has answered */
  balance: bigint | null;
  ledger: number | null;
  /** newest first */
  activity: Activity[];
  /** older history is still loading */
  catchingUp: boolean;
  /** the last read failed, so these numbers may be old */
  delayed: boolean;
  /** why the account is gone, after a testnet reset */
  notice: string;
  /** when the 90-second heartbeat runs out, in milliseconds since 1970, or null */
  heartbeatUntil: number | null;
  agent: AgentState | null;
  /** attempts that testnet refused, with their receipts */
  attempts: Partial<Record<Scenario, { hash: string; detail: string }>>;
  /** what the running step waits for, in words */
  progress: string;
}

/** A wallet that is not open, before anything is known about it. */
export const closed: WalletState = {
  ready: false,
  fatal: "",
  enrolled: null,
  unlocked: false,
  visit: 0,
  day: 0,
  commitment: "",
  planned: "",
  account: null,
  verifier: "",
  payer: "",
  balance: null,
  ledger: null,
  activity: [],
  catchingUp: false,
  delayed: false,
  notice: "",
  heartbeatUntil: null,
  agent: null,
  attempts: {},
  progress: "",
};

export interface NohaWallet {
  readonly participants: number[];
  readonly enrollVisit: number;
  /** SHA-256 of the public recordings that this wallet replays */
  readonly replay: string;
  /** Docker keeps a second copy of the encrypted vault, outside this browser */
  readonly mirrored: boolean;
  /** a participant's later visits: only these can open a vault */
  visits(participant: number): number[];

  getState(): WalletState;
  /** Calls the listener after every change. Returns a function that stops listening. */
  subscribe(listener: () => void): () => void;
  /** Reads this browser's vault. Safe to call twice. */
  open(): Promise<void>;

  enroll(recording: Recording): Promise<void>;
  unlock(recording: Recording): Promise<"opened" | "refused">;
  /** 'created': testnet holds the account. Resolves when the first deposit has landed. */
  create(limit: bigint, reached: (stage: "created") => void): Promise<void>;
  /**
   * 'matched': the second reading fits. 'alive': the heartbeat is on the ledger. 'signed': the payment is
   * signed and on its way. Resolves when it settles.
   */
  send(
    payment: { to: string; amount: bigint },
    reached: (stage: "matched" | "alive" | "signed") => void,
  ): Promise<Receipt>;
  /** 'matched': the reading fits. Resolves when the new heartbeat is on the ledger. */
  renewHeartbeat(reached: (stage: "matched") => void): Promise<Receipt>;
  /** 'signed': the agent's own key has signed. Resolves when it settles. */
  payAsAgent(amount: bigint, reached: (stage: "signed") => void): Promise<Receipt>;
  revokeAgent(): Promise<Receipt>;
  /** Another Friendbot deposit. Resolves when it has landed. */
  fund(): Promise<Receipt>;
  /** Runs one real attempt. Resolves when testnet has refused it. */
  attack(scenario: Scenario): Promise<void>;
  /** Reads the latest ledger, balance, history and rules. */
  refresh(): Promise<void>;

  /** Saves the backup file and returns its recovery code. */
  exportBackup(): Promise<string>;
  restore(file: File, code: string): Promise<void>;
  /** Erases the vault, device key, cached history and mirror. */
  reset(): Promise<void>;
  /** Closes the vault. A step that still runs can sign and save nothing more. */
  lock(): void;
}

// Generated from noha.protocol by make protocol. Do not edit.

export type EngineEvent =
  | SystemModeEvent
  | EegFrameEvent
  | EegQualityEvent
  | EegBandsEvent
  | AuthScoreEvent
  | AuthTrialEvent
  | VaultNoticeEvent
  | AlphaHistoryEvent
  | PresenceStateEvent
  | AlertnessStateEvent
  | LivenessChallengeEvent
  | LivenessResultEvent
  | ChainTxEvent
  | ChainHeartbeatEvent
  | AgentRequestEvent
  | AttackStepEvent;

/**
 * Schema entry point used by the TypeScript generator.
 */
export interface Protocol {
  event: EngineEvent;
  request:
    | Source
    | Intent
    | Alertness
    | Merchant
    | VaultChange
    | Registration
    | ReadingMinute
    | DayOne
    | ReturnReading
    | LocalTransfer
    | DenyOrder
    | LocalMerchant
    | TestnetSetup
    | TestnetPayment;
  response:
    | Health
    | Sources
    | Enrollment
    | Prompt
    | Account
    | Built
    | Approval
    | Submitted
    | Reissued
    | Metrics
    | Run
    | Requests
    | Resolution
    | EnrollmentQuality
    | VaultSnapshot
    | TestnetState;
}
export interface SystemModeEvent {
  type: "system.mode";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: System;
}
export interface System {
  mode: "mock" | "replay" | "live";
  labels: string[];
}
export interface EegFrameEvent {
  type: "eeg.frame";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: Frame;
}
/**
 * Synthetic display samples only. Suppressed for live and personal recordings.
 */
export interface Frame {
  fs: number;
  channels: Samples;
}
export interface Samples {
  /**
   * @minItems 1
   * @maxItems 512
   */
  AF7: [number, ...number[]];
  /**
   * @minItems 1
   * @maxItems 512
   */
  AF8: [number, ...number[]];
  /**
   * @minItems 1
   * @maxItems 512
   */
  TP9: [number, ...number[]];
  /**
   * @minItems 1
   * @maxItems 512
   */
  TP10: [number, ...number[]];
}
export interface EegQualityEvent {
  type: "eeg.quality";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: Quality;
}
export interface Quality {
  perChannel: ContactQuality;
  overall: number;
}
export interface ContactQuality {
  AF7: number;
  AF8: number;
  TP9: number;
  TP10: number;
}
export interface EegBandsEvent {
  type: "eeg.bands";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: ChannelsBands;
}
export interface ChannelsBands {
  AF7: Bands;
  AF8: Bands;
  TP9: Bands;
  TP10: Bands;
}
export interface Bands {
  delta: number;
  theta: number;
  alpha: number;
  beta: number;
  gamma: number;
}
export interface AuthScoreEvent {
  type: "auth.score";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: Score;
}
export interface Score {
  confidence: number;
  decision: "accept" | "reject" | "pending";
  windows: number;
}
export interface AuthTrialEvent {
  type: "auth.trial";
  ts: number;
  mode: "replay";
  data: Trial;
}
/**
 * One cached offline experiment on public recordings with simulated blink cues.
 */
export interface Trial {
  status: "running" | "verified" | "failed";
  simulatedResponse: true;
  localOnly: true;
  finishedAt: number | null;
}
export interface VaultNoticeEvent {
  type: "vault.state";
  ts: number;
  mode: "replay";
  data: VaultNotice;
}
export interface VaultNotice {
  revision: string;
}
export interface AlphaHistoryEvent {
  type: "eeg.alpha";
  ts: number;
  mode: "replay";
  data: AlphaHistory;
}
/**
 * Normalized alpha band power for up to 30 one-second steps, oldest first.
 */
export interface AlphaHistory {
  /**
   * @minItems 1
   * @maxItems 30
   */
  AF7: [number, ...number[]];
  /**
   * @minItems 1
   * @maxItems 30
   */
  AF8: [number, ...number[]];
  /**
   * @minItems 1
   * @maxItems 30
   */
  TP9: [number, ...number[]];
  /**
   * @minItems 1
   * @maxItems 30
   */
  TP10: [number, ...number[]];
}
export interface PresenceStateEvent {
  type: "presence.state";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: Presence;
}
export interface Presence {
  state: "LOCKED" | "ACQUIRING" | "CHALLENGE" | "PRESENT" | "DEGRADED";
  reason?: ("no_signal" | "poor_contact" | "mismatch" | "challenge_failed" | "headset_off") | null;
  since: number;
}
export interface AlertnessStateEvent {
  type: "alertness.state";
  ts: number;
  mode: "mock" | "replay";
  data: Alertness;
}
/**
 * Operator-controlled fixture. The engine never infers this from a wearer.
 */
export interface Alertness {
  state: "awake" | "drowsy" | "asleep";
}
export interface LivenessChallengeEvent {
  type: "liveness.challenge";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: Challenge;
}
export interface Challenge {
  id: string;
  pattern: number[];
  deadline: number;
}
export interface LivenessResultEvent {
  type: "liveness.result";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: Result;
}
export interface Result {
  id: string;
  passed: boolean;
  simulated: boolean;
}
export interface ChainTxEvent {
  type: "chain.tx";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: Transaction;
}
export interface Transaction {
  intentId: string;
  status: "built" | "signed" | "submitted" | "success" | "failed";
  hash?: string | null;
  explorerUrl?: string | null;
  cost?: Cost | null;
  error?: string | null;
}
export interface Cost {
  cpuInsns: number;
  feeStroops: number;
}
export interface ChainHeartbeatEvent {
  type: "chain.heartbeat";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: Heartbeat;
}
export interface Heartbeat {
  lastAt: number;
  nextAt: number;
  windowSeconds: number;
  hash?: string | null;
}
export interface AgentRequestEvent {
  type: "agent.request";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: AgentRequest;
}
export interface AgentRequest {
  id: string;
  merchant: string;
  amount: string;
  asset: string;
  reason: string;
}
export interface AttackStepEvent {
  type: "attack.step";
  ts: number;
  mode: "mock" | "replay" | "live";
  data: Attack;
}
export interface Attack {
  runId: string;
  scenario:
    | "impostor"
    | "replay"
    | "synthetic"
    | "edited"
    | "stolen_device"
    | "forged_signature"
    | "fee_payer"
    | "helper_leak"
    | "signature_replay"
    | "stale_heartbeat";
  step: string;
  status: "running" | "blocked" | "accepted" | "error";
  detail: string;
  hash?: string | null;
}
export interface Source {
  kind: "replay" | "live";
  subjectId?: string | null;
  streamName?: string | null;
}
export interface Intent {
  kind: "transfer" | "rotate" | "revoke" | "agent_approve";
  params: {
    [k: string]: string;
  };
}
export interface Merchant {
  name: string;
}
export interface VaultChange {
  revision: string;
}
export interface Registration {
  revision: string;
  credential: string;
}
export interface ReadingMinute {
  revision: string;
  minute: number;
}
export interface DayOne {
  revision: string;
  person: number;
}
export interface ReturnReading {
  revision: string;
  minute: number;
  person: number;
}
export interface LocalTransfer {
  revision: string;
  minute: number;
  person: number;
  amount: string;
  recipient: string;
  assertion?: string | null;
  agentId?: string | null;
}
export interface DenyOrder {
  revision: string;
  requestId: string;
}
export interface LocalMerchant {
  revision: string;
  name: string;
}
export interface TestnetSetup {
  revision: string;
  session: string;
  network: "testnet";
  commitment: string;
  recipient?: string | null;
  action: "create-and-fund";
  amount?: string;
}
export interface TestnetPayment {
  revision: string;
  session: string;
  network: "testnet";
  commitment: string;
  recipient?: string | null;
  action: "heartbeat-and-pay";
  wallet: string;
  payer: string;
  amount: string;
  heartbeat: number;
  minute: number;
}
export interface Health {
  mode: "mock" | "replay" | "live";
  engine: boolean;
  chain: boolean;
  data: boolean;
}
export interface Sources {
  mode: "mock" | "replay" | "live";
  sources: Source[];
}
export interface Enrollment {
  mode: "mock" | "replay" | "live";
  state: "idle" | "collecting" | "enrolled";
  progress: number;
}
export interface Prompt {
  mode: "mock" | "replay" | "live";
  challengeId: string;
  pattern: number[];
  deadline: number;
}
export interface Account {
  mode: "mock" | "replay" | "live";
  address: string | null;
  signers: string[];
  rules: string[];
  balances: {
    [k: string]: string;
  };
  lastHeartbeat: number | null;
  dailyCap: string;
  spentToday: string;
  credentialId: string;
  issuedAt: number;
  contacts: Contact[];
  history: Activity[];
  agentBudget: string;
  allowlist: string[];
}
export interface Contact {
  name: string;
  address: string;
}
/**
 * Local wallet activity. An id identifies a row within one local account.
 */
export interface Activity {
  id: string;
  kind: "sent" | "received" | "refused" | "agent";
  party: string;
  asset: string;
  amount: string;
  at: number;
  detail: string;
}
export interface Built {
  mode: "mock" | "replay" | "live";
  intentId: string;
  summary: string;
  requiredFactors: string[];
}
export interface Approval {
  mode: "mock" | "replay" | "live";
  signatureRef: string;
}
export interface Submitted {
  mode: "mock" | "replay" | "live";
  txHash: string | null;
}
export interface Reissued {
  mode: "mock" | "replay" | "live";
  credentialId: string;
}
export interface Metrics {
  mode: "mock" | "replay" | "live";
  measurements: {
    [k: string]: number;
  };
}
export interface Run {
  mode: "mock" | "replay" | "live";
  runId: string;
}
export interface Requests {
  mode: "mock" | "replay" | "live";
  requests: AgentRequest[];
}
export interface Resolution {
  mode: "mock" | "replay" | "live";
  id: string;
  decision: "approve" | "deny";
}
/**
 * Counts of usable first-day intervals. Per-channel counts use the weaker reading.
 */
export interface EnrollmentQuality {
  mode: "replay";
  perChannel: ChannelsInt;
  first: number;
  second: number;
  required: number;
  total: number;
}
export interface ChannelsInt {
  AF7: number;
  AF8: number;
  TP9: number;
  TP10: number;
}
export interface VaultSnapshot {
  mode: "replay";
  revision: string;
  local: boolean;
  muse: boolean;
  guarded?: boolean;
  headset?: boolean;
  museProfile?: string | null;
  people?: number[];
  defaultPerson: number;
  owner: number | null;
  account: Account | null;
  request: AgentRequest | null;
  unlockedUntil: number | null;
  unlockMinute: number | null;
  lastProof: LocalProof | null;
  minutes: number[];
  usedMinutes: number[];
  restoredAt: number | null;
  testnet: boolean;
  persistent: boolean;
  passkey: boolean;
  signal: "preview" | "enrollment" | "return";
}
/**
 * Public metadata for a verified offline authorization.
 */
export interface LocalProof {
  id: string;
  kind: "unlock" | "transfer" | "agent" | "reissue";
  digest: string;
  commitment: string;
  at: number;
  minute: number;
  signatureHash: string;
  passkey: boolean;
}
export interface TestnetState {
  network: "testnet";
  session: string;
  phase: "idle" | "creating" | "funded" | "signing" | "complete" | "failed";
  commitment: string | null;
  payer: string | null;
  wallet: string | null;
  amount: string;
  recipient: string | null;
  error: string | null;
  steps: LedgerStep[];
}
export interface LedgerStep {
  action: "Friendbot" | "deploy" | "fund" | "heartbeat" | "payment";
  hash: string | null;
  status: string;
  ledger: string;
  fee: string;
}

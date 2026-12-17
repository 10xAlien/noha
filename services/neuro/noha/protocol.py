"""Wire contracts. Timestamps are Unix milliseconds. Never send raw personal EEG."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator, model_validator

Mode = Literal["mock", "replay", "live"]
ActivityKind = Literal["sent", "received", "refused", "agent"]
Unit = Annotated[float, Field(ge=0, le=1)]
Positive = Annotated[int, Field(gt=0)]
Timestamp = Annotated[int, Field(ge=0)]
State = Literal["LOCKED", "ACQUIRING", "CHALLENGE", "PRESENT", "DEGRADED"]
Reason = Literal["no_signal", "poor_contact", "mismatch", "challenge_failed", "headset_off"]
Scenario = Literal[
    "impostor",
    "replay",
    "synthetic",
    "edited",
    "stolen_device",
    "forged_signature",
    "fee_payer",
    "helper_leak",
    "signature_replay",
    "stale_heartbeat",
]


class Wire(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Channels[T](Wire):
    AF7: T
    AF8: T
    TP9: T
    TP10: T


class Frame(Wire):
    """Synthetic display samples only. Suppressed for live and personal recordings."""

    fs: Positive
    channels: Channels[Annotated[list[float], Field(min_length=1, max_length=512)]]

    @model_validator(mode="after")
    def same_length(self) -> "Frame":
        if len({len(values) for _, values in self.channels}) != 1:
            raise ValueError("channel lengths differ")
        return self


class Quality(Wire):
    perChannel: Channels[Unit]
    overall: Unit


class Bands(Wire):
    delta: Annotated[float, Field(ge=0)]
    theta: Annotated[float, Field(ge=0)]
    alpha: Annotated[float, Field(ge=0)]
    beta: Annotated[float, Field(ge=0)]
    gamma: Annotated[float, Field(ge=0)]


class Score(Wire):
    confidence: Unit
    decision: Literal["accept", "reject", "pending"]
    windows: Timestamp


class Trial(Wire):
    """One cached offline experiment on public recordings with simulated blink cues."""

    status: Literal["running", "verified", "failed"]
    simulatedResponse: Literal[True]
    localOnly: Literal[True]
    finishedAt: Timestamp | None

    @field_validator("simulatedResponse", "localOnly", mode="before")
    @classmethod
    def require_true(cls, value: object) -> Literal[True]:
        if value is not True:
            raise ValueError("An offline trial requires both simulation and locality flags")
        return True

    @model_validator(mode="after")
    def consistent(self) -> "Trial":
        if (self.status == "running") != (self.finishedAt is None):
            raise ValueError("A completed trial requires a finish time")
        return self


class AuthTrialEvent(Wire):
    type: Literal["auth.trial"]
    ts: Timestamp
    mode: Literal["replay"]
    data: Trial


class Presence(Wire):
    state: State
    reason: Reason | None = None
    since: Timestamp


class AlphaHistory(Wire):
    """Normalized alpha band power for up to 30 one-second steps, oldest first."""

    AF7: Annotated[list[Unit], Field(min_length=1, max_length=30)]
    AF8: Annotated[list[Unit], Field(min_length=1, max_length=30)]
    TP9: Annotated[list[Unit], Field(min_length=1, max_length=30)]
    TP10: Annotated[list[Unit], Field(min_length=1, max_length=30)]


class AlphaHistoryEvent(Wire):
    type: Literal["eeg.alpha"]
    ts: Timestamp
    mode: Literal["replay"]
    data: AlphaHistory


class VaultNotice(Wire):
    revision: str


class VaultNoticeEvent(Wire):
    type: Literal["vault.state"]
    ts: Timestamp
    mode: Literal["replay"]
    data: VaultNotice


class Alertness(Wire):
    """Operator-controlled fixture. The engine never infers this from a wearer."""

    state: Literal["awake", "drowsy", "asleep"]


class AlertnessStateEvent(Wire):
    type: Literal["alertness.state"]
    ts: Timestamp
    mode: Literal["mock", "replay"]
    data: Alertness


class Challenge(Wire):
    id: str
    pattern: list[Positive]
    deadline: Timestamp


class Result(Wire):
    id: str
    passed: bool
    simulated: bool


class Cost(Wire):
    cpuInsns: Timestamp
    feeStroops: Timestamp


class Transaction(Wire):
    intentId: str
    status: Literal["built", "signed", "submitted", "success", "failed"]
    hash: str | None = None
    explorerUrl: str | None = None
    cost: Cost | None = None
    error: str | None = None


class Heartbeat(Wire):
    lastAt: Timestamp
    nextAt: Timestamp
    windowSeconds: Positive
    hash: str | None = None


class AgentRequest(Wire):
    id: str
    merchant: str
    amount: str
    asset: str
    reason: str


class Attack(Wire):
    runId: str
    scenario: Scenario
    step: str
    status: Literal["running", "blocked", "accepted", "error"]
    detail: str
    hash: str | None = None


class System(Wire):
    mode: Mode
    labels: list[str]


class Message[K: str, T](Wire):
    type: K
    ts: Timestamp
    mode: Mode
    data: T

    @model_validator(mode="after")
    def consistent(self) -> "Message[K, T]":
        if isinstance(self.data, System) and self.data.mode != self.mode:
            raise ValueError("conflicting modes")
        if isinstance(self.data, Frame) and self.mode != "mock":
            raise ValueError("only synthetic display frames may leave the engine")
        if isinstance(self.data, Result) and (self.mode == "live") == self.data.simulated:
            raise ValueError("incorrect liveness label")
        return self


Event = Annotated[
    Message[Literal["system.mode"], System]
    | Message[Literal["eeg.frame"], Frame]
    | Message[Literal["eeg.quality"], Quality]
    | Message[Literal["eeg.bands"], Channels[Bands]]
    | Message[Literal["auth.score"], Score]
    | AuthTrialEvent
    | VaultNoticeEvent
    | AlphaHistoryEvent
    | Message[Literal["presence.state"], Presence]
    | AlertnessStateEvent
    | Message[Literal["liveness.challenge"], Challenge]
    | Message[Literal["liveness.result"], Result]
    | Message[Literal["chain.tx"], Transaction]
    | Message[Literal["chain.heartbeat"], Heartbeat]
    | Message[Literal["agent.request"], AgentRequest]
    | Message[Literal["attack.step"], Attack],
    Field(discriminator="type"),
]
events: TypeAdapter[Event] = TypeAdapter(Event)


class Source(Wire):
    kind: Literal["replay", "live"]
    subjectId: str | None = None
    streamName: str | None = None


class Intent(Wire):
    kind: Literal["transfer", "rotate", "revoke", "agent_approve"]
    params: dict[str, str]


class Response(Wire):
    mode: Mode


class Health(Response):
    engine: bool
    chain: bool
    data: bool


class Sources(Response):
    sources: list[Source]


class Enrollment(Response):
    state: Literal["idle", "collecting", "enrolled"]
    progress: Unit


class Prompt(Response):
    challengeId: str
    pattern: list[Positive]
    deadline: Timestamp


class Contact(Wire):
    name: str
    address: str


class Merchant(Wire):
    name: Annotated[str, Field(min_length=1, max_length=64)]


class Activity(Wire):
    """Local wallet activity. An id identifies a row within one local account."""

    id: str
    kind: ActivityKind
    party: str
    asset: str
    amount: str
    at: Timestamp
    detail: str


class Account(Response):
    address: str | None
    signers: list[str]
    rules: list[str]
    balances: dict[str, str]
    lastHeartbeat: Timestamp | None
    dailyCap: str
    spentToday: str
    credentialId: str
    issuedAt: Timestamp
    contacts: list[Contact]
    history: list[Activity]
    agentBudget: str
    allowlist: list[str]


class Built(Response):
    intentId: str
    summary: str
    requiredFactors: list[str]


class Approval(Response):
    signatureRef: str


class Submitted(Response):
    txHash: str | None


class Reissued(Response):
    credentialId: str


class Metrics(Response):
    measurements: dict[str, float]


class Run(Response):
    runId: str


class Requests(Response):
    requests: list[AgentRequest]


class Resolution(Response):
    id: str
    decision: Literal["approve", "deny"]


class LocalProof(Wire):
    """Public metadata for a verified offline authorization."""

    id: str
    kind: Literal["unlock", "transfer", "agent", "reissue"]
    digest: str
    commitment: str
    at: Timestamp
    minute: Positive
    signatureHash: str
    passkey: bool


class EnrollmentQuality(Wire):
    """Counts of usable first-day intervals. Per-channel counts use the weaker reading."""

    mode: Literal["replay"]
    perChannel: Channels[int]
    first: int
    second: int
    required: Positive
    total: Positive


class VaultSnapshot(Wire):
    mode: Literal["replay"]
    revision: str
    local: bool
    muse: bool
    guarded: bool = False
    headset: bool = False
    museProfile: str | None = None
    people: list[int] = Field(default_factory=list[int])
    defaultPerson: int
    owner: int | None
    account: Account | None
    request: AgentRequest | None
    unlockedUntil: Timestamp | None
    unlockMinute: Positive | None
    lastProof: LocalProof | None
    minutes: list[Positive]
    usedMinutes: list[Positive]
    restoredAt: Timestamp | None
    testnet: bool
    persistent: bool
    passkey: bool
    signal: Literal["preview", "enrollment", "return"]


class VaultChange(Wire):
    revision: Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]


class Registration(VaultChange):
    credential: Annotated[str, Field(min_length=1, max_length=32768)]


class DayOne(VaultChange):
    person: Annotated[int, Field(ge=0, le=124)]


class ReadingMinute(VaultChange):
    minute: Annotated[int, Field(ge=1, le=5)]


class ReturnReading(DayOne, ReadingMinute):
    pass


class LocalTransfer(ReturnReading):
    amount: Annotated[str, Field(min_length=1, max_length=20)]
    recipient: Annotated[str, Field(min_length=1, max_length=56)]
    assertion: Annotated[str, Field(min_length=1, max_length=16384)] | None = None
    agentId: Annotated[str, Field(max_length=64)] | None = None


class DenyOrder(VaultChange):
    requestId: Annotated[str, Field(min_length=1, max_length=64)]


class LocalMerchant(VaultChange):
    name: Annotated[str, Field(min_length=1, max_length=64)]


TESTNET_AMOUNT = r"^(1\.00|0\.(0[1-9]|[1-9][0-9]))$"
TestnetAmount = Annotated[str, Field(pattern=TESTNET_AMOUNT)]
PublicKey = Annotated[str, Field(pattern="^G[A-Z2-7]{55}$")]


class TestnetReview(VaultChange):
    session: Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]
    network: Literal["testnet"]
    commitment: Annotated[str, Field(pattern="^[a-f0-9]{64}$")]
    recipient: PublicKey | None = None  # None returns the deposit to the disposable fee payer.


class TestnetSetup(TestnetReview):
    action: Literal["create-and-fund"]
    amount: TestnetAmount = "1.00"


class TestnetPayment(TestnetReview):
    action: Literal["heartbeat-and-pay"]
    wallet: Annotated[str, Field(pattern="^C[A-Z2-7]{55}$")]
    payer: PublicKey
    amount: TestnetAmount
    heartbeat: Annotated[int, Field(ge=1, le=5)]
    minute: Annotated[int, Field(ge=1, le=5)]


class LedgerStep(Wire):
    action: Literal["Friendbot", "deploy", "fund", "heartbeat", "payment"]
    hash: Annotated[str, Field(pattern="^[0-9a-f]{64}$")] | None
    status: Annotated[str, Field(pattern=r"^([A-Z_]+|HTTP [0-9]{3})$")]
    ledger: Annotated[str, Field(pattern=r"^(unavailable|[0-9]{1,19})$")]
    fee: Annotated[str, Field(pattern=r"^(unavailable|[0-9]{1,19})$")]


class TestnetState(Wire):
    network: Literal["testnet"]
    session: str
    phase: Literal["idle", "creating", "funded", "signing", "complete", "failed"]
    commitment: str | None
    payer: str | None
    wallet: str | None
    amount: TestnetAmount
    recipient: PublicKey | None
    error: str | None
    steps: list[LedgerStep]


class Protocol(Wire):
    """Schema entry point used by the TypeScript generator."""

    event: Event
    request: (
        Source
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
        | TestnetPayment
    )
    response: (
        Health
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
        | TestnetState
    )

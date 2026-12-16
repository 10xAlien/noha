# Platform boundaries

The [protocol](../packages/protocol/README.md) uses Pydantic validation before WebSocket serialization. The web client imports generated declarations. CI rejects generated-file drift.

```mermaid
flowchart LR
  EDF[Public PhysioNet EDF] -->|SHA-256| FIF[Local MNE cache]
  FIF --> Summaries[Band power and variation]
  Summaries -->|replay| View[Loopback event monitor]
  Mock[Scripted REST and WebSocket service] -->|mock| View
  FIF --> Encoder[EEG spectral metric]
  Encoder --> Check[Fresh matches and simulated blink response]
  Check --> Gate[Disposable Python vault]
  Gate -->|local proof status only| View
  Synthetic[Synthetic test vectors] --> Gate
  Gate -->|public key and signature| SDK[TypeScript testnet runner]
  SDK -->|Ed25519 envelope| Account[Noha account]
  Account --> Verifier[CAP-87 verifier]
  Account --> Presence[Heartbeat window]
  Account --> Cap[Rolling allowance]
  Account --> Asset[Native XLM contract]
```

The UI demo and the testnet runner have separate trust boundaries. The [presence state machine](PRESENCE.md) consumes categorical evidence from the [experiment](AUTHENTICATION.md). The [live adapter](LIVE.md) only has access to a separate local proof path. The public replay signer independently builds [two testnet intents](INTENT.md). A production integration would require an independently validated identity model, detector, authenticated local session and confirmation of the actual intent before each unlock. The current code deliberately exposes no generic signing API.

The [immutable account](../contracts/noha-account/README.md) narrows authorization to one invocation with one selected rule. The heartbeat rule authenticates the account without needing a heartbeat first. The transfer rule requires all registered factors, policy freshness, a positive transfer from this account and the spending limit. The account can inspect only on-chain authorization data. It cannot establish how the signer unlocked.

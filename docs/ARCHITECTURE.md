# Platform boundaries

The [protocol](../packages/protocol/README.md) uses Pydantic validation before WebSocket serialization. The web client imports generated declarations. CI rejects generated-file drift.

```mermaid
flowchart LR
  EDF[Public PhysioNet EDF] -->|SHA-256| FIF[Local MNE cache]
  FIF --> Summaries[Band power and variation]
  Summaries -->|replay| View[Neural Console and Attack Lab]
  Mock[Local synthetic signals and wallet] -->|mock| View
  Checks[Fixed defensive checks] --> Mock
  History[Archived controls and aggregate metrics] -->|replay| View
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

The browser connects to one loopback engine. `make demo` serves public EEG summaries, [historical evidence](CONTROLS.md) and the status of one offline signature trial. `make dev` serves synthetic channel samples, [mock wallet operations and local checks](../apps/mock/README.md). Only this mock service accepts browser approval requests. The simulated account changes in memory. The mock recovery kit contains a credential label, issue time and format version.

The browser and the testnet runner have separate trust boundaries. The [presence state machine](PRESENCE.md) consumes categorical evidence from the [experiment](AUTHENTICATION.md). The [live adapter](LIVE.md) only has access to a separate local proof path. The public replay signer independently builds [two testnet intents](INTENT.md). A production integration would require an independently validated identity model, detector, authenticated local session and confirmation of the actual intent before each unlock. The current code deliberately exposes no generic signing API.

The [immutable account](../contracts/noha-account/README.md) narrows authorization to one invocation with one selected rule. The heartbeat rule authenticates the account without needing a heartbeat first. The transfer rule requires all registered factors, policy freshness, a positive transfer from this account and the spending limit. The account can inspect only on-chain authorization data. It cannot establish how the signer unlocked.

## Local cross-day experiments

```mermaid
flowchart LR
  Lab[Paired public lab recordings] --> Quality[Aligned clean intervals]
  Quality --> Phase[Spectral shape and phase]
  Phase --> Helper[Sealed day credential]
  Device[Random local device key] --> Helper
  Backup[ML-KEM restore] --> Helper
  Helper -->|ML-DSA public proofs| Host[Isolated Soroban host]
  Host -->|Heartbeat confirmation| Short[Load separate short reading]
  Short --> Phase
  Host --> Branches[Check balance at 40, 90 and 91 seconds]
  Virtual[Virtual CTAP2 authenticator] -->|ES256 assertion| V2[Guarded account]
  Host --> V2
  Agent[Ephemeral Ed25519 agent] --> V2
  V2 --> Caps[Merchant and shared daily limits]
```

The [time-window experiment](PROOF.md#a-fresh-reading-inside-the-window) runs on V1. The [guarded V2 account](../contracts/noha-guarded/README.md) exercises agent and passkey policies separately. Neither experiment sends a public transaction or signs a browser-supplied digest. V2 verifies an assertion for one exact localhost origin. Credential registration, authenticator provenance and the approval display remain outside the contract. The [read-only evidence feed](CONTROLS.md) serves archived reports independently of each private local run.

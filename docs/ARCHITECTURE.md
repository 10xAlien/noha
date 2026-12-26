# Platform boundaries

## Browser wallet

`make demo` and the Vercel deployment serve a [static wallet](../apps/web/src/lib/browser). It checks the [public replay features](datasets.md), matches recordings, signs with ML-DSA-44 and calls Stellar testnet from the browser. The [vault](../apps/web/src/lib/browser/vault.ts) stores an encrypted enrollment, wrapped signer, separate helper seed and account details in IndexedDB. [Docker](../scripts/serve-demo.mjs) also mirrors ciphertext to a volume using a per-browser cookie. The non-extractable device key stays in IndexedDB. A portable backup has its own ML-KEM recovery key.

A [Guarded account](../contracts/noha-guarded/README.md) handles all owner payments and [Attack Lab](CONTROLS.md) attempts. A separate payer covers fees. Noha submits a [heartbeat](PRESENCE.md#docker-replay) before each owner transfer and reads public transfer events and receipts into an encrypted history cache. When testnet is unavailable the app reports the error and keeps the saved account.

The [interface](../apps/web/src/noha) is one shell in the root layout, above the routes. The landing hero, sign-in and the dashboard share its canvas, sidebar, number and main button, which never unmount. A [director](../apps/web/src/noha/director.ts) in plain TypeScript plays each step on a [timeline](../apps/web/src/noha/timeline.ts) that waits for the vault or the ledger. It reaches the wallet only through a [typed contract](../apps/web/src/noha/wallet.ts), which the [browser wallet](../apps/web/src/lib/browser/wallet.ts) implements. Builds without the wallet draw the landing hero alone.

## Native research console

The [protocol](../packages/protocol/README.md) uses Pydantic validation before WebSocket serialization. The web client imports generated declarations. CI rejects generated-file drift.

```mermaid
flowchart LR
  EDF[Public PhysioNet EDF] -->|SHA-256| FIF[Local MNE cache]
  FIF --> Summaries[Band power and variation]
  Summaries -->|replay| View[Neural Console and Attack Lab]
  FIF -->|simulated blink cues| DayVault[Sealed cross-day signer]
  Muse[HEROIC Muse 2] -->|SHA-256| Joint[Cross-day encoder]
  Visits[OpenNeuro or private paired EEG] --> Joint
  Joint --> DayVault
  View -->|reviewed instruction fields| Wallet[Local replay wallet]
  Wallet -->|local digest| DayVault
  DayVault -->|ML-DSA signature| Wallet
  Authenticator[Optional WebAuthn passkey] -->|same digest| Wallet
  Wallet -->|verified receipt and balances| View
  Mock[Local synthetic signals and wallet] -->|mock| View
  Checks[Fixed defensive checks] --> Mock
  History[Archived controls and aggregate metrics] -->|replay| View
  FIF --> Encoder[EEG spectral metric]
  Encoder --> Check[Fresh matches and simulated blink response]
  Check --> Gate[Disposable Python vault]
  Gate -->|local proof status only| View
  Synthetic[Synthetic test vectors] --> Gate
  Gate -->|public key and signature| SDK[TypeScript testnet runner]
  DayVault -->|reviewed testnet authorization| SDK
  SDK -->|Ed25519 envelope| Account[Noha account]
  Account --> Verifier[CAP-87 verifier]
  Account --> Presence[Heartbeat window]
  Account --> Cap[Rolling allowance]
  Account --> Asset[Native XLM contract]
```

The browser connects to one loopback engine. `make dev` serves [mock wallet operations and local checks](../apps/mock/README.md). `NOHA_MOCK=1 make demo` starts the same simulator in Docker. The native OpenNeuro launch (`make demo-native`) also starts an independent PhysioNet signature trial with simulated blinks. Configuring private files skips that trial.

## Paired local wallet

[`make wallet-local`](UNIFIED_WALLET.md) opens one browser origin and one loopback API. A launch capability protects the replay vault, evidence stream and mounted headset API. The headset session has its own consent token, balance, classifier and key. Neither mode can submit a payment to a network.

The public Muse S profile verifies its manifest and source ranges, excludes the enrollment owner from the fixed reference panel and accepts chronological halves of the same return visit for unlocking and signing. Each approval runs [Guarded V2 Wasm](GUARDED_LOCAL.md) on an isolated host. The wallet binds the opening counters to the signed review and updates local history only after success. A [checkpoint](PORTABLE.md) tracks archive freshness in the same installation.

## Cross-day browser approval

1. The [recording reader](../services/neuro/noha/recordings.py) verifies public byte ranges or [two private visits](RECORDINGS.md). Two first-day readings seal an ML-DSA signer with a BCH helper and device key. The [Muse reader](../services/neuro/noha/muse_recordings.py) pairs an enrollment visit with separate unlock and payment readings on a later date. New OpenNeuro enrollments use [Weighted](../ml/WEIGHTED.md). Imported cap recordings use [Margin with short or extended enrollment](../ml/INDEPENDENT.md). Existing credentials retain their original encoder. Raw EEG stays local. The browser receives variation and band power.
2. A return reading must recover the key and sign a fresh unlock challenge. The [wallet](../services/neuro/noha/replay_vault.py) verifies the enrolled commitment and opens a 90-second window. Each payment needs a separate unused reading in that window.
3. The engine checks the balance, daily cap and any agent order. It constructs the [instruction](../services/neuro/noha/receipt.py) with the signer, nonce, reading, amount, recipient, unlock digest and expiry. An enrolled [passkey](../services/neuro/noha/passkey.py) adds an assertion over the same digest for payments above 100 XLM.
4. After verification, the engine updates the simulated balance and records the authorization in a local Markdown journal. The browser can download and independently verify the JSON receipt. Restore uses ML-KEM to bind the same signer to a new device key. Restore and reissue require a fresh unlock before spending.

Session state stays in memory by default. Optional [encrypted snapshots](../services/neuro/noha/vault/session_store.py) use macOS Keychain and preserve the wallet across restarts. The unlocked state always ends with the process.

## Testnet boundary

The native research [testnet controller](../services/neuro/noha/testnet.py) accepts only a setup review and a payment review pinned to the same amount and recipient. One SDK process sends public ledger events to the engine over private pipes. The engine reconstructs the [heartbeat and transfer intents](INTENT.md#browser-approval) and signs with different return readings. Refreshing the browser reads the same session without resubmitting. Testnet operations leave the local balance untouched.

The [presence state machine](PRESENCE.md) consumes categorical evidence from the [experiment](AUTHENTICATION.md). The [live adapter](LIVE.md) only has access to a separate local proof path. The public replay signer independently builds [two testnet intents](INTENT.md). A production integration would require an independently validated identity model, detector, authenticated local session and confirmation of the actual intent before each unlock. The current code deliberately exposes no generic signing API.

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

The [time-window experiment](PROOF.md#a-fresh-reading-inside-the-window) runs on V1. The [guarded V2 account](../contracts/noha-guarded/README.md) exercises agent and passkey policies separately. The isolated host checks remain offline. The [separate testnet run](../deployments/guarded.json) used disposable credentials to test escalation and revocation. V2 verifies an assertion for one exact localhost origin. Credential registration, authenticator provenance and the approval display remain outside the contract. The [read-only evidence feed](CONTROLS.md) serves archived reports independently of each private local run.

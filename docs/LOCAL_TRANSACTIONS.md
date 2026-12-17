# Recorded local account calls

These are local Wasm runs on simulated ledgers. The [testnet transaction ledger](TRANSACTIONS.md) lists public transactions separately. Calls below had no transaction hashes, fees or network effect. The branch label identifies the simulated ledger, authorization or role. Case numbers enumerate local ledger cases within a run. Each run issued separate credentials. No signing materials, challenges or neural measurements are recorded.

Every new invocation of `make proof`, `make proof-agent`, `make proof-passkey`, `make proof-phase`, `make proof-paced` or `make proof-control` writes a separate Markdown file under the ignored `.cache/proof/` directory. In the sequential experiment the host confirms a heartbeat before the driver attempts the payment. A local denial leaves that account unpaid. In the other experiments only complete pairs reach the host. All denials stay in the corresponding denominators.

## First local runs

### Local presence boundary · Public EEG replay · OpenNeuro ds004148

Local Soroban Wasm host, private network ID, simulated clock and issuer. Each case forks one post-heartbeat ledger. Only the timestamp changes. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 16, enrolled 15, heartbeat signatures 10, restored signatures 11, complete pairs 9. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |
| 2 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 2 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 2 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 2 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 2 | 90 s | Report expiry | False | 490 | 10 |
| 2 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 2 | 91 s | Report expiry | True | 500 | 0 |
| 3 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 3 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 3 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 3 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 3 | 90 s | Report expiry | False | 490 | 10 |
| 3 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 3 | 91 s | Report expiry | True | 500 | 0 |
| 4 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 4 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 4 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 4 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 4 | 90 s | Report expiry | False | 490 | 10 |
| 4 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 4 | 91 s | Report expiry | True | 500 | 0 |
| 5 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 5 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 5 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 5 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 5 | 90 s | Report expiry | False | 490 | 10 |
| 5 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 5 | 91 s | Report expiry | True | 500 | 0 |
| 6 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 6 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 6 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 6 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 6 | 90 s | Report expiry | False | 490 | 10 |
| 6 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 6 | 91 s | Report expiry | True | 500 | 0 |
| 7 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 7 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 7 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 7 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 7 | 90 s | Report expiry | False | 490 | 10 |
| 7 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 7 | 91 s | Report expiry | True | 500 | 0 |
| 8 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 8 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 8 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 8 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 8 | 90 s | Report expiry | False | 490 | 10 |
| 8 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 8 | 91 s | Report expiry | True | 500 | 0 |
| 9 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 9 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 9 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 9 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 9 | 90 s | Report expiry | False | 490 | 10 |
| 9 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 9 | 91 s | Report expiry | True | 500 | 0 |

### Agent escalation · Public EEG replay · OpenNeuro ds004148

Local Soroban Wasm host, private network ID, simulated clock and issuer. An agent spends under a merchant budget and requests escalation. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 16, enrolled 15, heartbeat signatures 11, restored signatures 10, complete pairs 10. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 1 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 1 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 1 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 1 | Neural | Heartbeat | Accepted | 495 | 5 |
| 1 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 1 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 1 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 2 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 2 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 2 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 2 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 2 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 2 | Neural | Heartbeat | Accepted | 495 | 5 |
| 2 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 2 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 2 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 3 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 3 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 3 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 3 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 3 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 3 | Neural | Heartbeat | Accepted | 495 | 5 |
| 3 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 3 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 3 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 4 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 4 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 4 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 4 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 4 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 4 | Neural | Heartbeat | Accepted | 495 | 5 |
| 4 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 4 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 4 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 5 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 5 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 5 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 5 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 5 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 5 | Neural | Heartbeat | Accepted | 495 | 5 |
| 5 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 5 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 5 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 6 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 6 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 6 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 6 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 6 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 6 | Neural | Heartbeat | Accepted | 495 | 5 |
| 6 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 6 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 6 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 7 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 7 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 7 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 7 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 7 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 7 | Neural | Heartbeat | Accepted | 495 | 5 |
| 7 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 7 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 7 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 8 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 8 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 8 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 8 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 8 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 8 | Neural | Heartbeat | Accepted | 495 | 5 |
| 8 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 8 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 8 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 9 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 9 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 9 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 9 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 9 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 9 | Neural | Heartbeat | Accepted | 495 | 5 |
| 9 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 9 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 9 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 10 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 10 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 10 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 10 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 10 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 10 | Neural | Heartbeat | Accepted | 495 | 5 |
| 10 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 10 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 10 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |

## Additional isolated controls

Each heading starts a separate run with a fresh ledger. The first passkey fixtures had a 200-unit limit. Its duplicate denial also exceeded that cap. One browser batch ended before submitting any local account calls. Retrying with distinct profiles per virtual authenticator completed the run.

### Local presence boundary · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Each case forks one post-heartbeat ledger. Only the timestamp changes. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |

### Local presence boundary · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Each case forks one post-heartbeat ledger. Only the timestamp changes. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |

### Agent escalation · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. An agent spends under a merchant budget and requests escalation. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 1 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 1 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 1 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 1 | Neural | Heartbeat | Accepted | 495 | 5 |
| 1 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 1 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 1 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |

### High-value authorization · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Neural | Heartbeat | Accepted | 500 | 0 |
| 1 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 1 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 1 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 1 | Joint | Duplicate transfer | Rejected | 350 | 150 |

### High-value authorization · Public EEG replay · OpenNeuro ds004148

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 16, enrolled 15, heartbeat signatures 10, restored signatures 10, complete pairs 10. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Neural | Heartbeat | Accepted | 500 | 0 |
| 1 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 1 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 1 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 1 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 2 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 2 | Neural | Heartbeat | Accepted | 500 | 0 |
| 2 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 2 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 2 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 2 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 3 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 3 | Neural | Heartbeat | Accepted | 500 | 0 |
| 3 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 3 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 3 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 3 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 4 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 4 | Neural | Heartbeat | Accepted | 500 | 0 |
| 4 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 4 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 4 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 4 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 5 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 5 | Neural | Heartbeat | Accepted | 500 | 0 |
| 5 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 5 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 5 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 5 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 6 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 6 | Neural | Heartbeat | Accepted | 500 | 0 |
| 6 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 6 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 6 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 6 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 7 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 7 | Neural | Heartbeat | Accepted | 500 | 0 |
| 7 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 7 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 7 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 7 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 8 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 8 | Neural | Heartbeat | Accepted | 500 | 0 |
| 8 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 8 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 8 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 8 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 9 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 9 | Neural | Heartbeat | Accepted | 500 | 0 |
| 9 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 9 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 9 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 9 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 10 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 10 | Neural | Heartbeat | Accepted | 500 | 0 |
| 10 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 10 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 10 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 10 | Joint | Duplicate transfer | Rejected | 350 | 150 |

## Full replay tour

The high-value fixture now allows 300 units per day, enough to fund the same operation twice. The first 150 moved and the second invocation failed without changing either balance.

### Local presence boundary · Public EEG replay · OpenNeuro ds004148

Local Soroban Wasm host, private network ID, simulated clock and issuer. Each case forks one post-heartbeat ledger. Only the timestamp changes. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 16, enrolled 15, heartbeat signatures 10, restored signatures 10, complete pairs 9. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |
| 2 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 2 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 2 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 2 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 2 | 90 s | Report expiry | False | 490 | 10 |
| 2 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 2 | 91 s | Report expiry | True | 500 | 0 |
| 3 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 3 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 3 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 3 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 3 | 90 s | Report expiry | False | 490 | 10 |
| 3 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 3 | 91 s | Report expiry | True | 500 | 0 |
| 4 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 4 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 4 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 4 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 4 | 90 s | Report expiry | False | 490 | 10 |
| 4 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 4 | 91 s | Report expiry | True | 500 | 0 |
| 5 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 5 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 5 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 5 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 5 | 90 s | Report expiry | False | 490 | 10 |
| 5 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 5 | 91 s | Report expiry | True | 500 | 0 |
| 6 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 6 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 6 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 6 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 6 | 90 s | Report expiry | False | 490 | 10 |
| 6 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 6 | 91 s | Report expiry | True | 500 | 0 |
| 7 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 7 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 7 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 7 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 7 | 90 s | Report expiry | False | 490 | 10 |
| 7 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 7 | 91 s | Report expiry | True | 500 | 0 |
| 8 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 8 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 8 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 8 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 8 | 90 s | Report expiry | False | 490 | 10 |
| 8 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 8 | 91 s | Report expiry | True | 500 | 0 |
| 9 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 9 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 9 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 9 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 9 | 90 s | Report expiry | False | 490 | 10 |
| 9 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 9 | 91 s | Report expiry | True | 500 | 0 |

### Agent escalation · Public EEG replay · OpenNeuro ds004148

Local Soroban Wasm host, private network ID, simulated clock and issuer. An agent spends under a merchant budget and requests escalation. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 16, enrolled 15, heartbeat signatures 11, restored signatures 10, complete pairs 10. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 1 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 1 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 1 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 1 | Neural | Heartbeat | Accepted | 495 | 5 |
| 1 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 1 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 1 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 2 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 2 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 2 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 2 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 2 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 2 | Neural | Heartbeat | Accepted | 495 | 5 |
| 2 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 2 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 2 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 3 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 3 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 3 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 3 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 3 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 3 | Neural | Heartbeat | Accepted | 495 | 5 |
| 3 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 3 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 3 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 4 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 4 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 4 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 4 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 4 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 4 | Neural | Heartbeat | Accepted | 495 | 5 |
| 4 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 4 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 4 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 5 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 5 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 5 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 5 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 5 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 5 | Neural | Heartbeat | Accepted | 495 | 5 |
| 5 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 5 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 5 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 6 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 6 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 6 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 6 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 6 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 6 | Neural | Heartbeat | Accepted | 495 | 5 |
| 6 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 6 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 6 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 7 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 7 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 7 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 7 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 7 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 7 | Neural | Heartbeat | Accepted | 495 | 5 |
| 7 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 7 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 7 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 8 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 8 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 8 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 8 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 8 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 8 | Neural | Heartbeat | Accepted | 495 | 5 |
| 8 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 8 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 8 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 9 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 9 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 9 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 9 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 9 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 9 | Neural | Heartbeat | Accepted | 495 | 5 |
| 9 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 9 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 9 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |
| 10 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 10 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 10 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 10 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 10 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 10 | Neural | Heartbeat | Accepted | 495 | 5 |
| 10 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 10 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 10 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |

### High-value authorization · Public EEG replay · OpenNeuro ds004148

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 16, enrolled 15, heartbeat signatures 11, restored signatures 10, complete pairs 10. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Neural | Heartbeat | Accepted | 500 | 0 |
| 1 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 1 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 1 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 1 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 2 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 2 | Neural | Heartbeat | Accepted | 500 | 0 |
| 2 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 2 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 2 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 2 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 3 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 3 | Neural | Heartbeat | Accepted | 500 | 0 |
| 3 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 3 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 3 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 3 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 4 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 4 | Neural | Heartbeat | Accepted | 500 | 0 |
| 4 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 4 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 4 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 4 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 5 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 5 | Neural | Heartbeat | Accepted | 500 | 0 |
| 5 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 5 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 5 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 5 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 6 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 6 | Neural | Heartbeat | Accepted | 500 | 0 |
| 6 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 6 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 6 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 6 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 7 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 7 | Neural | Heartbeat | Accepted | 500 | 0 |
| 7 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 7 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 7 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 7 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 8 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 8 | Neural | Heartbeat | Accepted | 500 | 0 |
| 8 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 8 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 8 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 8 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 9 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 9 | Neural | Heartbeat | Accepted | 500 | 0 |
| 9 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 9 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 9 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 9 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 10 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 10 | Neural | Heartbeat | Accepted | 500 | 0 |
| 10 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 10 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 10 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 10 | Joint | Duplicate transfer | Rejected | 350 | 150 |

## Spectral shape and phase

The [phase encoder](../ml/PHASE.md) uses a separate issuance from the five-reading study. Authenticators are virtual.

### High-value authorization · Public EEG replay · OpenNeuro ds004148 · spectral shape and phase

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 16, enrolled 15, heartbeat signatures 12, restored signatures 12, complete pairs 11. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Neural | Heartbeat | Accepted | 500 | 0 |
| 1 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 1 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 1 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 1 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 2 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 2 | Neural | Heartbeat | Accepted | 500 | 0 |
| 2 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 2 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 2 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 2 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 3 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 3 | Neural | Heartbeat | Accepted | 500 | 0 |
| 3 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 3 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 3 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 3 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 4 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 4 | Neural | Heartbeat | Accepted | 500 | 0 |
| 4 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 4 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 4 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 4 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 5 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 5 | Neural | Heartbeat | Accepted | 500 | 0 |
| 5 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 5 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 5 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 5 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 6 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 6 | Neural | Heartbeat | Accepted | 500 | 0 |
| 6 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 6 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 6 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 6 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 7 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 7 | Neural | Heartbeat | Accepted | 500 | 0 |
| 7 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 7 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 7 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 7 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 8 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 8 | Neural | Heartbeat | Accepted | 500 | 0 |
| 8 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 8 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 8 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 8 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 9 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 9 | Neural | Heartbeat | Accepted | 500 | 0 |
| 9 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 9 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 9 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 9 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 10 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 10 | Neural | Heartbeat | Accepted | 500 | 0 |
| 10 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 10 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 10 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 10 | Joint | Duplicate transfer | Rejected | 350 | 150 |
| 11 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 11 | Neural | Heartbeat | Accepted | 500 | 0 |
| 11 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 11 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 11 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 11 | Joint | Duplicate transfer | Rejected | 350 | 150 |

## Sequential replay and regression controls

The [sequential driver](PROOF.md#a-fresh-reading-inside-the-window) received heartbeat confirmation before attempting a short unlock. The additional synthetic fixtures below check host behavior after this change.

### Sequential replay · OpenNeuro ds004148 · spectral shape and phase

Local Wasm host. The payment reading begins after the host confirms the heartbeat. Both capture duration and ledger timestamps are simulated. Each branch uses the same post-heartbeat state. Units are fixtures. No network transaction or fee.

Scheduled 16, enrolled 15. Only successful heartbeat proofs enter the host. Case numbers are shuffled.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | Local | No payment submitted | Denied | 500 | 0 |
| 2 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 2 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 2 | Local | No payment submitted | Denied | 500 | 0 |
| 3 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 3 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 3 | 40 s | Transfer 10 | Accepted | 490 | 10 |
| 3 | 40 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 3 | 40 s | Report expiry | False | 490 | 10 |
| 3 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 3 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 3 | 90 s | Report expiry | False | 490 | 10 |
| 3 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 3 | 91 s | Report expiry | True | 500 | 0 |
| 4 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 4 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 4 | 40 s | Transfer 10 | Accepted | 490 | 10 |
| 4 | 40 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 4 | 40 s | Report expiry | False | 490 | 10 |
| 4 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 4 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 4 | 90 s | Report expiry | False | 490 | 10 |
| 4 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 4 | 91 s | Report expiry | True | 500 | 0 |
| 5 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 5 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 5 | 40 s | Transfer 10 | Accepted | 490 | 10 |
| 5 | 40 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 5 | 40 s | Report expiry | False | 490 | 10 |
| 5 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 5 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 5 | 90 s | Report expiry | False | 490 | 10 |
| 5 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 5 | 91 s | Report expiry | True | 500 | 0 |
| 6 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 6 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 6 | 40 s | Transfer 10 | Accepted | 490 | 10 |
| 6 | 40 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 6 | 40 s | Report expiry | False | 490 | 10 |
| 6 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 6 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 6 | 90 s | Report expiry | False | 490 | 10 |
| 6 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 6 | 91 s | Report expiry | True | 500 | 0 |
| 7 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 7 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 7 | Local | No payment submitted | Denied | 500 | 0 |
| 8 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 8 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 8 | Local | No payment submitted | Denied | 500 | 0 |
| 9 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 9 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 9 | 40 s | Transfer 10 | Accepted | 490 | 10 |
| 9 | 40 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 9 | 40 s | Report expiry | False | 490 | 10 |
| 9 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 9 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 9 | 90 s | Report expiry | False | 490 | 10 |
| 9 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 9 | 91 s | Report expiry | True | 500 | 0 |
| 10 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 10 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 10 | 40 s | Transfer 10 | Accepted | 490 | 10 |
| 10 | 40 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 10 | 40 s | Report expiry | False | 490 | 10 |
| 10 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 10 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 10 | 90 s | Report expiry | False | 490 | 10 |
| 10 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 10 | 91 s | Report expiry | True | 500 | 0 |
| 11 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 11 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 11 | 40 s | Transfer 10 | Accepted | 490 | 10 |
| 11 | 40 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 11 | 40 s | Report expiry | False | 490 | 10 |
| 11 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 11 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 11 | 90 s | Report expiry | False | 490 | 10 |
| 11 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 11 | 91 s | Report expiry | True | 500 | 0 |

Enrolled 15/16. Heartbeats 11. Restored transfers 7. No transfer after 4 confirmed heartbeats.

### Local presence boundary · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Each case forks one post-heartbeat ledger. Only the timestamp changes. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |

### Agent escalation · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. An agent spends under a merchant budget and requests escalation. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 1 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 1 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 1 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 1 | Neural | Heartbeat | Accepted | 495 | 5 |
| 1 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 1 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 1 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |

### Sequential replay · Synthetic control

Local Wasm host. The payment reading begins after the host confirms the heartbeat. Both capture duration and ledger timestamps are simulated. Each branch uses the same post-heartbeat state. Units are fixtures. No network transaction or fee.

Scheduled 1, enrolled 1. Only successful heartbeat proofs enter the host. Case numbers are shuffled.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 40 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 40 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 40 s | Report expiry | False | 490 | 10 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |

Enrolled 1/1. Heartbeats 1. Restored transfers 1. No transfer after 0 confirmed heartbeats.

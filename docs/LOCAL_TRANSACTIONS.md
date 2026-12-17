# Recorded local account calls

These are local Wasm runs on simulated ledgers. The [testnet transaction ledger](TRANSACTIONS.md) lists public transactions separately. Calls below had no transaction hashes, fees or network effect. The branch label identifies the simulated ledger, authorization or role. Case numbers enumerate completed pairs without identifying anyone. The two experiments issued separate credentials. No signing materials, challenges or neural measurements are recorded.

Every new invocation of `make proof`, `make proof-agent` or `make proof-control` writes a separate Markdown file under the ignored `.cache/proof/` directory. Denials during EEG acquisition or signature recovery never reach the host. They stay in the enrollment and proof denominators.

## Local presence boundary · Public EEG replay · OpenNeuro ds004148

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

## Agent escalation · Public EEG replay · OpenNeuro ds004148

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

# Local UI simulation

Run `make dev` for the app and mock service, or `make mock` for the service alone. The [REST reference](http://127.0.0.1:8787/docs) lists the request formats. Run `.venv/bin/pytest apps/mock` for the protocol tests. Tabs share one in-memory session. Use synthetic inputs only.

## Presence

1. Choose a fixture with `POST /session/source` from `GET /sources`. The default subject matches. The second subject fails the blink flow at the identity check.
2. Run `POST /liveness/challenge` to simulate a wearer putting the headband on and responding. A match emits a heartbeat. Open sockets keep the heartbeat current every 30 seconds while present.
3. Use `POST /mock/poor-contact` for a weak right ear sensor, or `POST /mock/headset-off` for loss of contact. These events interrupt enrollment and clear payment approvals. A fresh challenge restores contact.
4. Set `POST /mock/alertness` to `{"state":"drowsy"}` or `{"state":"asleep"}` to stop heartbeats and block signing. Set `{"state":"awake"}` and challenge again to resume. The operator sets these states directly. No sleep classifier runs.

## Wallet

Use `GET /account` for synthetic holdings, contacts, allowance and the latest 128 activity rows. Build a transfer with `POST /intents` and a body such as `{"kind":"transfer","params":{"amount":"3.50","asset":"XLM","recipient":"Ada"}}`. Approve and submit using the returned intent ID. Balances change only in memory. The daily XLM cap resets at midnight UTC and applies to both direct transfers and approved agent requests.

`POST /mock/reset` restores the original fixtures. Add `?empty=true` to start with no assets, activity, agent requests or merchants. Both operations require a new challenge before approval. No keys or network payments enter this service.

## Attack Lab

`POST /attacks/{scenario}/run` executes a fixed local check. The WebSocket emits `attack.step` events with the same run ID at start and finish. A rejected input returns `blocked`, unexpected acceptance returns `accepted`, and a missing or invalid fixture returns `error`. No check spends funds, changes the current session or sends a transaction. Run `.venv/bin/pytest -q apps/mock/test_controls.py` to exercise the full set.

| Scenario | Input and decision |
| --- | --- |
| `impostor` | The calibrated model compares two synthetic noise profiles after a positive same-profile check. |
| `replay` | Repeating a single match timestamp leaves the presence machine below the required number of fresh windows. |
| `synthetic` | A four-channel flatline fails the blink detector. |
| `edited` | A discontinuity in a previously usable synthetic channel fails sample quality. |
| `stolen_device` | A new locked session cannot claim a heartbeat. |
| `helper_leak` | AES-GCM rejects a changed encrypted dummy record. This checks integrity only. Plaintext helper exposure remains a separate risk. |
| `forged_signature` | The ML-DSA-44 verifier accepts the public test vector and rejects a modified signature. |
| `signature_replay` | The original signature fails verification against a different digest. The contract enforces nonce reuse separately. |
| `stale_heartbeat` | The mock window accepts a heartbeat at 90 seconds and rejects it at 91. |
| `fee_payer` | The demo assumes the fee payer is compromised. The simulated payer identifier differs from the wallet’s committed signer. |

The [replay controls](../../docs/CONTROLS.md) report a separate experiment using public recordings and archived testnet receipts.

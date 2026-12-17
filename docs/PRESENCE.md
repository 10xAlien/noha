# Local presence decisions

`PresenceMachine` is an isolated engine component. Run
`uv run pytest services/neuro/tests/test_presence.py` to exercise it with
synthetic categorical evidence, an injected clock and deterministic challenges.
It has no sensor, blink detector, credential, HTTP endpoint or chain connection.

## Assumptions

- One engine task serializes calls for an account. Tag each window with the
  session returned by `reset(mode)` when its source opens. Reset on every
  source or mode change. Keep the same machine across reconnects.
- Supply the local monotonic observation time, never a browser timestamp.
  Duplicate, future, expired and prior-session windows cannot add evidence.
  Convert monotonic deadlines to Unix milliseconds only at the wire boundary.
- The detector and identity matcher are trusted local producers. Only the
  detector may supply a `Result`. Require an immutable intent identifier.
  A matching identifier and intent allow the first valid response only.
  Replay and mock responses must be labeled simulated. They cannot claim a
  live heartbeat slot. The short blink pattern offers limited variation.
- `snapshot()` applies expiry on demand. Poll it while idle to announce state
  changes. `claim_heartbeat(mode=...)` checks freshness itself and reserves
  a timer slot. A slot says nothing about signing or ledger confirmation.
  Cancel queued operations when the state leaves PRESENT.

## Engine defaults

Three consecutive matching windows allow a challenge. Any interruption cancels
a pending challenge. A result must arrive before six seconds, with signal
evidence less than three seconds old. Fresh liveness lasts sixty seconds.
Headset removal, signal loss and identity mismatch lock immediately. One poor
contact window suspends heartbeats in DEGRADED. Two consecutive matching
windows restore PRESENT within the existing liveness period. Another poor
window before recovery locks the session.

The first heartbeat slot is available immediately. Later slots are spaced
thirty seconds apart. Each mismatch, failed challenge or interrupted challenge
counts as one failure. The third triggers a thirty-second cooldown. A live
success clears earlier failures. The engine keeps counters in memory and loses them on restart.
[Intent binding](INTENT.md) and [ledger expiry](onchain.md) have independent
checks. The [live input](LIVE.md) requires separate sensor validation.

## Integration

The [experimental runner](../services/neuro/noha/authentication.py) binds each challenge to the digest and operation class. It checks the latest 12 seconds at 16, 18 and 20 seconds and the complete 20 seconds at the final step. The windows overlap and jointly contribute one decision. During a live challenge the sensor must supply a fresh 1.5-second slot to preserve continuity. A contact observation cannot add identity matches or extend an existing PRESENT session. Each approval or denial clears the session, including on exceptions. The native testnet runner requests a single replay heartbeat for each reviewed transfer.

## Docker replay

In `make demo`, **Create and fund** prepares a testnet wallet. While that wallet is funded, the enrolled signer is unlocked and the simulated wake state is **Awake**, the [testnet controller](../services/neuro/noha/testnet.py) requests a heartbeat every 30 seconds. The [vault](../services/neuro/noha/replay_vault.py) checks the current credential and return reading before signing. The engine reports confirmed heartbeats with their transaction hash.

Locking, losing the match or selecting **Drowsy** or **Asleep** stops renewal. Switching back to **Awake** requires a fresh unlock. An earlier ledger confirmation can remain valid for up to 90 seconds. The wake control simulates a gate for public replay. The [native headset path](LIVE.md) evaluates live sensor input locally during each review.

## Mock controls

The [mock service](../apps/mock/README.md#presence) has its own operator-controlled presence state. While present, an open socket renews a simulated heartbeat every 30 seconds. Drowsy and Asleep clear pending approvals and stop renewal. Returning to Awake requires a fresh challenge. These states come from the controls, independent of any EEG classification.

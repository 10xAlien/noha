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

The browser wallet in Docker and on Vercel requests a [signed heartbeat](../apps/web/src/lib/browser/chain.ts) when the user approves a payment. It waits for confirmation before signing the transfer. [Guarded V2](../contracts/noha-guarded/src/lib.rs) enforces the inclusive 90-second window on ledger time. Idle tabs do not submit automatic renewals. A previously signed heartbeat can remain valid after sign out.

The [replay check](../apps/web/src/lib/browser/replay.ts) uses disjoint HEROIC readings for unlock and signing. Both steps check all eleven pairs of wake margins from a separate BOAS interval. Reusing these public examples demonstrates the authorization path. Only the [native headset path](LIVE.md) evaluates live sensor input during a review.

## Your payments and your agent's

Only the owner's rules check the heartbeat. The agent signs with its own Ed25519 key. For its payments the account checks the merchant, the daily allowance, the expiry and whether you have revoked it. So the agent can pay while you are away. [Compare both on your own wallet](BROWSER_RECEIPTS.md#compare-your-payment-with-the-agents).

Two tests cover the 90-second limit.

| Test | Clock | Result |
| --- | --- | --- |
| `make proof-control` | Simulated, moved by the test | The contract accepts a payment 90 seconds after the heartbeat and refuses it at 91 |
| [A payment on testnet](BROWSER_RECEIPTS.md#compare-your-payment-with-the-agents) | Real ledgers, about five seconds apart | An owner payment failed 100 seconds after its heartbeat. The agent's went through at 110 |

## Mock controls

The [mock service](../apps/mock/README.md#presence) has its own operator-controlled presence state. While present, an open socket renews a simulated heartbeat every 30 seconds. Drowsy and Asleep clear pending approvals and stop renewal. Returning to Awake requires a fresh challenge. These states come from the controls, independent of any EEG classification.

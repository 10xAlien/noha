# Protocol v0

## 2026-12-17 · Testnet demo

- Replay permits explicitly simulated `alertness.state` events and `POST /vault/alertness` using the existing Alertness body. Live measurements stay on the headset API.
- `POST /vault/attacks/{scenario}` returns an Attack result with its testnet hash. An unconfirmed transaction stays in the error state.
- `chain.heartbeat` in the Docker replay carries a confirmed testnet hash.


## Stellar testnet

- `VaultSnapshot.testnet` indicates whether testnet review is enabled. `GET /vault/testnet` returns a public `TestnetState` with the session, signer commitment, stage, account IDs and latest status for each transaction.
- `POST /vault/testnet/create` takes a `TestnetSetup` review. `POST /vault/testnet/pay` takes a `TestnetPayment` review. The latter binds both accounts, the current unlock reading, a distinct payment reading and the fixed amount. The browser cannot supply a digest, a signing key or an arbitrary transaction.
- `GET /vault/testnet/receipt/{session}` downloads the four signed wallet envelopes plus prior heartbeat envelopes from the same session after completion. All testnet routes use the replay origin and vault header checks.

## Cross-day replay vault

- Before enrollment, `POST /vault/preview` checks a `DayOne` source at the current revision. `EnrollmentQuality` reports the aligned intervals passing all checks in each reading and the lower count per channel across the two readings. This check leaves the vault and its revision unchanged.
- `make demo` enables the interactive [replay API](../../services/neuro/noha/vault_api.py). Vault state and action requests use an allowed browser origin and the header `X-Noha-Vault: 1`. `GET /vault` returns a `VaultSnapshot`. The replay-only `vault.state` event carries a revision for refreshing this snapshot.
- `POST /vault/enroll` selects a public participant (45–60) or the configured private source (0). `/unlock` adds a return reading. `/sign` selects another reading and supplies the XLM amount, recipient and optional pending agent order. All changes carry the current revision. The engine builds the signed digest.
- The local unlock lasts up to 90 seconds. A reading can authorize one payment per window. `/lock`, `/restore` and `/reissue` end the window. `/merchant` adds a merchant while unlocked. `/deny` dismisses a pending agent order.
- `/registration` and `/register` enroll an optional ES256 credential from `http://localhost:3000`. For a registered passkey, payments above 100 XLM require a WebAuthn assertion over the same digest. Request `/challenge` with the reviewed transfer, use the returned options to request a browser assertion and send that assertion with the unchanged transfer to `/sign`. A null challenge means this payment needs only the neural signer.
- `GET /vault/receipts/{key}` downloads the signed JSON instruction by digest. A `LocalProof` identifies local signature evidence. The digest is independent of any Stellar transaction hash. `VaultSnapshot.signal` distinguishes the preview, enrollment and return signals.

## Mock presence and wallet

- `alertness.state` is a mock-only event with `data.state` set to `awake`, `drowsy` or `asleep`. The operator controls this fixture with `POST /mock/alertness`. Drowsy degrades presence and asleep locks it. Both clear pending intents, pause heartbeats and block approvals. Waking returns to acquisition and requires another challenge.
- `GET /account` includes a simulated daily cap, UTC-day spend, agent budget and allowlist, contacts, credential ID, issue time and recent activity. Activity IDs identify local session rows. They carry no ledger evidence. `POST /agent/merchants` accepts a name and returns the updated account.
- Submit a transfer to a mock contact or a valid Stellar public address after the simulated challenge. The mock checks the available balance and shared cap at build and submit. A payment consumes one approval. Agent approvals share this allowance. See the [mock commands](../../apps/mock/README.md).

## Opt-in replay evidence

- `/ws?evidence=1` on the replay server adds a historical label and a single ordered batch of [archived controls](../../docs/CONTROLS.md) in existing `attack.step` events just after `system.mode`. The envelope timestamp is the replay time. Steps starting with `positive_` represent legitimate controls. A missing report has an unavailable label. An invalid report closes this stream with code 1011. The ordinary replay socket is unchanged.
- `GET /metrics` includes [cross-day and external counts](../../docs/CROSSDAY_METRICS.md). Treat each profile and denominator separately. These are prior evaluations. No change to the wire schema.

## Replay trial and held-out metrics

- The optional `auth.trial` event has mode `replay`. When `NOHA_TRIAL=1` and `NOHA_RECORDINGS` is unset, the local service runs one offline experiment on prepared public recordings during startup. Browser connections only observe its state. The service broadcasts the cached status about every three seconds. The normal envelope timestamp changes on each broadcast.
- `data.status` is `running`, `verified` or `failed`. Both `simulatedResponse` and `localOnly` are always true. `finishedAt` is null while running and a fixed Unix millisecond time after completion. Repeated events represent a single trial. A verified trial checks two local ML-DSA signatures and rejection controls with a simulated blink response. It grants no approval, proves no live presence and sends no transaction.
- Replay `GET /metrics` adds the paired held-out `metric_*` and `reference_*` measurements at 4, 12, 20 and 60 seconds alongside the historical `baseline_*` pilot at 4 and 12 seconds. Rates and their interval bounds are fractions. Trial counts are comparisons. These aggregates describe separate evaluations, independent of the demo result.

## Initial platform contract

- JSON Schema and TypeScript come from Pydantic. Import `EngineEvent` from `@noha/protocol`. Every event carries top-level mode, type, data and Unix time in milliseconds. Other timestamps use the same unit except `windowSeconds`. Optional fields may be absent or null. Decimal amounts are strings.
- Restrict `eeg.frame` to synthetic mock data. No personal or public raw samples leave the engine. Replay emits derived quality and bands. In the PhysioNet preview, T9/T10 occupy the TP9/TP10 display positions and require visible proxy labels.
- No raw similarity scores. Mock confidence is illustrative. The engine decides whether a recording unlocks the signing key. Liveness is marked simulated outside live mode.
- Mock transactions have no explorer URL, hash or cost. A null `txHash` cannot be used as a receipt. Mock accounts have null addresses. Metrics remain empty until measured.
- `POST /mock/headset-off` changes the shared local simulation. `POST /liveness/challenge` completes a scripted response. An enrollment or source reset clears pending approvals. The mock never requests credentials.

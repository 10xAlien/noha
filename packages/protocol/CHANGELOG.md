# Protocol v0

## Opt-in replay evidence

- `/ws?evidence=1` on the replay server adds a historical label and a single ordered batch of [archived controls](../../docs/CONTROLS.md) in existing `attack.step` events just after `system.mode`. The envelope timestamp is the replay time. Steps starting with `positive_` represent legitimate controls. A missing report has an unavailable label. An invalid report closes this stream with code 1011. The ordinary replay socket is unchanged.
- `GET /metrics` includes [cross-day and external counts](../../docs/CROSSDAY_METRICS.md). Treat each profile and denominator separately. These are prior evaluations. No change to the wire schema.

## Replay trial and held-out metrics

- The optional `auth.trial` event has mode `replay`. When `NOHA_TRIAL=1`, the local service runs one offline experiment on prepared public recordings during startup. Browser connections only observe its state. The service broadcasts the cached status about every three seconds. The normal envelope timestamp changes on each broadcast.
- `data.status` is `running`, `verified` or `failed`. Both `simulatedResponse` and `localOnly` are always true. `finishedAt` is null while running and a fixed Unix millisecond time after completion. Repeated events represent a single trial. A verified trial checks two local ML-DSA signatures and rejection controls with a simulated blink response. It grants no approval, proves no live presence and sends no transaction.
- Replay `GET /metrics` adds the paired held-out `metric_*` and `reference_*` measurements at 4, 12, 20 and 60 seconds alongside the historical `baseline_*` pilot at 4 and 12 seconds. Rates and their interval bounds are fractions. Trial counts are comparisons. These aggregates describe separate evaluations, independent of the demo result.

## Initial platform contract

- JSON Schema and TypeScript come from Pydantic. Import `EngineEvent` from `@noha/protocol`. Every event carries top-level mode, type, data and Unix time in milliseconds. Other timestamps use the same unit except `windowSeconds`. Optional fields may be absent or null. Decimal amounts are strings.
- Restrict `eeg.frame` to synthetic mock data. No personal or public raw samples leave the engine. Replay emits derived quality and bands. T9/T10 occupy the TP9/TP10 display positions and require visible proxy labels.
- No raw similarity scores. Mock confidence is illustrative. The replay viewer makes no authentication decision. Liveness is marked simulated outside live mode.
- Mock transactions have no explorer URL, hash or cost. A null `txHash` cannot be used as a receipt. Mock accounts have null addresses. Metrics remain empty until measured.
- `POST /mock/headset-off` changes the shared local simulation. `POST /liveness/challenge` completes a scripted response. An enrollment or source reset clears pending approvals. The mock never requests credentials.

# Local engine

Run `make data && make replay` for loopback summaries of public EEG. Run `.venv/bin/pytest services/neuro` for the engine tests. [Replay](../../data/README.md), [presence decisions](../../docs/PRESENCE.md) and [vault experiments](noha/vault/README.md) are separate. The replay API does not pass samples to the vault or authorize transactions.

`make auth` enrolls in memory and verifies fresh local proofs on disjoint public recordings. Responses use [simulated cues](../../docs/LIVENESS.md). For an optional [local LSL experiment](../../docs/LIVE.md) use `make auth-live` and consent at the prompt. It attempts one local proof and has no route to the payment runner. Only `make auth-testnet` uses a public EEG replay to authorize a disposable testnet account through the restricted [intent verifier](../../docs/INTENT.md). Never use real funds.

`make auth-crossday` verifies two later public EEG readings on a single signing identity, including one after backup restoration. The [offline study](../../ml/CROSSDAY.md) keeps experimental profiles isolated from live approval and testnet. The [historical counts](../../docs/CROSSDAY_METRICS.md) in `GET /metrics` include verified wrong-person attempts. No API call can trigger this experiment.

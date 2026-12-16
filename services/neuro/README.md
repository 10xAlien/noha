# Local engine

Run `make data && make replay` for loopback summaries of public EEG. Run `.venv/bin/pytest services/neuro` for the engine tests. [Replay](../../data/README.md), [presence decisions](../../docs/PRESENCE.md) and [vault experiments](noha/vault/README.md) are separate. The replay API does not pass samples to the vault or authorize transactions.

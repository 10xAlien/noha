# @noha/protocol

Import `EngineEvent` and response types as TypeScript types. The event's `type` field narrows `data`. Use the top-level `mode` for labels. See [the changelog](CHANGELOG.md) for units and simulation boundaries.

Only MOCK emits `eeg.frame` and `alertness.state`. The operator chooses Awake, Drowsy or Asleep. Replay sends band power and a signal variation summary. Its temporal channels use the labeled T9 and T10 proxies. See [mock operations](../../apps/mock/README.md) and the [replay archive](../../docs/CONTROLS.md).

An optional `auth.trial` event repeats the result of one local replay experiment. Keep the simulated blink and offline labels visible. A repeated result confers no authority to sign or spend.

Edit [the Pydantic models](../../services/neuro/noha/protocol.py), then run `make protocol` and `make check`. Commit the regenerated schema and declarations together. Runtime validators additionally check channel lengths and consistent simulation labels.

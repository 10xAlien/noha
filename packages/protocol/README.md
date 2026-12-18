# @noha/protocol

Import `EngineEvent` and response types as TypeScript types. The event's `type` narrows `data`. Use the top-level `mode` for source labels. The [changelog](CHANGELOG.md) describes units and simulation boundaries.

| Source | Signal and authorization |
| --- | --- |
| MOCK · `make dev` | The mock emits synthetic `eeg.frame` and operator-controlled `alertness.state` events. [Mock approvals](../../apps/mock/README.md) change an in-memory balance. |
| REPLAYED · `make demo-native` | `eeg.quality` and `eeg.bands` summarize the selected signal. The operator controls simulated wake states. [Cross-day approvals](../../docs/RECORDINGS.md) produce verifiable signatures on local instructions. The local wallet simulates XLM transfers. A separate [testnet session](../../docs/INTENT.md#browser-approval) can submit a single return payment. |
| LIVE · `make auth-live` | The terminal [LSL experiment](../../docs/LIVE.md) runs a separate local proof. |

The [browser wallet](../../apps/web/src/lib/browser) shipped by `make demo` uses the shared types and [public replay features](../../docs/datasets.md) directly, without a WebSocket. The native PhysioNet preview labels T9 and T10 as proxies for TP9 and TP10. The cross-day vault uses AF7, AF8, TP9 and TP10 from the selected headband recordings, OpenNeuro or configured local files. The optional `auth.trial` status reports one separate experiment with simulated blinks. It grants no vault access.

## Interactive replay

Read `GET /vault` on the loopback engine for the current `VaultSnapshot`. Use its revision in every change. A `vault.state` event signals a new revision. Refetch after a notice or refusal. Never infer unlock from a prior proof or a displayed chart. Use `unlockedUntil`, `unlockMinute` and `usedMinutes` to determine available readings. The engine enforces the checks again.

See the [typed routes](../../services/neuro/noha/vault_api.py), [web client](../../apps/web/src/lib/vault.ts) and [receipt verifier](../../services/neuro/noha/receipt.py). The [replay archive](../../docs/CONTROLS.md) and `/metrics` remain independent of the current credential.

Edit [the Pydantic models](../../services/neuro/noha/protocol.py), then run `make protocol` and `make check`. Commit the regenerated schema and declarations together. Runtime validators additionally check channel lengths and consistent simulation labels.

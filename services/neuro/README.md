# Local engine

Run `make setup` from the repository root. Use `make demo-native` for the native OpenNeuro console or `make data && make replay` for the standalone public summary stream.

## Cross-day vault

[Enroll, unlock and sign](../../docs/RECORDINGS.md) with public OpenNeuro visits or import two days of local files with `scripts.prepare_recordings`. The [reader](noha/recordings.py) uses [Weighted](../../ml/WEIGHTED.md) for public visits and a [separate cap profile](../../ml/INDEPENDENT.md) for imports. Existing joint and mixed credentials retain their encoder. The [vault](noha/replay_vault.py) verifies a later reading for unlock and a different reading for each approval in that window. A signed instruction updates the local balance after verification. The engine writes a Markdown journal under `.cache/replay-transactions/`.

In native replay, the [testnet controller](noha/testnet.py) starts a disposable payer only after an explicit review. See [browser approval](../../docs/INTENT.md#browser-approval) for the reviewed transfer flow and verification commands. `NOHA_TESTNET=0 make demo-native` disables that controller.

The wallet lives in memory by default. On macOS, `NOHA_VAULT_DIR` enables [encrypted snapshots](noha/vault/session_store.py) with a Keychain device factor. The local [WebAuthn option](noha/passkey.py) uses `http://localhost:3000`. Once registered, the passkey is required for payments over 100 XLM.

Check a downloaded receipt against the commitment copied at enrollment. Set `SIGNER` to the full 64-character hexadecimal value and substitute the downloaded filename.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m noha.receipt receipt.json --commitment "${SIGNER:?Set SIGNER to the enrolled commitment}"
NUMBA_NUM_THREADS=1 .venv/bin/pytest -q services/neuro
```

## Independent experiments

| Command | What it verifies |
| --- | --- |
| `make auth` | Disjoint PhysioNet readings and [simulated blink responses](../../docs/LIVENESS.md). Native OpenNeuro replay reports this separate trial over WebSocket. |
| `make auth-crossday` | Two [later public readings](../../ml/CROSSDAY.md), including one after backup restore. |
| `make auth-live` | One local proof from a consented [LSL stream](../../docs/LIVE.md). |
| `make proof-paced` | A [local Wasm heartbeat and shorter reading](../../docs/PROOF.md). |
| `make proof-phase` | A restored neural signer and virtual passkey in a guarded local contract. |
| `make auth-testnet` | Two fixed public EEG authorizations through the [testnet intent verifier](../../docs/INTENT.md). This command submits transactions. |

The [historical counts](../../docs/CROSSDAY_METRICS.md) in `GET /metrics` include other-person verifications. `/ws?evidence=1` adds an [archived control batch](../../docs/CONTROLS.md). These reads run independently of the wallet and the terminal commands.

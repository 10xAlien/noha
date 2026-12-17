# Reproduce a cross-day account authorization

The terminal proof uses real public EEG, newly generated keys and compiled Soroban Wasm. Every balance, ledger clock and asset in this experiment is local. The browser simulates a passkey holder. No personal credentials, external wallet, live headset or payment service are involved.

## Start

Use the [project prerequisites](../README.md#how-to-run), Rust through rustup and a free local cache large enough for the [OpenNeuro recordings](../ml/CROSSDAY.md) and builds. The first run can take several minutes. The [builder](../scripts/proof_build.py) downloads a pinned Stellar CLI 30.0.1 archive and checks its SHA-256 digest before extracting the executable. Set `STELLAR=/absolute/path/to/stellar` for a trusted local installation.

```sh
make setup
corepack pnpm exec playwright install chromium
make proof-phase
```

With Chrome already installed use `NOHA_BROWSER=chrome make proof-phase` instead of installing another browser. The browser runs headless and intercepts the localhost page in an isolated context. The contract verifies a real ES256 assertion for the exact transfer challenge. Chromium supplies the device and user-verification signals through a disposable virtual authenticator. This test does not exercise a personal passkey or prove human consent.

### What to check

1. Compare scheduled, enrolled, heartbeat, restored and paired counts. The [phase model](../ml/PHASE.md) uses the first minute of two day-one sessions to create a sealed credential. The enrollment vectors are released. A later session supplies minute 4 for a heartbeat and minute 5 for a payment after ML-KEM restore. Each minute uses **60 seconds per eye condition**. Both ML-DSA signatures must verify under the original commitment. A failed acquisition or unlock never reaches the host.
2. The [guarded account](../contracts/noha-guarded/README.md) rejects either factor alone. A joint authorization moves 150 local units from 500. The duplicate fails and the balance stays at 350. The allowance and balance both permit a second 150, so an exhausted budget cannot explain the rejection. Check the exit code and the [call journal](LOCAL_TRANSACTIONS.md). A partial transcript cannot establish success.
3. In the recorded run 15 of 16 enrolled and 11 completed both signatures and the account checks. Fresh projections vary. See the full five-reading evaluation for genuine failures and wrong-person signatures. The account receives signed data only. It cannot tell whether a headset was connected.

## Compare the three account scenarios

Run `make proof-tour` for [offline controls](CONTROLS.md) and all three paths below. These use the [previous joint encoder](../ml/CROSSDAY.md) for comparison. The CLI builds the Wasm once. Each scenario issues independent credentials and starts from fresh ledger state. Use `NOHA_BROWSER=chrome` to select installed Chrome.

| Command | Observable effect in the recorded tour |
| --- | --- |
| `make proof` | Nine complete pairs. After a single valid heartbeat the host forks the ledger. At +90 seconds a transfer of 10 succeeds, and replay fails. At +91 seconds the identical signed transfer fails. The original 500 balance, recipient and allowance remain unchanged on that branch. |
| `make proof-agent` | Ten complete pairs. A restricted agent pays 5 under a 10-unit allowance. An unlisted merchant and an unaided 15-unit request fail. Escalation requires the agent signature, a fresh heartbeat and the neural signature. The final balance is 480. |
| `make proof-passkey` | Ten complete pairs. The account verifies [WebAuthn](PASSKEY.md) and ML-DSA on the same rule-bound digest, tests both single-factor denials and rejects the duplicate. The final balance is 350. |

All three scenarios enrolled 15 of 16 people in the recorded run. Case numbers enumerate complete pairs within a run. They cannot be used to correlate participants across runs. For quick checks with **synthetic vectors** only, use `make proof-control` for the time boundary and agent, then `PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 .venv/bin/python -m scripts.boundary --synthetic --passkey` for the virtual passkey.

## Where the evidence ends

- Signal collection and ledger execution use separate clocks. The replay driver prepares both proofs before running Wasm. A 120-second recording cannot be collected from scratch inside the 90-second presence window. This is an authorization experiment, with **no real-time cadence or liveness claim**.
- The host uses private network IDs and mocks issuer funding only. It checks actual balances, counters and valid authorizations. The [public testnet ledger](TRANSACTIONS.md) covers separate V1 experiments. Neither V2 nor the experimental cross-day profiles have been deployed.
- [Each execution](../scripts/boundary.py) writes Markdown to `.cache/proof/` and records no keys, signatures or neural data. The [recorded local log](LOCAL_TRANSACTIONS.md) includes the initial runs and the stronger duplicate test. A failed host check aborts the command and marks the incomplete case unverified.
- A protected [local vault experiment](LOCAL_VAULT.md) reopens encrypted files on separate recordings. Its memory device store, experimental Keychain adapter and research helper have no public signing interface.

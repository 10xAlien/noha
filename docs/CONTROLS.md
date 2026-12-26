# Attack Lab and archived controls

## Attack Lab modes

- In MOCK, `make dev` runs [fixed checks](../apps/mock/README.md#attack-lab) through `POST /attacks/{scenario}/run`. The fee-payer scenario simulates a quantum break by assuming compromise and comparing public signer identifiers. The other checks execute on isolated fixtures. Run `.venv/bin/pytest -q apps/mock/test_controls.py` to exercise the set.
- In the public browser wallet, open **Attack Lab** and select **Run** beside a scenario, or **Run all ten**. The [testnet runner](../apps/web/src/lib/browser/chain.ts) submits a heartbeat to your smart account for nine cases. The stale-heartbeat control attempts a one-stroop transfer to the helper after expiry. Inspect the hash and transaction status on Stellar Expert. The stale-heartbeat check waits for the ledger clock to exceed 90 seconds. Signing out ends a running control.
- The native console's **View archive** reads previous results from public recordings and Stellar testnet receipts. The browser verifies the report before displaying it. Use `make controls` to reproduce the archived suite.

The [scenario definitions](../packages/sdk/src/lab.ts) distinguish local controls from ledger enforcement. For impostor, replayed EEG, synthetic EEG, edited signal, locked device and helper integrity, the [browser](../apps/web/src/lib/browser/vault.ts) exercises the gate. The corresponding heartbeat reaches the account without a required signer. The chain checks the authorization and receives no EEG. The fee-payer quantum break is **simulated**. It uses the payer alone. The remaining checks exercise a changed signature, reused authorization and expired presence. A ledger failure proves rejection. It does not identify which sensor condition caused the local refusal.

## Recorded replay controls

The [saved report](../ml/metrics/attacks.json) contains **seven negative controls and three positive controls** across four protocol scenarios. All ten checks passed in the recorded run. Each `accepted` row is a successful legitimate control. Counts describe distinct checks, including dependent steps in the same experiment. They do not estimate an acceptance rate.

## Reproduce

Use the project's Python 3.12 environment with its replay dependencies and prepared public EEGMMIDB cache. The [authentication trial](AUTHENTICATION.md) uses the same four recordings. From the repository root, run

```sh
PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 .venv/bin/python -m services.attacks
NUMBA_NUM_THREADS=1 .venv/bin/pytest -q services/attacks
```

The runner takes no arguments. It reads local fixtures, reruns the local decisions and compares against the saved report when present. It emits one JSON array to standard output only after all checks agree. Missing recordings, an unexpected decision or inconsistent archived evidence stop the run. The optional integration test skips when the recordings are absent. The CLI itself fails on missing recordings.

No downloads, live sensors, user recordings, network queries or transaction submissions are involved. The engine uses a disposable in-memory credential, fresh local requests and randomized simulated blink cues. No samples, features, matching scores, challenges, key material or signatures appear in the report.

## What the controls establish

| Scenario | Step | Observed result and scope |
| --- | --- | --- |
| `impostor` | `different_participant` | A different participant's fixed public recording was denied by the local experiment. |
| `impostor` | `simulated_cooldown` | Three simulated mismatches started a 30-second cooldown. A session reset and fresh match events during that interval left challenges locked. |
| `replay` | `wrong_simulated_cue` | The real detector saw and rejected the incorrect simulated response. A denial before reaching the detector would fail this check. |
| `replay` | `positive_local` | Two disjoint readings from the enrolled participant with simulated responses produced verified local ML-DSA proofs. |
| `replay` | `repeated_reading` | Reusing the second approved reading for a fresh local request was denied in that same process. |
| `replay` | `positive_payment` | The archived TESTNET payment using replayed public EEG and simulated responses succeeded five seconds after its heartbeat. |
| `forged_signature` | `invalid_signature` | The archived TESTNET invalid-signature control failed ten seconds after its heartbeat. |
| `stale_heartbeat` | `simulated_headset_off` | After a successful simulated challenge the local machine was eligible for a heartbeat. A headset-off event locked it and prevented a claim. |
| `stale_heartbeat` | `expired_payment` | The archived TESTNET payment failed 100 seconds after a heartbeat, beyond the 90-second window. |
| `stale_heartbeat` | `positive_renewal` | The archived TESTNET payment succeeded five seconds after renewal. |

The [local experiment](../services/neuro/noha/authentication.py) uses the fixed S001R01 enrollment and S001R02 and S002R02 verification recordings. The runner checks the prepared four-channel baselines against pinned integer-microvolt digests. The [simulator](../services/neuro/noha/blink_replay.py) separately checks S001R03 and assembles public clips for the detector. The blink cues do not establish human liveness. The two [presence](PRESENCE.md) checks use a controlled clock and simulated events. Headset removal stops local eligibility while a previously confirmed on-chain heartbeat can remain valid until expiry.

The offline archive audit checks exact SHA-256 pins on [expiry.json](../deployments/expiry.json) and [eeg.json](../deployments/eeg.json), the TESTNET network label, successful prior heartbeats, ledger order, recorded statuses and timestamp intervals. The expiry series used synthetic embeddings. The EEG payment used public recordings. These are historical outcomes. A receipt status alone cannot prove why a transaction failed. See [transaction history](TRANSACTIONS.md) and [intent verification](INTENT.md) for separate ledger and signature checks.

## Read-only API

Use `make controls` to prepare the public cache and run these checks. Replay clients may request `/ws?evidence=1`. After the replay label, ten archived `attack.step` events precede the normal quality event. The [web reader](../apps/web/src/lib/evidence.ts) verifies their digest as a group. Missing data are labeled unavailable. A malformed archive closes that stream. A subscription never invokes the runner or starts a transaction.

`services.attacks.load_controls()` returns a fresh tuple of validated `noha.protocol.Attack` records in saved order. It returns `()` for an absent report. Invalid evidence raises `ValueError` or `OSError`. Treat this as unavailable. The entire byte-pinned report allowlists the scenario, step, outcome, text and any public transaction hash. The stable `runId` is `controls-v1-{scenario}`. Every `positive_` step is a legitimate control. Consumers can show these as historical `attack.step` data in replay mode without loading recordings or invoking the runner.

**Outside the replay archive** are `synthetic`, `edited`, `stolen_device`, `fee_payer`, `helper_leak` and `signature_replay`. `services.attacks.UNTESTED` identifies these scenarios for the archive reader. Their mock results stay separate. The local repeated-reading check concerns a sample in one process. It provides no evidence about reusing a transaction authorization, physical headset authenticity or general resistance to spoofing.

## Rerun a local control from replay

In a replay session with Stellar disabled, choose **Attack Lab → Run fresh checks**. Select one of the ten fixed [fixtures](../services/attacks/fixtures.py) and choose **Run attack**. Each result has its own run identifier. Mock and replay share the same checks. These inputs do not open the EEG vault or initiate ledger submissions. Choose **View archive** for previously recorded EEG and testnet evidence.

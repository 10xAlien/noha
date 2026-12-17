# From EEG to a local signature

Run `make setup` once. Use `make auth` for a local trial, `NOHA_TESTNET=0 make demo-native` for the local Neural Console, or `make auth-testnet` to create a public testnet account and transfer one free test XLM back to the disposable payer. Only the last command submits transactions. All three use the public [PhysioNet recordings](../data/README.md). See [verification results](metrics.md) for measured errors.

## What is measured

The engine keeps each recording in its original role. The two demo participants were excluded from training, calibration and the final evaluation. It uses the same model parameters and cutoffs as the published benchmark. There is no fallback if a reading, cue, unlock or control fails.

| Recording | Role |
| --- | --- |
| S001R01, first 60 seconds | Eyes-open enrollment. A full-recording embedding supplies the in-memory reference. Three nonoverlapping 20-second blocks supply the reliable-bit estimates for one fresh credential. They come from a single visit. |
| S002R02, first 20 seconds | Different-participant negative control. |
| S001R02, seconds 40–60 | Same-participant negative control with the first blink slot intentionally wrong. |
| S001R02, seconds 0–20 | First local signature or testnet heartbeat. |
| S001R02, seconds 20–40 | Second local signature or testnet payment. The local trial also tries this block again with a new intent and requires rejection. |
| S001R03 | Simulated responses assembled from a separate hand-movement recording. No identity features are computed from these clips. They contain blink-like excursions without verified annotations. |

Each attempt uses a new challenge. The replay runs faster than real time. The [blink detector](LIVENESS.md) checks real signal segments arranged to answer a simulated challenge. This demonstrates the software flow and cannot establish live consent. The local proof and testnet commands require both negative controls to be denied before continuing.

## What controls the key

1. [Signal checks](../services/neuro/noha/matching.py) reject incomplete blocks, flat segments, nonfinite values and extreme amplitudes. Literal one-second duplicates are refused during the process. A time shift or edited signal can evade that check. It provides no protection across restarts.
2. The [encoder](../ml/MODEL_CARD.md) computes spectral covariance features in four-second windows. Three rolling 12-second matches ending at seconds 16, 18 and 20 must pass, along with the full 20-second match. They are one correlated decision.
3. [Presence](PRESENCE.md) binds a fresh three-slot cue to the operation class and its digest. A challenge expires after six seconds. A different intent, stale state or wrong simulation label cannot authorize it.
4. Only the new 20-second embedding enters the [BCH decoder](../services/neuro/noha/vault/README.md). A recovered secret plus a disposable local device key unwraps a random ML-DSA-44 seed. Enrollment data never substitutes for a failed probe. The engine checks the signature against the original commitment, then locks. The matching evidence and gate are correlated. [Both have accepted other participants](../ml/RECOVERY.md).
5. The local trial signs random proof requests. The [testnet child](INTENT.md) receives a fixed payer at startup. It binds the account on the first authorization, accepts only a heartbeat followed by one transfer to that payer, and independently constructs the digests in Python. The SDK checks the simulated invocation and current ledger. The child trusts this parent process for the initial wallet and ledger number. No signing route is available from the UI.

The template, device key and ciphertext live in one process. A compromised process can bypass the controls. Python does not guarantee erasure of every copy. Neither the recordings nor account signatures are secret. The device key, biometric features and intermediate scores are never included in receipts.

## Live hardware

`make auth-live` is a distinct [consent-gated experiment](LIVE.md). It reads from one named local outlet and uses newly acquired samples for both enrollment and verification. It requires real-time blink responses and has no network payment route. The software path has been exercised with a synthetic inlet and simulated signals. No personal EEG has been collected. Testing with consenting wearers over multiple sessions remains necessary.

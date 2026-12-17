# Site calibration with a reserved cohort

The [first external experiment](LONGTERM.md) failed to reject many different-person attempts. This follow-up asks whether site-specific calibration helps when the original signal encoder stays fixed. The initial 16 external participants now form the development group. All 13 remaining participants with four complete eyes-open and eyes-closed visits form the final group. The held-out group belongs to the same study and site. This is a small, one-time replication using public replay.

## Protocol fixed before scoring the final group

Fit the same [joint model](JOINT.md) on participants 01–32 of OpenNeuro ds004148 with FCz reference and channels AF3, AF4, TP7 and TP8. The [four-visit data protocol](LONGTERM.md#input-checks) and its signal-quality rules apply unchanged. Use all four visits of the initial 16 people in OpenNeuro ds007176 to estimate the local mean and population covariance of the 291-dimensional unit embeddings. Subtract the mean, apply symmetric inverse-square-root whitening after adding three times the mean eigenvalue to the covariance diagonal, then normalize each vector to unit length. Keep this transformation fixed for every enrollment and return.

Development used all 120 unordered pairs of the initial 16 people. For each pair, fit the adjustment on the other 14 people, then score both directions separately. Each owner supplies their first two visits for enrollment. Both later visits of the owner and of the other person supply genuine and different-person comparisons. This gives 480 comparisons of each kind. Only 32 distinct genuine readings are available. Each is reused 15 times.

In an exploratory cosine comparison on those pairs, the fraction of genuine scores above the maximum different-person score was 78.1% without adjustment, 63.5% after subtracting the mean, and 64.6% after removing the mean direction. Whitening with ridge multipliers 0.25, 1, 3 and 10 gave 77.9%, 83.3%, 86.9% and 81.9%. These development measurements selected the multiplier. They cannot estimate final performance.

With the chosen adjustment, a fresh random helper for each ordered development pair gave a maximum different-person strength of 1.17090749. Rounding up to the next tenth fixed the cutoff at **1.20**. The cutoff retained 410 of the 480 repeated genuine strengths and zero of 480 different-person strengths in that draw. These counts describe calibration scores before BCH decoding and signature verification. The experiment uses one fixed cutoff for all subsequent runs.

Use V0 and V1 together to issue three independent sets of credentials before loading the final V2 or V3 probes. Require the original signer commitment and verify a fresh ML-DSA-44 signature for every success, including all ordered different-person comparisons supplied with the correct credential's device factor. Restore from an ML-KEM backup under a different device key before V3. Include all enrollment failures and all unusable readings. The [evaluation code](eval/holdout.py) never changes the adjustment, cutoff or credentials based on probe results.

## Recorded outcomes

Every participant enrolled and all four recordings per person passed quality checks. The [aggregate snapshot](metrics/holdout.json) preserves the original three independent issuances.

| Issuance | V2 genuine | V2 different person | V3 genuine after restore | V3 different person after restore | Both returns verified |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 7/13 | 0/156 | 9/13 | 0/156 | 6/13 |
| 2 | 7/13 | 0/156 | 9/13 | 0/156 | 6/13 |
| 3 | 7/13 | 0/156 | 9/13 | 0/156 | 6/13 |

**Each issuance verified 16 of 26 genuine attempts (61.5%) and rejected 10 (38.5%).** Each also rejected all 312 different-person comparisons. The three runs reuse the same 13 people and their recordings. They cannot establish a zero false-acceptance probability. Participants, credentials and probes recur across comparisons, which limits statistical inference. The sample differs from the first experiment, so differences in counts cannot isolate the effect of whitening or the cutoff. The genuine rejection rate remains too high for dependable access. No threshold changes were made after inspecting the final results.

## Chronology and signal separation

The [OpenNeuro release](https://doi.org/10.18112/openneuro.ds007176.v1.0.2) describes visits across approximately two years. Its [project summary](https://github.com/OpenNeuroDatasets/ds007176) gives a mean interval of 7.2 months. The [calendar audit](../data/chronology.py) reads the scan index of every selected visit. It counts a dated visit only when both conditions have acquisition times on the same calendar day. It reports only aggregate day differences and counts. The timing metadata is read separately from verification and never enters fitting, adjustment, cutoff selection or signing.

| Group | Dated visits | People with all dates ordered | Dated enrollment-to-return pairs | Positive gaps among those pairs |
| --- | ---: | ---: | ---: | ---: |
| Initial group | 24/64 | 1/16 | 8/64 | 8/8, spanning 8–665 days |
| Reserved group | 20/52 | 0/13 | 8/52 | 8/8, spanning 6–968 days |

Each person has four possible intervals from either of two enrollment visits to either return. Most intervals lack at least one date. One reserved participant's V1 timestamp precedes V0 by 55 days. Both visits contribute symmetrically to enrollment. No person was dropped or reordered. This is a test of distinct published visit labels. The dates cannot confirm the exact span, or even distinct days, for every participant.

The [second checksum manifest](../data/holdout.sha256) and [first manifest](../data/longterm.sha256) cover 232 distinct first-minute source prefixes and 232 distinct four-channel signals. The [loader](../data/holdout.py) rejects shared public identifiers and repeated hashes across the two sets. The manifests are local integrity checks on public files and do not establish the underlying identities of participants. Calendar metadata has no effect on those checks.

## Reproduce

The complete run requires the first cohort and [original training data](LONGTERM.md#reproduce). The 104 additional one-minute recordings require about 1.50 GB of transfer and 100 MB of extra space for the reduced local cache. No raw signals, embeddings, keys or participant-level outcomes are exported. A new run generates fresh projection masks and writes an ignored `ml/metrics/holdout.local.json`, leaving the recorded result unchanged. The optional development check uses new random calibration helpers and keeps the cutoff fixed. The timing audit reads 116 small public scan indexes.

```sh
export NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=services/neuro:.
.venv/bin/python -m ml.eval.holdout --development-only
.venv/bin/python -m ml.eval.holdout
.venv/bin/python -m data.chronology
.venv/bin/python -m pytest -q data/test_holdout.py ml/eval/test_holdout.py
```

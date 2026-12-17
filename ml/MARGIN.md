# Single-reading cross-day EEG recognition

The [margin encoder](../services/neuro/noha/margin.py) recovered the enrolled signer on all five return readings for **9 of 15 enrolled owners**. The [mixed model](COHERENCE.md) did so for 8. Both models recorded zero other-person signatures in 1,125 comparisons per issuance. Each comparison uses one reading. Later readings, earlier attempts and the participant number never enter the embedding or the signing decision.

## Sealed signature results

The [snapshot](metrics/margin.json) covers three fresh issuances against the same recordings from [OpenNeuro ds004148](https://openneuro.org/datasets/ds004148/versions/1.0.1). Each issuance has its own random projections, signer and device keys. The table counts verified ML-DSA-44 signatures.

| Issuance | Minute 1 | 2 | 3 | 4 | 5 after restore | Owner / 75 | Other / 1,125 | All five / 15 | Both final / 15 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 12 | 11 | 12 | 11 | 11 | 57 | 0 | 9 | 11 |
| 2 | 12 | 11 | 12 | 11 | 11 | 57 | 0 | 9 | 11 |
| 3 | 12 | 11 | 12 | 12 | 11 | 58 | 0 | 9 | 11 |

An additional run of the evaluation command with fresh credentials yielded 56, 57 and 58 owner signatures. All three issuances again verified nine owners on every reading, eleven on both final readings and zero other-person attempts.

One of 16 participants could not enroll. Including that person's five scheduled owner opportunities gives 57, 57 and 58 signatures out of 80 in the recorded snapshot. All 16 contributed return probes, including the person who could not enroll. One owner comparison and 14 other-person comparisons had unusable signal and remain in the denominators.

The same evaluation participants appeared in previous experiments. Aggregate results informed model selection. Reissuing credentials measures sensitivity to fresh randomness on fixed signals. It adds no new participants or days. Zero observed false accepts here cannot establish a population error rate. These measurements cover laboratory-cap recordings replayed offline. They do not measure live headset performance or liveness.

## Protocol

The [reader](../data/visits.py) selects AF7, AF8, TP9 and TP10 with the original FCz reference and resamples each minute to 160 Hz. A reading pairs one minute with eyes open and one minute with eyes closed. The [quality check](../services/neuro/noha/crossday.py) requires at least ten of 15 aligned four-second intervals to pass on all four channels in both conditions.

The [evaluation](eval/margin.py) issues credentials from minute 1 of sessions 1 and 2 on the first day. It finishes every enrollment before loading return probes. Session 3, about a month later, supplies five distinct readings from a single return visit. Each probe is tested once against every enrolled credential with that credential's correct device key. No retry or template update occurs. Before the fifth reading the [verifier](eval/sealed.py) restores the same signer from an ML-KEM backup under a new device key. Success requires passing the encrypted helper cutoff, BCH recovery, authenticated seed unwrap, the enrolled public commitment and a fresh signature check. The evaluator signs random challenges locally and sends no ledger transactions.

## Model fitting

The model retains the 1,347 dimensions and the shared [mixed-v1 projections](COHERENCE.md#model-and-calibration). It separates 14 unit vectors and scales each by the square root of its fitted weight. Their concatenation has unit length, so the cosine between embeddings equals the weighted sum of the 14 individual cosines. [The frozen weights](../services/neuro/noha/margin.py) apply to every person.

| Feature group | Paired conditions | Open | Closed |
| --- | ---: | ---: | ---: |
| Joint spatial covariance | 12.56% | 4.14% | 5.38% |
| Joint temporal power | 10.92% | 7.58% | 4.42% |
| Multitaper real coherency | 10.97% | — | 9.23% |
| Multitaper lag | 8.81% | — | 7.97% |
| Hann spectral shape | — | 2.52% | 6.80% |
| Hann imaginary coherency | — | 4.71% | 3.98% |

The [fitting script](train/margin.py) uses participants 01–32 only. Each of eight [partitions](eval/joint.py) splits the group into four folds of eight. For each fold the script refits the mixed transforms on the other 24 people, then compares session 1 with session 3 in the excluded fold. This step uses all 15 intervals of each development minute. The pooled scores contain 256 same-person and 1,792 other-person comparisons across repeated folds. These are fitting inputs.

For each candidate weight vector, compute the mean of the 38 lowest same-person cosines and the mean of the three highest other-person cosines. The loss subtracts the first mean from the larger of the second mean and 0.38. Add half the squared Euclidean distance to the original mixed weights. SLSQP minimizes this objective under nonnegative weights summing to one. The 0.38 floor encourages strong owner correlations for BCH recovery. It is used only in training.

The [calibration protocol](eval/sealed.py) uses participants 33–44. It compares the first return reading of each other person with five fresh helper draws per enrolled owner. The helper cutoff of **0.8863755470893027** admitted 6 of 660 other-person strengths under the original 1% empirical target. The calibration count is measured before BCH and signing. Testing uses participants 45–60. Local calibration reruns never change the frozen cutoff.

## Diagnostic comparisons

On one original mixed-v1 helper draw, 16 usable owner probes failed the strength check despite falling inside the 30-bit BCH radius. Seven failed both checks. Six other-person probes also fell inside the radius. We retained the strength requirement and fitted the weights to improve separation.

Development explored different tail fractions, floors, regularization, interval weighting, spatial and spectral groups, lag, phase and nonlinear scaling. We also tested three alternatives on the reused evaluation cohort.

| Alternative | Check | Owners / 75 | Others / 1,125 | All five / 15 |
| --- | --- | --- | --- | --- |
| Train on repeated 12-interval subsets | Signed | 56, 57, 56 | 0, 0, 0 | 9, 9, 9 |
| Normalize two frequency or coefficient groups within each branch | Helper diagnostic | 64, 62, 64 | 7, 8, 7 | 9, 9, 10 |
| Learn relative gains within spatial and frequency groups | Helper diagnostic | 61, 60, 59 | 1, 1, 0 | 9, 9, 8 |

For each diagnostic, passing means meeting the model's calibrated strength threshold and landing within the BCH radius with a known zero codeword. These checks performed no signing. The two-band alternative admitted other-person probes in every draw and was rejected. Ten additional diagnostic draws of the selected margin model gave 55–57 owner passes, 9 owners passing all five readings, 11 passing both final readings and zero other-person passes each. The maximum other-person strength across those draws was 0.8343.

## Reproduce

Use the [paired public recordings](../data/README.md#additional-minutes-for-cross-day-authentication). Missing files are fetched by the standard dataset reader. The first command below refits the weights. The second measures fresh calibration draws. The third writes the three-run signature report to `ml/metrics/margin.local.json`. Issuance randomness can change counts.

```sh
export PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m ml.train.margin
.venv/bin/python -m ml.eval.margin --calibration-only
.venv/bin/python -m ml.eval.margin
.venv/bin/pytest -q ml/eval/test_margin.py
```

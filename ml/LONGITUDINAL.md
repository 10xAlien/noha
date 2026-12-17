# Four-channel verification one month after enrollment

**With eyes open and a 20-second probe, the new encoder accepted one of 720 impostor comparisons and rejected 27 of 48 genuine attempts.** The earlier [VisitMetric](PERMANENCE.md) accepted 21 and rejected 29 on the same recordings. Using both eye conditions reduced the observed false accepts to zero in this sample but still rejected half the genuine attempts and doubled recording time.

These are exploratory cosine comparisons on public laboratory recordings. The evaluation excludes signal quality checks, continuous matching, signature recovery and live challenges. It cannot establish whether a wallet will unlock. The same participants were used in previous experiments and the sample is small. Independent replication is needed.

## Fixed chronological comparison

The [study](https://www.nature.com/articles/s41597-022-01607-9) recorded sessions 1 and 3 about a month apart. Use the first minute of rest per condition from [OpenNeuro ds004148 v1.0.1](https://openneuro.org/datasets/ds004148/versions/1.0.1), released under CC0. Enroll on session 1, then compare every disjoint session 3 probe against every enrolled template. Use AF7, AF8, TP9 and TP10 with the original FCz reference. These are laboratory cap recordings resampled from 500 to 160 Hz. The [reader](../data/visits.py) checks source hashes, channel order, sampling rate and units.

- **Participants 01–32** supplied all development and training data, with each participant's two visits kept together. We fixed the representation, regularization and condition weights using this group only.
- **Participants 33–44** supplied thresholds. For every duration and model, choose the lowest cutoff keeping empirical false accepts at or below 1% in calibration.
- **Participants 45–60** supplied 16 enrollment templates and all reported evaluation probes. We made no adjustments based on these results.

The [aggregate report](metrics/longitudinal.json) gives rates as fractions. EER is the interpolated equal error rate on test scores. FAR and FRR are false accept and false reject rates at the frozen calibration cutoff. The 20-second rows each have 48 genuine and 720 impostor comparisons. The 60-second rows have 16 and 240. Combined input requires two minutes for enrollment and twice the listed probe duration. Mean cosines compare a probe with the same person or a different person.

| Encoder and condition | Probe per condition | EER | FAR | FRR | Same mean cosine | Different mean cosine |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| VisitMetric, open | 20 s | 21.25% | 2.92% | 60.42% | 0.309 | 0.021 |
| New, open | 20 s | 12.50% | 0.14% | 56.25% | 0.421 | 0.010 |
| New, closed | 20 s | 14.58% | 0.14% | 52.08% | 0.504 | 0.005 |
| New, both | 20 s | 8.33% | 0.00% | 50.00% | 0.542 | 0.003 |
| VisitMetric, open | 60 s | 18.75% | 3.75% | 43.75% | 0.349 | 0.023 |
| New, open | 60 s | 12.50% | 0.42% | 43.75% | 0.490 | 0.011 |
| New, closed | 60 s | 16.25% | 0.00% | 31.25% | 0.583 | 0.005 |
| New, both | 60 s | 6.25% | 0.00% | 31.25% | 0.613 | 0.003 |

At 20 seconds per condition, the combined model's 95% bootstrap intervals were 2.22–17.36% for EER and 31.25–68.75% for FRR. For open alone the corresponding intervals were 6.25–25.00% and 37.50–75.00%. The calculation resamples whole probe participants 1,000 times and holds the fitted model, thresholds and gallery fixed. Comparisons share people and templates. Resampling an observed zero false accept count always yields zero and cannot bound future risk.

## Development and model

Prior work reports [repeatability of spectral shape](https://pubmed.ncbi.nlm.nih.gov/17892969/) and [relative stability of alpha frequency](https://pmc.ncbi.nlm.nih.gov/articles/PMC9541964/) across recordings. [Artifact research](https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/bme2/5158377) motivates caution in attributing features to neural activity. Our development comparisons explored spectral power, bipolar differences, real and complex cross-spectra, frequency smoothing, cosine transforms, reliability weights, regularization and ways to combine conditions. The following numbers describe the chosen design on the same data used for selection. They may be optimistic.

Four consecutive groups of eight each served once as validation participants, with the other 24 used for fitting. Pool the validation scores for 20 seconds per condition. The spatial branch captures relationships between electrodes. The second branch measures the spectrum at the two temporal electrodes. Combining both improved separation in all three development comparisons.

| Condition | Spatial EER | Temporal electrode EER | Combined branches EER |
| --- | ---: | ---: | ---: |
| Open | 16.96% | 19.79% | 14.58% |
| Closed | 12.50% | 14.14% | 11.16% |
| Both | 9.38% | 12.80% | 8.18% |

1. Split voltages into disjoint four-second windows. Within each window, remove a fitted line from five overlapping two-second frames spaced half a second apart. Apply a Hann taper and compute the Fourier transform.
2. Average real cross-spectral products within 17 bands. The edges in Hz are 2, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 21, 25, 30, 35 and 40. Exclude the upper edge. Reject flat channels and degenerate matrices.
3. For each band take the matrix logarithm of its four-by-four spectral covariance. For each of ten upper-triangle entries, retain the first eight orthonormal discrete cosine transform coefficients across the ordered bands. This gives 80 features. Separately average log power over TP9 and TP10 in each band for 17 more.
4. In combined mode average corresponding window features with 40% weight on open and 60% on closed, before standardization. Each condition has its own recording. Window indices identify corresponding elapsed times within those recordings. Single-condition models keep their own features unchanged.
5. Fit each branch independently. Standardize by training median and scaled median absolute deviation, clip to ±3 and subtract the training mean after clipping. Estimate within-person covariance around each person's mean over both visits. Add the average outer product of between-visit differences and a 0.25 identity ridge. Apply its inverse square root to downweight unstable directions.
6. Normalize each projected window separately per branch, average the vectors within the enrollment or probe and normalize again. Concatenate the two branch vectors and divide by the square root of two. The resulting 97-dimensional unit vector gives equal cosine weight to both branches. The same transform applies to every participant.

## Reproduction

Run from the repository root after setup. The [evaluator](eval/longitudinal.py) fetches missing recording prefixes through the data reader. The slow test uses only local files. Only summary measurements are published. No individual scores or templates are retained.

```sh
export PYTHONPATH=services/neuro:.
.venv/bin/python -m ml.eval.longitudinal
.venv/bin/python -m pytest -q ml/eval/test_longitudinal.py
```

The [in-memory training API](train/longitudinal.py) returns a [research encoder](../services/neuro/noha/longitudinal.py) for `train("open")`, `train("closed")` or `train("both")`. Its `embed` method takes four channels by samples at 160 Hz in volts. For combined recordings supply an additional leading axis ordered open, closed. Its `threshold` method takes seconds per condition, one of 4, 12, 20 or 60. Cutoffs assume the specified first-minute enrollment protocol.

## Controlled signature recovery with 20-second eyes-open probes

This comparison uses the first minute of session 1 for enrollment and three disjoint 20-second probes from the first minute of session 3. The [shared evaluator](eval/recovery.py) uses the same quality filters and consecutive score checks for both models. Each encoder retains its own 12- and 20-second cutoffs calibrated on participants 33–44. The two profiles change how the vault handles noisy embeddings.

The [new experiment](metrics/short_recovery.json) covers three combinations. The first row for the earlier model with the original gate comes from its [previous recorded run](metrics/visit_recovery.json) on the same inputs. Each participant received one enrollment attempt per combination. All signers, device keys and random projections are fresh, so count differences also reflect projection randomness. Each successful signature required a matching commitment and verified ML-DSA-44 signature on a disposable digest. The evaluator supplies the correct local device key and measures signing independently of the matcher, including for rejected probes. Both must succeed on the same trial to count in the final columns.

Fifteen of 16 people enrolled in each run. One enrollment failed quality checks. All 48 second-visit probes produced embeddings, each compared with all 15 available credentials. The same-person denominator is 45 and the different-person denominator is 675. Probes from the person who could not enroll still count against other signers.

| Encoder | Profile | Same matched | Same signed | Same both | Different matched | Different signed | Different both |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| VisitMetric | Legacy | 14/45 | 0/45 | 0/45 | 8/675 | 0/675 | 0/675 |
| VisitMetric | Drift v1 | 14/45 | 27/45 | 14/45 | 8/675 | 56/675 | 8/675 |
| New, open | Legacy | 8/45 | 0/45 | 0/45 | 0/675 | 0/675 | 0/675 |
| New, open | Drift v1 | 8/45 | 35/45 | 8/45 | 0/675 | 52/675 | 0/675 |

**The original gate failed for both encoders.** With the new encoder, the [optional drift profile](DRIFT.md) recovered 77.78% of genuine signatures but also signed 7.70% of comparisons between different people. The matcher rejected all those cross-person comparisons. It also rejected 37 genuine attempts, leaving only 8 of 45 successful combined checks. For VisitMetric, all eight matcher false accepts also recovered signatures with the new profile.

These counts differ from the single 20-second cosine scores above. The [matcher](../services/neuro/noha/matching.py) requires acceptable signal quality and passing 12-second scores at seconds 16, 18 and 20, plus the full 20-second score. Improved error correction cannot resolve a matcher rejection. Both decisions depend on the same input, and neither supports a security guarantee. There were no live users, presence challenges or ledger operations.

Run the [comparison](eval/short_recovery.py) from the root. It writes a fresh randomized report for the three new combinations and leaves the previous report unchanged.

```sh
export PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m ml.eval.short_recovery
.venv/bin/python -m pytest -q ml/eval/test_short_recovery.py ml/eval/test_recovery.py
```

# Exploratory model for month-to-month variation

The model improved separation between genuine and impostor scores in this experiment. It still rejected most genuine 20-second probes and made more false accepts than the earlier refit. It stays in the offline research workflow. The evaluator fits coefficients in memory, then discards them.

## Protocol

Use the [same recordings and chronological protocol](VISITS.md) from [OpenNeuro ds004148](https://openneuro.org/datasets/ds004148/versions/1.0.1). All participants were already included in the earlier research. The testing rows below describe follow-up experiments on that dataset. An independent replication is still needed.

Run from the repository root.

```sh
export PYTHONPATH=services/neuro:.
uv run --group replay python -m ml.eval.permanence
uv run --group replay python -m pytest ml/eval/test_permanence.py
```

### Development

Development used participants 01–32 only, in four consecutive blocks of eight. Each block supplied verification comparisons after fitting on the other three. Exploratory comparisons considered log spectral power, channel differences, common-average rereferencing, spectral shape, coherence and log covariance. We chose a representation that retains cross-channel covariance and divides alpha into narrower bands, motivated by [longitudinal spectral research](https://pubmed.ncbi.nlm.nih.gov/17892969/). The reported development error is pooled over the four validation blocks. Model choices were informed by those recordings, so that error is optimistic.

1. For every disjoint four-second window, subtract a fitted line from each two-second frame before applying the Hann taper. Compute log spectral covariance features as in the [model card](MODEL_CARD.md), with band edges at 2, 4, 8, 10, 12, 16, 20, 25, 30 and 40 Hz.
2. For each of 90 features, estimate the median and scaled median absolute deviation across training windows. Clip standardized deviations at ±3. This limits outlier influence without discarding difficult probes.
3. Estimate within-person covariance around the midpoint of each participant's two visit medians. Add the mean outer product of between-visit differences and a 0.01 identity ridge. Multiply by the inverse square root of this matrix to downweight directions that vary substantially within people. Normalize each window vector, pool and renormalize before cosine comparison.
4. Select thresholds separately for each duration at a calibration target of at most 1% empirical false accepts. As in the first study, each enrollment is 60 seconds and every probe is compared with all templates in its own evaluation cohort.

### Results

The [machine-readable report](metrics/permanence.json) keeps the experiments separate. Percentages below are rounded. EER is the interpolated equal error rate. FAR and FRR are the false accept and false reject rates at the chosen threshold.

- The fixed split fits on participants 01–32, calibrates on 33–44, then compares 45–60. The last group was previously evaluated in the [first study](VISITS.md).
- The rotation tests each of five consecutive groups of 12 in turn, calibrates on the preceding group with wraparound, and fits on the other 36. Each person supplies test probes once. Results are arithmetic means across folds. Test gallery size differs from the fixed split. Training cohorts overlap and the model choice used part of this dataset.

| Probe | Fixed EER | Fixed FAR | Fixed FRR | Rotation EER | Rotation FAR | Rotation FRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 s | 25.14% | 1.83% | 79.17% | 26.21% | 1.03% | 82.33% |
| 12 s | 22.50% | 3.42% | 60.00% | 22.67% | 1.33% | 73.33% |
| 20 s | 21.25% | 2.92% | 60.42% | 20.30% | 1.11% | 72.78% |
| 60 s | 18.75% | 3.75% | 43.75% | 18.33% | 1.21% | 63.33% |

The fixed 20-second test accepted 21 of 720 impostor comparisons and rejected 29 of 48 genuine probes. Conditional on the gallery and calibrated cutoff, 1,000 probe-subject bootstrap draws gave 95% percentile intervals of 12.36–31.25% EER, 0.97–5.14% FAR and 39.58–79.22% FRR. Small samples, session artifacts and reuse of the cohort limit interpretation. No result here measures headset liveness or validates recovery of a signing key.

## Offline signature recovery

**No genuine probe recovered a signature in this run.** Despite fewer matcher false accepts, the cross-month model failed to unlock any signer. A system that rejects every attempt cannot establish useful authentication performance.

The [new report](metrics/visit_recovery.json) covers participants 45–60. We fit the 90-dimensional VisitMetric on 01–32 and selected the original duration-specific cutoffs on 33–44 using the same fixed protocol as above. We then ran the unchanged [recovery procedure](RECOVERY.md). For comparison, the first two rows below reproduce the [earlier run](metrics/recovery.json) with the 16-dimensional PhysioNet model and its original cutoffs, on the same cross-month recordings.

| Encoder | Comparison | Matcher passed | Verified signature | Both passed |
| --- | --- | ---: | ---: | ---: |
| PhysioNet transfer | Same person | 17/45 | 25/45 | 17/45 |
| PhysioNet transfer | Different people | 80/675 | 239/675 | 80/675 |
| VisitMetric | Same person | 14/45 | 0/45 | 0/45 |
| VisitMetric | Different people | 8/675 | 0/675 | 0/675 |

In both runs 15 of 16 participants enrolled, with one quality failure. Each enrolled signer was tested against three disjoint 20-second probes from each participant, including the person who failed enrollment. The matcher checks signal quality, three overlapping 12-second scores and the complete 20-second score. These additional checks and the smaller gallery explain why matcher counts differ from the single-score experiment above.

All 48 probes yielded embeddings, each tested against 15 enrolled signers for 720 comparisons. The evaluator tried signing a disposable digest even when matching failed, supplying the correct local device key and checking any resulting signer commitment and signature. A separate synthetic test confirms that the adapter can sign with identical repeated input. No live challenges, accounts or ledger transactions were involved.

The original verification model, thresholds and gate remain unchanged. No retries or outcome-based adjustments were made. Each run uses fresh random keys and a separate random projection per enrolled signer. Results can vary with those projections. This comparison changes the feature space and calibration together, and it cannot isolate a cause for the failed recoveries. Trials share people, templates and enrollment conditions.

Run from the repository root after setup. The [evaluator](eval/visit_recovery.py) replaces only the new aggregate report. It retains no credentials or individual outcomes.

```sh
export PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
.venv/bin/python -m pytest -q ml/eval/test_visit_recovery.py
.venv/bin/python -m ml.eval.visit_recovery
```

# Cross-month verification with a laboratory EEG cap

At the frozen matching threshold, **13 of 16 participants matched after a month** using one minute of eyes-open rest and one minute of eyes-closed rest at each visit. None of 240 comparisons to another participant matched. Each comparison used all 61 cap channels. This paired protocol requires **120 seconds per visit** and has only 16 test identities.

## Recorded outcomes

Each condition has a 60-second enrollment. For the shorter probes, each participant made three disjoint attempts. The longer probe pools those same three attempts. The rows are correlated. All 240 recordings were retained for this comparison.

| Condition | Total probe | Equal error rate | False accepts | False rejects | Median genuine cosine | Cutoff |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Eyes open | 20 s | 7.78% | 4/720 (0.56%) | 24/48 (50.00%) | 0.451 | 0.448 |
| Eyes open | 60 s | 6.25% | 1/240 (0.42%) | 8/16 (50.00%) | 0.520 | 0.511 |
| Eyes closed | 20 s | 12.50% | 2/720 (0.28%) | 18/48 (37.50%) | 0.513 | 0.477 |
| Eyes closed | 60 s | 12.08% | 0/240 (0%) | 6/16 (37.50%) | 0.595 | 0.548 |
| Paired | 40 s | 4.17% | 0/720 (0%) | 17/48 (35.42%) | 0.455 | 0.432 |
| Paired | 120 s | 1.25% | 0/240 (0%) | 3/16 (18.75%) | 0.518 | 0.425 |

The equal error rate describes the crossing of the two empirical error curves as the threshold varies. The counts use the separate, pre-calibrated cutoffs, so an equal error rate of 1.25% can coexist with an 18.75% false reject rate. For the paired 120-second condition, a bootstrap of 1,000 whole probe participants gave 95% percentile ranges of 0–2.92% for equal error rate and 6.25–37.50% for false reject rate. The gallery and model were fixed. With zero observed false accepts, resampling those same comparisons can only reproduce zero. It provides no useful upper bound on risk. The [aggregate results](metrics/cap.json) include counts, cutoffs, cosine summaries and intervals for every arm.

## Protocol and model

The [OpenNeuro ds004148 study](https://www.nature.com/articles/s41597-022-01607-9) includes two sessions on the first visit. Enrollment uses only session 1 and verification only session 3, a month later. The [reader](../data/visits.py) verifies the first minute of [eyes-open](../data/visits.sha256) and [eyes-closed](../data/visits_closed.sha256) rest, orders the cap channels, converts microvolts to volts and resamples from 500 to 160 Hz. Only signal samples enter the encoder. Recording names, participant numbers, dates, demographic attributes and visit labels are excluded from the features.

Prior research on [stable spectral fingerprints across days](https://www.nature.com/articles/s41598-022-21384-0) motivated testing spectral structure alongside inter-electrode covariance. This experiment uses held-out participant verification. Identification accuracy in a known gallery cannot establish the false accept rate here.

1. **Development** used participants 01–32 in four consecutive groups of eight. Fit on the other 24 and compare within the omitted eight. Exploratory comparisons covered covariance, correlation, relative and absolute log power, different reference choices, spectral resolution and regularization. The selected approach combined useful separation with positive genuine cosine scores. The paired model's pooled development equal error rates were 5.21% for 20 seconds per condition and 5.80% for 60. The feature design, regularization and three comparisons were frozen before calibration and held-out scoring.
2. **Feature extraction** uses [disjoint 20-second blocks](../services/neuro/noha/cap.py). Subtract a common average at each sample. Within a block, subtract each frame's mean and apply a two-second Hann taper every second. Average log power across the 19 frames, then pool four adjacent half-Hz bins per band. Sixteen bands spanning 4 Hz up to 36 Hz and 61 channels give 976 features.
3. **Fitting** uses the median and scaled median absolute deviation of each feature across all development blocks. Clip standardized values to ±3. [Within-person whitening](train/cap.py) uses residuals from each participant's mean across both visits and all blocks. The inverse square root of the residual covariance with ridge 3 downweights features that drift. A low-rank implementation works in the sample space. All coefficients remain in memory.
4. **Pooling** normalizes each block to unit length. The paired arm fits each condition separately, concatenates corresponding normalized blocks with equal weight and normalizes the resulting 1,952 coordinates. Enrollment and full-length probes use the normalized average of three block vectors. Similarity is their dot product.
5. **Calibration** uses people 33–44 exclusively. For each mode and duration, choose the lowest cosine threshold with observed false accept rate at most 1% on that calibration group. The thresholds admit 3 of 396 or 1 of 132 impostor comparisons. The [evaluator](eval/cap.py) freezes all six before loading people 45–60. Each probe is tested against its true enrollment and the other 15 enrollments.

These participants were used in [earlier four-channel experiments](VISITS.md) and the [rotating split analysis](PERMANENCE.md). This is an exploratory comparison on a reused cohort. A fresh external cohort is needed. Cap placement, motion, eye and muscle activity, or other repeatable artifacts may contribute. Pairing also doubles acquisition time. The results do not isolate the effect of eye state or demonstrate live identity, wearable performance, signature recovery or payment safety.

## Reproduction

From the repository root, after installing project dependencies, run the following commands. The evaluator uses the local recording cache and retrieves missing prefixes through the dataset reader. Tests never download recordings. The slow comparison skips when the cache is incomplete.

```sh
export PYTHONPATH=services/neuro:.
.venv/bin/python -m ml.eval.cap
.venv/bin/pytest -q ml/eval/test_cap.py
```

`ml.train.cap.train(mode)` accepts `open`, `closed` or `paired`. A single-condition input has 61 rows. Paired input stacks the open recording above the closed recording for 122 rows. Both `embed` and `threshold` use 20 or 60 seconds **per condition**. The output JSON follows that naming convention.

A separate quality-controlled path, `embed_clean`, accepts the paired 122 × 9,600 array and a shared 15-element boolean mask of aligned four-second epochs. At least ten must be clean. It excludes every tapered frame touching a rejected epoch, skips blocks with fewer than two clean epochs and gives all retained blocks equal weight. The table above uses the original unmasked protocol. Masking changes the evidence and requires its own evaluation.

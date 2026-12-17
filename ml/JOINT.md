# Joint four-channel embedding for paired recordings

**Development comparison only.** At a point on the development ROC curve with 2 false accepts in 224 comparisons, the joint model accepted 82.03% of genuine attempts on average, compared with 75.39% for the [original paired model](LONGITUDINAL.md). The same 32 participants informed the model choices and the comparison. These estimates are optimistic. The experiment sets no operational threshold, tests no live headset and performs no signature recovery.

## Data and results

Use only participants 01–32 from [OpenNeuro ds004148 v1.0.1](https://openneuro.org/datasets/ds004148/versions/1.0.1), released under CC0. The [study](https://www.nature.com/articles/s41597-022-01607-9) recorded sessions 1 and 3 about one month apart. Use the first minute **per eye condition** at each visit, so enrollment and verification each take two minutes of recordings. The [reader](../data/visits.py) selects AF7, AF8, TP9 and TP10 in the original FCz reference and resamples to 160 Hz. Session 2 and later minutes are excluded.

| Encoder | True accept rate | False accept rate | Equal error rate | Same-person mean cosine | Different-person mean cosine |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original paired | 75.39% | 0.89% | 6.31% | 0.664 | 0.057 |
| Joint | 82.03% | 0.89% | 6.14% | 0.545 | 0.047 |

The joint model accepted more genuine attempts in five partitions, tied in two and accepted fewer in one. A lower mean same-person cosine could make recovery harder for an error-correcting code even when score separation improves. This is a reason to measure recovery separately. Changes in the two branches' relative weights, condition fusion and covariance estimates occur together. The experiment cannot isolate which change contributed to the difference.

### How to interpret the numbers

- Make four groups of eight people. Fit the projections using both visits of 24 people. Compare session 3 of each excluded person with all eight session 1 templates in that excluded group, giving eight genuine and 56 impostor comparisons. Rotate the excluded group through all four folds.
- Pool the 32 genuine and 224 impostor comparisons in one partition. Locate the most permissive point on that partition's score curve with at most 1% empirical false accepts. The selected operating point uses the same scores being summarized. It is descriptive and is never used in training or stored as a verification cutoff. Estimate equal error rate separately at the interpolated crossing of false acceptance and rejection.
- Use eight partitions. The first uses consecutive participant numbers. Generate each remaining partition with a fresh permutation of indices 0–31 from the same NumPy `default_rng(1349)` instance, then reshape to four rows of eight. Report arithmetic means of partition metrics. An attempt reappears across partitions, and comparisons within a partition share people and templates. These are not independent replications.

Exploration on participants 01–32 considered varying the regularization, adding partial between-person whitening, reweighting the two feature branches, and combining open, closed, paired and difference scores. The joint model was chosen for a higher true accept rate near 1% empirical false accepts. The partitions reuse development identities. They do not replace testing with new participants and independently chosen cutoffs.

## A single 291-dimensional unit vector

The [encoder](../services/neuro/noha/joint.py) consumes equal-length recordings, first eyes open and then eyes closed. It reuses the [four-second feature extractor](../services/neuro/noha/longitudinal.py). For each window, form a vector of 80 frequency-smoothed log covariance coefficients and 17 log powers averaged over the two temporal electrodes. The encoder uses three views of those features.

| View | Input | Weight in the final dot product |
| --- | --- | ---: |
| Paired | 40% open and 60% closed features, aligned by window index | 50% |
| Open | Open features only | 20% |
| Closed | Closed features only | 30% |

Fit the spatial and temporal branches separately in each view. Standardize each feature with its training median and scaled median absolute deviation, clip to ±3, then remove the training mean after clipping. Estimate within-person variation from residuals around each person's two-visit mean and the average outer product of the visit differences. Add half the sample covariance of the two-visit subject means and an identity ridge of 0.25. Whiten using the symmetric inverse square root of this sum. The [fit](train/joint.py) retains only shared transforms in memory.

For each branch, normalize the projected window vectors, average over the recording, then normalize that average. The spatial branch gets 75% cosine weight and the temporal branch 25%. Multiply each branch by the square root of its weight before concatenating, then do the same for the three views. Two such unit vectors have a dot product equal to the desired weighted sum of six branch scores. The encoder accepts complete four-second windows, but only 60 seconds per condition were compared here.

## Reproduction

From the repository root after setup, run the [development evaluator](eval/joint.py) and [synthetic checks](eval/test_joint.py). The reader uses verified local recordings when available and fetches missing public prefixes. The evaluator prints aggregate numbers and the true accept rate for each partition. It writes no individual scores, templates or weights.

```sh
export PYTHONPATH=services/neuro:. OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m ml.eval.joint
.venv/bin/python -m pytest -q ml/eval/test_joint.py
```

For offline research, `from ml.train.joint import train` exposes `train()`, which fits the final in-memory model on all 32 development participants. The resulting `JointEncoder.embed(paired)` accepts a NumPy array shaped `(2, 4, n)` in volts with a positive sample count divisible by 640. Use a separate evaluation to select any application-specific threshold.

# Spectral shape and phase in the sealed vault

**56 of 75 genuine attempts signed, up from 49–52 under the previous encoder.** Two of 1,125 other-person attempts also signed. A signature is counted only when it verifies under the enrolled ML-DSA-44 key. This is an exploratory comparison on reused recordings. It cannot establish personal identity, continuous presence or payment safety.

## Paired recordings at a return visit

The [OpenNeuro ds004148 study](https://www.nature.com/articles/s41597-022-01607-9) recorded two sessions on one day and a third about a month later. The [reader](../data/visits.py) selects AF7, AF8, TP9 and TP10 from the 61-channel laboratory cap. Every reading uses one minute each of eyes-open and eyes-closed rest. Enrollment uses the first minute pair of each day-one session. Each of the five return readings uses a separate minute pair. Five readings come from **one** return visit.

| Fixed recording protocol | [Joint reference](metrics/sealed.json) | [Shape and phase](metrics/phase.json) |
| --- | ---: | ---: |
| Enrolled | 15/16 | 15/16 |
| Genuine signatures per run | 49–52/75 | 56/75 |
| Genuine signatures including lost enrollment opportunities | 49–52/80 | 56/80 |
| Different-person signatures per run | 1–3/1,125 | 2/1,125 |
| Owners verified on every reading | 6–7/15 | 8/15 |
| Owners verified on both final readings, including restore | 10/15 | 10/15 |

The phase results matched across all three independent credential issuances. With a fixed participant order, each enrolled owner gets five genuine attempts and five attempts from each of the other 15 people with the correct device key. One genuine and 14 other-person attempts had unusable signals per run. Those attempts count as failures. All return readings use the same [quality checks](../services/neuro/noha/crossday.py) as the reference. No repeated measurement updates the credential. An ML-KEM backup rebinds the same signing key to a fresh device key before the last reading.

| Return minute | 1 | 2 | 3 | 4 | 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Genuine signatures among 15 | 12 | 11 | 12 | 11 | 10 |
| Different-person signatures among 225 | 0 | 1 | 1 | 0 | 0 |

The two errors underline why scoring only the last two readings would be misleading. People and recordings recur across trials. The earlier and later encoders use distinct calibration cutoffs and random projections. More genuine signatures in this experiment do not establish a general improvement or safer authorization.

## How the encoder works

The [model](train/phase.py) adds two kinds of information to the [joint encoder](JOINT.md). Each four-second interval supplies five overlapping, mean-centered, two-second Hann frames. Only bins from 3 Hz up to 39 Hz enter these new branches.

- **Spectral shape** uses four channels and six pairwise voltage differences. For each, average squared Fourier magnitudes over frames and take the logarithm. Keep orthonormal DCT-II coefficients 2 through 25, discarding the constant and first low-order component. A uniform amplitude multiplier leaves this branch unchanged.
- **Phase** uses the imaginary part of the complex cross-spectrum divided by the geometric mean of the two power spectra. For each channel pair average adjacent groups of three bins. The sign depends on electrode order. This descriptor cannot distinguish a neural source from every stable hardware or physiological artifact.

For each branch and eye condition, use development-only median scaling, clipping and regularized whitening. The covariance includes interval residuals, visit differences and a contribution from participant averages. Normalize each projected interval, average, then normalize again. The concatenated 1,059-dimensional unit vector assigns 60% of dot-product weight to the joint encoder and 20% to each new branch. Within each new branch the open and closed conditions get 40% and 60%. Matching and [BCH recovery](DRIFT.md) use the same encrypted helper, so they provide correlated evidence.

## Development and calibration

Training used people 01–32. Exploration included power, channel differences, smoothed spectral shape, real, imaginary and absolute coherency, temporal electrodes and ridge strengths. The selected recipe favored complementary shape and phase information and kept most of the weight on the original model. [Eight repeated partitions](eval/joint.py) fit 24 people per fold and score eight unseen people per fold. At the descriptive ROC point with two false accepts in 224 comparisons per partition, mean genuine acceptance rose from 82.03% to 85.55%. Mean equal error fell from 6.14% to 4.46%. These development comparisons omit the quality gate and signature path.

A separate [calibration](eval/sealed.py) on people 33–44 fixed the helper cutoff at **0.8375191198884061** before evaluating people 45–60. Six of 660 repeated calibration scores reached it across five helper draws. The statistic depends on the encoder. Numerical cutoffs cannot be compared directly across encoders. Calibration scores alone do not establish a false-acceptance probability.

## Reproduce

```sh
make setup
make eval-phase
export PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m ml.eval.phase --development-only
.venv/bin/python -m ml.eval.phase --calibration-only
.venv/bin/pytest -q ml/eval/test_phase.py
```

The [evaluator](eval/phase.py) always uses the original cutoff in a full run. A calibration rerun samples fresh helpers without changing that cutoff. Local reruns write `ml/metrics/phase.local.json`. The [browser and Wasm proof](../docs/PROOF.md) uses a separate issuance and just the final two readings. It cannot estimate performance across all five.

# Cross-day EEG with two spectral resolutions

The [MixedEncoder](../services/neuro/noha/mixed.py) remains available for credentials enrolled with mixed-v1. New public credentials use [weighted pooling](WEIGHTED.md). In three runs on public EEG it recovered the owner’s signer **52, 51 and 51 times in 75 attempts**. Each run observed **0 other-person signatures in 1,125 attempts**. Eight of 15 enrolled owners signed on all five return readings, up from six or seven with the previous joint model. Ten of 15 signed on both final readings with either model.

The earlier [shape and phase model](PHASE.md) recovered more owner signatures, 56/75, and also accepted two other-person attempts per run. We selected the mixed model for the observed reduction in wrong-person signatures and consistent recovery on the last two readings. The evaluation participants have appeared in earlier experiments and the aggregate results informed this selection. These are exploratory replay results on a small cohort. They do not establish an error rate for new users, headset performance or physical liveness.

## Measurements

The [public study](https://openneuro.org/datasets/ds004148/versions/1.0.1) recorded two sessions on one day and a return session about a month later. Each [reading](../services/neuro/noha/crossday.py) pairs 60 seconds of eyes-open rest with 60 seconds eyes closed. AF7, AF8, TP9 and TP10 come from a laboratory cap. The [reader](../data/visits.py) checks each byte range, converts microvolts to volts and resamples each minute independently to 160 Hz. A reading needs at least ten aligned four-second intervals passing all channel checks in both conditions.

| Model and profile | Owner / 75 | Other / 1,125 | All five / 15 | Both final / 15 |
| --- | ---: | ---: | ---: | ---: |
| [Joint, original](metrics/sealed.json) | 49–52 | 1–3 | 6–7 | 10 |
| [Shape and phase, original](metrics/phase.json) | 56 | 2 | 8 | 10 |
| [Joint, stricter calibration](metrics/coherence-comparisons.json) | 49–50 | 0–1 | 6 | 9–10 |
| [Multitaper, stricter calibration](metrics/coherence.json) | 45–48 | 0 | 6–7 | 9 |
| [Multitaper, original protocol](metrics/coherence-comparisons.json) | 46–48 | 0 | 6–7 | 9 |
| [First fusion, original protocol](metrics/coherence-comparisons.json) | 49–51 | 0 | 6–7 | 8–9 |
| [Mixed, original protocol](metrics/mixed.json) | 51–52 | 0 | 8 | 10 |

Each row describes three independent issuances using the same recordings. Within a run the unit is one enrolled credential and one reading. No score updates the enrollment, and there are no retries. Each return reading belongs to the same return visit. Five readings do not represent five different days.

The [evaluator](eval/coherence.py) uses 01–32 for development, 33–44 to calibrate and 45–60 to evaluate. The [training code](train/coherence.py) fits on the first open and closed minutes of sessions 1 and 3 of the development group. For each evaluation participant, session 1 minute 1 and session 2 minute 1 form the two enrollment embeddings. The evaluator issues all credentials before loading evaluation probes. It then tests minutes 1 through 5 of session 3. Before minute 5, an ML-KEM backup restores the signer under a fresh device key.

One participant failed enrollment, leaving 15 eligible owners and 16 probe donors. Counting all scheduled owner opportunities gives 51–52/80. One owner and 14 other-person attempts had unusable signal and remain in the denominators as failures. The evaluator supplies the correct device key even to other-person attempts. A successful [verification](eval/sealed.py) requires recovering the BCH secret, authenticating the wrapped seed, matching the enrolled public-key commitment and verifying a fresh ML-DSA-44 signature. These evaluations sign random digests and submit no ledger transactions.

| Mixed model | Minute 1 | Minute 2 | Minute 3 | Minute 4 | Minute 5 after restore |
| --- | ---: | ---: | ---: | ---: | ---: |
| Owner signatures / 15 | 9–10 | 11 | 11 | 10 | 10 |
| Other-person signatures / 225 | 0 | 0 | 0 | 0 | 0 |

The selected public demonstration also passed all five readings in eight fresh enrollments of participant 46. Participant 45 failed on both final readings against those same credentials. This exercise checks repeatability on fixed files. It adds no new people or visits.

## Model and calibration

The model combines two-second Hann frames and four-second multitaper spectra. Both estimators stay inside each accepted four-second interval. Every branch uses training-only robust scaling, clipping and regularized whitening. The [multitaper fit](train/coherence.py) gives weight to epoch deviations, within-person visit differences and half the between-person covariance, with a diagonal ridge of 0.5. The encoder normalizes projected intervals, averages each view and normalizes again. Scaling each view by the square root of its weight gives the following contributions to the cosine similarity of unit vectors.

| Component | Weight |
| --- | ---: |
| [Joint spectral covariance and temporal power](JOINT.md) | 50% |
| Real coherency with Fisher transform | 20% |
| Imaginary part of the matrix logarithm of the cross-spectrum | 10% |
| [Hann spectral shape](PHASE.md) | 10% |
| [Hann imaginary coherency](PHASE.md) | 10% |

The [multitaper branches](../services/neuro/noha/coherence.py) remove the epoch mean and slope. Thirteen discrete prolate spheroidal sequences with time-bandwidth product seven produce complex spectra. Sum outer products over four adjacent Fourier bins and all tapers per 1 Hz band from 2 to below 40 Hz. Compute real coherency from the normalized cross-spectrum and lag features from the imaginary part of its Hermitian matrix logarithm. Use twelve orthonormal DCT-II coefficients per electrode pair. Each branch splits its weight equally between closed rest and the 40% open plus 60% closed view. The resulting mixed vector has 1,347 components.

The first multitaper candidate gave 30% weight to the joint base, 30% to frequency shape of the real matrix logarithm, 20% to real coherency and 20% to lag. The first fusion used 30%, 20%, 10% and 20% respectively plus 10% for each Hann branch. The final model drops the multitaper shape branch and increases joint and real coherency weights. We explored taper bandwidth, feature choices, reliability weighting, conditioning, whitening and branch weights. On [eight development partitions](eval/joint.py) with 24 training and eight excluded participants per fold, the mean true accept rate at two false accepts per 224 comparisons was 82.03% for joint, 95.70% for multitaper, 96.48% for the first fusion and 92.97% for mixed. These descriptive ROC points exclude quality filtering and signature recovery. The first fusion’s higher development rate did not yield more returns verified by the vault.

The original calibration protocol uses the first return reading of participants 33–44 and five fresh projection draws per enrolled owner. As in [the original evaluation](eval/sealed.py), the threshold is the smallest value allowing at most 1% of the other-person helper strengths. Six of 660 reached the mixed cutoff of **0.9068587397714426**. The stricter comparison allowed at most 0.5% on two calibration readings and accepted six of 1,265 usable comparisons. Each model has its own score distribution and cutoff. The evaluator always uses the recorded cutoff for a given variant. Calibration reruns use fresh helper randomness and never update the running service.

## Model files and existing credentials

[The exporter](train/export_mixed.py) writes eight shared projections in [mixed-v1.json](models/mixed-v1.json). It reuses the six [joint projections](models/joint-v1.json). These files contain no per-user vectors or recording identifiers used at inference. The [runtime](../services/neuro/noha/recordings.py) verifies both SHA-256 pins and caches read-only arrays. A credential’s original authenticated binary64 day cutoff identifies one supported model. The old joint cutoff retains the joint encoder, including after restore and reissue. An unknown profile fails. The service never tries a second model after a failed verification. Replacing a vault creates a new signer.

## Reproduce

Use the [public recording cache](../data/README.md#additional-minutes-for-cross-day-authentication). The first full rebuild or evaluation downloads missing recordings. The browser uses the shipped projections directly.

```sh
make setup
export PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m ml.train.export_mixed --check
.venv/bin/python -m ml.eval.coherence --development-only
.venv/bin/python -m ml.eval.coherence --calibration-only
.venv/bin/python -m ml.eval.coherence
.venv/bin/pytest -q ml/eval/test_coherence.py services/neuro/tests/test_mixed.py
```

`make eval-mixed` runs the same evaluation from the repository root. The default run produces `ml/metrics/mixed.local.json` with aggregate counts. Use `--variant joint-strict`, `--variant coherence`, `--variant coherence-standard` or `--variant fusion` for the other new comparisons. Each writes an ignored local report. The option also selects the matching procedure for `--calibration-only`.

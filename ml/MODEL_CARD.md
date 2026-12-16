# Model card · EEGMMIDB cross-condition verification

## Trained metric

This research encoder checks whether features from a public eyes-open recording match a separate eyes-closed recording. It does not establish user presence, intent, liveness, or safety for payments. It has no hardware validation. Recordings from the same visit can share equipment, contact and other artifacts. See the [artifact study](https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/bme2/5158377).

### Training and evaluation

Reproduce using [the commands here](README.md). All recordings come from [PhysioNet EEGMMIDB v1.0.0](https://physionet.org/content/eegmmidb/1.0.0/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [attribution](../data/README.md).

| Participants | Purpose |
| --- | --- |
| S001–002 | Public replay demonstrations only |
| S003–014 | Historical pilot comparison, separate recalibration |
| S015–046 | Training, including exploratory subject-disjoint folds for model choices |
| S047–058 | Threshold selection |
| S059–074 | Final evaluation after freezing the transform and thresholds |

Use only AF7, AF8, T9 and T10 at 160 Hz. No participant IDs, dates, hardware identifiers or task labels enter inference. Pairing and splitting use IDs during training and evaluation. The temporal cap channels differ from TP9 and TP10 on a Muse headset.

1. Start with the first minute of each recording in volts. Form 15 disjoint four-second windows. For each window, compute three overlapping, demeaned, two-second Hann transforms. Sum real cross-spectral products within six bands bounded by 1, 4, 8, 13, 20, 30 and 40 Hz. The upper edge is excluded. Frequencies around power-line interference may carry session information and are excluded.
2. Apply the matrix logarithm to each positive-definite covariance matrix via [symmetric eigendecomposition](https://numpy.org/doc/stable/reference/generated/numpy.linalg.eigh.html). Concatenate the upper triangles into 60 features. Reject flat channels, nonfinite samples and rank-deficient bands. These checks do not establish signal quality.
3. Standardize on training windows. For each participant, average the open and closed conditions separately. Learn directions with high symmetric cross-condition covariance relative to within-person variability. The denominator combines within-person residual covariance, mean outer products of open-minus-closed differences, and an identity ridge of 0.05. Solve the [generalized eigenproblem](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.eigh.html) and retain 16 directions. This linear metric was inspired by [cross-view metric learning](https://openaccess.thecvf.com/content_cvpr_2015/papers/Liao_Person_Re-Identification_by_2015_CVPR_paper.pdf) and [spectral EEG research](https://pmc.ncbi.nlm.nih.gov/articles/PMC13469576/). No neural network weights are used.
4. Normalize every projected window to unit length. Average and renormalize 60 seconds of R01 for enrollment and disjoint groups of R02 windows for each probe duration. Compare by cosine similarity. Calibrate each method and duration separately for empirical FAR at most 1% on calibration participants. The fixed-feature reference below uses the same recordings and thresholds selected by the same rule.

### Held-out results

[Full report](metrics/metric.json) with rates stored as fractions. EER is the interpolated crossing of false accept and false reject rates on the test set. FAR and FRR use frozen calibration thresholds, so their values can differ sharply from EER. Percentages are rounded.

| Probe | Genuine / impostor comparisons | Reference EER | Metric EER | Metric FAR | Metric FRR |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 s | 240 / 3,600 | 31.11% | 8.33% | 1.00% | 51.25% |
| 12 s | 80 / 1,200 | 31.58% | 5.00% | 0.83% | 27.50% |
| 20 s | 48 / 720 | 31.25% | 4.17% | 0.83% | 29.17% |
| 60 s | 16 / 240 | 31.25% | 3.33% | 1.25% | 18.75% |

At 20 seconds the metric accepted six impostor comparisons and rejected fourteen genuine comparisons. The reference rejected all genuine comparisons at that duration. The corresponding metric bootstrap intervals were 2.22–8.33% EER, 0–2.08% FAR and 12.50–45.89% FRR. These are percentile intervals from 1,000 resamples of entire probe participants with replacement, conditional on the gallery and calibration. Repeated comparisons share people and templates. A zero bound cannot establish zero risk.

The report also compares both methods on the original pilot with thresholds recalibrated on S003–008 only. The learned model separated all 20-second genuine and impostor scores in that tiny test sample, yet its recalibrated threshold accepted 7.78% of impostor probes. That result illustrates the danger of relying on EER alone.

## Historical fixed-feature pilot

### Intended use

Research only. This pilot measures whether simple features from an eyes-open recording remain useful when the same person closes their eyes. High error rates make this baseline unsuitable for authentication, key recovery or spending decisions. There is no trained neural network in this experiment.

### Data and protocol

Use [PhysioNet EEGMMIDB v1.0.0](https://physionet.org/content/eegmmidb/1.0.0/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [attribution and preparation](../data/README.md). Reserve S001–S002 for demonstration. Calibrate on S003–S008 and test on S009–S014. These fixed, small convenience samples cannot establish population accuracy.

Enroll on R01, eyes open. Verify on R02, eyes closed. Use AF7, AF8, T9 and T10 at 160 Hz. These are recordings from a cap. The temporal sites differ from the Muse headband's TP9 and TP10. There is no evidence here about performance across visits, hardware, recording conditions beyond the two baselines, or live liveness challenges.

1. Take the first minute of each run and split into disjoint four-second windows. Apply a [Butterworth bandpass](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.butter.html) from 1 to 40 Hz, [forward and backward](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.sosfiltfilt.html) within each window, then subtract the common average. This is offline analysis.
2. Estimate [Welch power](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.welch.html) with two-second Hann segments at half overlap. Use log power per channel in the bands 1–4, 4–8, 8–13, 13–30 and 30–40 Hz, excluding each upper bound. Append the upper triangle of trace-normalized channel covariance.
3. Standardize with the mean and standard deviation of the calibration enrollment windows only. Normalize each feature vector to unit length. Form a template by averaging each person's enrollment vectors and normalizing the mean. Compare each probe by cosine similarity against every template in its own partition. The longer condition pools three successive probe vectors before normalizing the mean.
4. For each duration, choose the most permissive threshold that keeps empirical false accepts at or below 1% on calibration impostor comparisons. Freeze it for testing. Report test false accept rate (FAR) and false reject rate (FRR). Compute a separate descriptive equal error rate (EER) by linearly interpolating the test error curves. EER does not determine the operating threshold.

### Measured results

Reproduce with `uv run --group replay python -m ml.eval.baseline`. The [JSON report](metrics/baseline.json) stores rates as fractions. The table shows rounded percentages.

| Probe duration | Genuine comparisons | Impostor comparisons | EER | FAR | FRR |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 s | 90 | 450 | 36.67% | 17.56% | 50.00% |
| 12 s | 30 | 150 | 36.00% | 18.00% | 50.00% |

The calibration target did not transfer to these test subjects. Longer probes did little to help. The six test participants contribute many correlated comparisons. Reported low and high bounds are exploratory 2.5th and 97.5th percentiles from 2,000 bootstrap draws of whole probe subjects with replacement, conditional on the fixed gallery and threshold. They omit uncertainty in enrollment and calibration. Individual scores, templates and feature vectors are never published.

## Outstanding validation

This pilot has no contact-quality rejection, automatic re-enrollment, continuous lock policy or replay detector. Motion and equipment artifacts may dominate. Compare against a trained encoder on a larger, independent multi-session dataset before drawing conclusions about identity. See [research notes](../docs/research/R6-eeg-biometrics.md).

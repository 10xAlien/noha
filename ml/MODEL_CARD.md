# Model card · EEGMMIDB cross-condition baseline

## Intended use

Research only. This pilot measures whether simple features from an eyes-open recording remain useful when the same person closes their eyes. High error rates make this baseline unsuitable for authentication, key recovery or spending decisions. There is no trained neural network in this experiment.

## Data and protocol

Use [PhysioNet EEGMMIDB v1.0.0](https://physionet.org/content/eegmmidb/1.0.0/) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). See [attribution and preparation](../data/README.md). Reserve S001–S002 for demonstration. Calibrate on S003–S008 and test on S009–S014. These fixed, small convenience samples cannot establish population accuracy.

Enroll on R01, eyes open. Verify on R02, eyes closed. Use AF7, AF8, T9 and T10 at 160 Hz. These are recordings from a cap. The temporal sites differ from the Muse headband's TP9 and TP10. There is no evidence here about performance across visits, hardware, recording conditions beyond the two baselines, or live liveness challenges.

1. Take the first minute of each run and split into disjoint four-second windows. Apply a [Butterworth bandpass](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.butter.html) from 1 to 40 Hz, [forward and backward](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.sosfiltfilt.html) within each window, then subtract the common average. This is offline analysis.
2. Estimate [Welch power](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.welch.html) with two-second Hann segments at half overlap. Use log power per channel in the bands 1–4, 4–8, 8–13, 13–30 and 30–40 Hz, excluding each upper bound. Append the upper triangle of trace-normalized channel covariance.
3. Standardize with the mean and standard deviation of the calibration enrollment windows only. Normalize each feature vector to unit length. Form a template by averaging each person's enrollment vectors and normalizing the mean. Compare each probe by cosine similarity against every template in its own partition. The longer condition pools three successive probe vectors before normalizing the mean.
4. For each duration, choose the most permissive threshold that keeps empirical false accepts at or below 1% on calibration impostor comparisons. Freeze it for testing. Report test false accept rate (FAR) and false reject rate (FRR). Compute a separate descriptive equal error rate (EER) by linearly interpolating the test error curves. EER does not determine the operating threshold.

## Measured results

Reproduce with `uv run --group replay python -m ml.eval.baseline`. The [JSON report](metrics/baseline.json) stores rates as fractions. The table shows rounded percentages.

| Probe duration | Genuine comparisons | Impostor comparisons | EER | FAR | FRR |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 s | 90 | 450 | 36.67% | 17.56% | 50.00% |
| 12 s | 30 | 150 | 36.00% | 18.00% | 50.00% |

The calibration target did not transfer to these test subjects. Longer probes did little to help. The six test participants contribute many correlated comparisons. Reported low and high bounds are exploratory 2.5th and 97.5th percentiles from 2,000 bootstrap draws of whole probe subjects with replacement, conditional on the fixed gallery and threshold. They omit uncertainty in enrollment and calibration. Individual scores, templates and feature vectors are never published.

## Outstanding validation

This pilot has no contact-quality rejection, automatic re-enrollment, continuous lock policy or replay detector. Motion and equipment artifacts may dominate. Compare against a trained encoder on a larger, independent multi-session dataset before drawing conclusions about identity. See [research notes](../docs/research/R6-eeg-biometrics.md).

# EEG verification one month after enrollment

The verification threshold calibrated on PhysioNet performed poorly on recordings acquired a month apart. Retraining the same architecture on a separate group from the new dataset reduced false accepts but rejected most genuine probes. None of these methods is suitable for authorizing a payment.

## Reproduction

```sh
export PYTHONPATH=services/neuro:.
uv run --group replay python -m ml.eval.visits
uv run --group replay python -m pytest ml/eval/test_visits.py
```

The evaluator downloads the first minute of each required recording when absent, verifies the [pinned file prefixes](../data/visits.sha256), and writes [aggregate results](metrics/visits.json). This is a separate evaluation from the [PhysioNet model card](MODEL_CARD.md). The original model file is unchanged.

## Protocol

Use 60 participants from [OpenNeuro ds004148](https://openneuro.org/datasets/ds004148/versions/1.0.1), released under CC0. In the [study protocol](https://pmc.ncbi.nlm.nih.gov/articles/PMC9470564/), sessions 1 and 2 were on the same visit and session 3 was a month later. Enroll on the first 60 seconds of eyes-open rest in session 1. Verify on disjoint windows in the first 60 seconds of eyes-open rest in session 3. Session 2 never enters the experiment.

The [reader](../data/visits.py) selects AF7, AF8, TP9 and TP10 from laboratory recordings referenced to FCz, converts microvolts to volts and resamples from 500 to 160 Hz. All 120 runs were retained, including seven with excursions above 1 mV in absolute value. No contact-quality, movement or blink rejection was applied. The electrodes occupy Muse-like locations on a laboratory cap. These are not consumer headset measurements.

| Approach | What was fitted |
| --- | --- |
| Reference | Original fixed band power and covariance features. Standardization from session 1 of participants 33–44, then thresholds on both sessions of that same calibration group. |
| Transfer | Original PhysioNet model and thresholds, unchanged. The original temporal electrodes were T9 and T10. |
| Refit | Train the same 16-dimensional projection on both visits from participants 01–32. Fit new thresholds on participants 33–44. Keep coefficients in memory. |

All approaches enroll the same 16 test participants, IDs 45–60. Each probe is compared to the correct template and 15 others. Each duration has its own threshold targeting at most 1% false accepts on the respective calibration data. The equal error rate (EER) is descriptive. False accept rate (FAR) and false reject rate (FRR) use the frozen thresholds. The [script](eval/visits.py) shares the same trial construction and subject bootstrap as the PhysioNet comparison.

## Results

Each cell lists **EER / FAR / FRR** as percentages. Counts are comparisons, with repeated attempts from the same participants.

| Probe | Genuine / impostor | Reference | Transfer | Refit |
| --- | ---: | ---: | ---: | ---: |
| 4 s | 240 / 3,600 | 32.06 / 12.19 / 68.33 | 40.64 / 18.89 / 55.42 | 30.42 / 2.25 / 90.42 |
| 12 s | 80 / 1,200 | 30.00 / 13.42 / 62.50 | 40.92 / 21.25 / 52.50 | 28.58 / 2.17 / 92.50 |
| 20 s | 48 / 720 | 27.92 / 14.58 / 60.42 | 41.67 / 17.92 / 56.25 | 27.08 / 1.67 / 89.58 |
| 60 s | 16 / 240 | 31.25 / 14.17 / 56.25 | 43.75 / 28.33 / 43.75 | 25.00 / 2.50 / 81.25 |

On 20-second probes the refit accepted 12 of 720 impostor comparisons and rejected 43 of 48 genuine attempts. Its 95% percentile bootstrap ranges were 18.75–39.58% EER, 0.14–3.20% FAR and 77.08–97.92% FRR. The report uses 1,000 resamples of entire probe participants, conditional on the enrolled templates and fixed thresholds. It does not account for uncertainty in training or calibration.

The transfer comparison changes dataset, equipment, temporal electrode locations, time interval and verification condition together. It cannot isolate the effect of elapsed time alone. These recordings contain no liveness challenges, independent hardware trials or key-recovery measurements.

## Exploratory follow-up

The [follow-up](PERMANENCE.md) tests a separate model designed for recordings separated by a month. It uses the same dataset after these results were known. Its results are exploratory.

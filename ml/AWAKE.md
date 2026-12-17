# Awake-to-sign measurements

The [headset console](../docs/LIVE.md) uses frontal EEG to decide whether a local proof can proceed. It requires two adjacent 30-second wake readings, four-channel contact, fresh identity evidence, a random blink response, explicit confirmation and successful local key recovery. The wake estimate is a screening signal. It cannot establish consent or diagnose a sleep disorder.

## What we measured

The [wearable study](metrics/alertness-headband-v1.json) uses the [Bitbrain Open Access Sleep dataset from López-Larraz et al.](https://doi.org/10.18112/openneuro.ds005555.v1.1.3) under CC0. We used both headband EEG channels near AF7 and AF8, sampled at 256 Hz. Human consensus from three independent PSG scorers provides the reference labels. The loader reads only `stage_hum` from the PSG events and ignores machine scores. The [SHA-256 manifest](../data/boas.sha256) identifies one recording per person. Our loader verifies unique participant IDs across all splits, including nights with different filenames.

The reference labels are wake, N1 as a proxy for drowsiness, and N2, N3 or REM as sleep. Disconnections are excluded. Unknown estimates and rejected signal quality remain in the denominators. The first valid window after each gap cannot pass. The gate requires the current and preceding estimates to be awake, and we score the result against the current epoch. Neighboring decisions share signal and participants.

The first configuration used nine training and four calibration participants. A check on eight additional people found three false wake decisions in 5,746 non-wake epochs. That group became part of calibration. The final test uses eight more participants who contributed neither weights nor calibration data.

| BOAS group | Single-window false wake | Two-window false wake | Two-window wake accepted | People with a wake acceptance |
| --- | ---: | ---: | ---: | ---: |
| Training | 1 / 7,634 | 0 / 7,634 | 193 / 1,402 | 8 / 9 |
| Calibration | 12 / 9,129 | 0 / 9,129 | 62 / 1,400 | 9 / 12 |
| Held-out evaluation | 12 / 5,457 | 3 / 5,457 | 129 / 1,461 | 8 / 8 |

The gate is restrictive. It refused 1,332 of 1,461 waking epochs in the held-out evaluation. A 60-second wake decision alone also permitted three incorrectly classified non-wake epochs. These are screening decisions before the separate 20-second identity check, blink challenge, vault recovery and signature verification.

We then evaluated the monitor’s **20 additional seconds of wake checks** with the same frozen weights and threshold. From each accepted pair with a scored next epoch, the evaluator advances by two seconds ten times. Every step requires two passing windows and usable signal. Across the eight evaluation participants, **36 waking starts from five people** passed. No passing sequence began or ended in a non-wake epoch. The [report](metrics/alertness-headband-v1.json) records the accepted sequences by start and end label, with wake first on each axis. This secondary analysis uses the same people and models a request aligned with the scoring grid.

## How the gate works

The [loader](../data/boas.py) converts each half-second block to 160 Hz, matching the [live adapter](../services/neuro/noha/live.py). The [feature extractor](../services/neuro/noha/alertness.py) divides each 30-second input into 15 two-second Hann frames. It measures normalized log power in 12 frequency bands from 0.5 to 38 Hz, spectral entropy and change in power relative to the median frame. The mean, standard deviation and mean absolute frame-to-frame change of those values give 84 features across two channels.

The [training code](train/headband_alertness.py) standardizes on the clean training epochs and averages logits from three class-balanced neural networks, each with 16 tanh units. It clips each standardized input to ±4 for inference and rejects an entire epoch if any feature exceeds six training standard deviations. Calibration measures the weaker wake logit margin of each adjacent pair ending in non-wake. The threshold is the larger of four or the highest such margin in training and calibration plus 0.5. A weak or ambiguous prediction gives `unknown`.

The measured decisions use the original 30-second scoring grid. The live monitor checks rolling windows every two seconds. A wearer can trigger a refusal at any of those checks. The headband dataset has two channels and no signing or blink challenges. It cannot measure approval reliability, false signatures or accuracy on physical Muse S Athena hardware.

## Separate laboratory study

The [laboratory model](models/alertness-v1.json) uses [Sleep-EDF Expanded v1.0.0, Kemp et al.](https://www.physionet.org/content/sleep-edfx/1.0.0/), with Fpz–Cz and Pz–Oz sampled at 100 Hz. The study used first nights from 40 participants. We mapped technician-scored W to wake, stage 1 to drowsy and stages 2–4 and REM to sleep. Unknown and movement annotations were excluded. All other labeled epochs were retained, including long periods of daytime wakefulness.

The [laboratory results](metrics/alertness-v1.json) separate 16 training participants, eight calibration participants, eight initial evaluation participants and a final independent group of eight. A single-window prediction marked one non-wake epoch awake in the initial evaluation. Requiring a second consecutive wake reading reduced this to zero. The final group tests the resulting rule.

| Sleep-EDF group | Single-window false wake | Two-window false wake | Two-window wake accepted | People with a wake acceptance |
| --- | ---: | ---: | ---: | ---: |
| Initial evaluation | 1 / 6,183 | 0 / 6,183 | 8,047 / 15,402 | 8 / 8 |
| Independent confirmation | 2 / 6,711 | 0 / 6,711 | 6,973 / 14,682 | 8 / 8 |

A development check on the four initial wearable calibration participants exposed a montage shift. Directly applying the laboratory model to the two headband channels yielded 26 false wake decisions across 3,383 non-wake epochs before signal-quality filtering. This motivated the separate wearable model. The browser uses only the wearable model.

## Reproduce

The JSON weights ship with Noha. Running the browser requires no dataset downloads. The following commands fetch public files into ignored local caches and regenerate the measurement reports. Each dataset needs about 2 GB. Obtain and test them separately if storage is limited.

```sh
uv sync --frozen --group replay --group live
.venv/bin/python -m data.boas
PYTHONPATH=services/neuro .venv/bin/python -m ml.train.headband_alertness
.venv/bin/python -m data.sleep_cassette
PYTHONPATH=services/neuro .venv/bin/python -m ml.train.alertness
.venv/bin/pytest -q services/neuro/tests/test_awake.py
```

Pass `--fit` to either training command to replace its bundled weights. The fixed random seeds and optimization budgets define the training procedure. Floating-point implementations can change the fitted coefficients. Each report binds the exact evaluated model and dataset manifest by SHA-256.

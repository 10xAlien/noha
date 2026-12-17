# Awake-to-sign measurements

The [headset console](../docs/LIVE.md) uses frontal EEG to decide whether a local proof can proceed. It requires two adjacent 30-second wake readings, four-channel contact, fresh identity evidence, a random blink response, explicit confirmation and successful local key recovery. The wake estimate is a screening signal. It cannot establish consent or diagnose a sleep disorder.

## Live checks through confirmation

The [monitor](../services/neuro/noha/awake.py) rechecks wakefulness every two seconds during the identity reading. While blinking and awaiting confirmation, it checks every new half-second block, including the final block before an unlock can sign. The wake history includes the cue response. The identity template excludes prompted blinks. Drowsy, asleep or unknown readings cancel a pending review, remove its saved unlock grant and require a new request. Disconnecting clears both histories.

The [signal checks](../services/neuro/noha/alertness.py) look for steps and flatlines across the boundary between epochs, nearly identical or inverted channels with absolute correlation of at least 0.99999, and changes greater than eightfold in the median one-second deviation of any electrode between epochs. These checks only reject inputs. The live classifier keeps its original weights, cutoff and two-window rule.

## Rolling review experiment

The [offline evaluator](eval/awake.py) checks every possible two-second start on the cached nights. Each review has 60 seconds of prior EEG and 20 seconds of new evidence. It scores the starting pair of 30-second windows and ten more pairs at two-second intervals. All 11 pairs must satisfy contact, channel independence, gain and model range checks. The published [measurements](metrics/awake-rolling-v2.json) stop before the blink cue. No identity checks, signatures or payments ran in this evaluation.

The strict policy requires both wake margins to clear the trained cutoff at all 11 checks. The sustained candidate keeps the same cutoff on both windows at the beginning and end. Between them, every margin must reach 4.0 and the earlier and later windows must each average at least the trained cutoff over the review. This candidate only runs in the evaluator.

| Scored starts | Eligible | Strict | Sustained |
| --- | ---: | ---: | ---: |
| BOAS 8 awake | 2,591 | 82 | 202 |
| BOAS 8 includes non-wake | 3,505 | 0 | 0 |
| Sleep-EDF 43 awake | 32,391 | 528 | 912 |
| Sleep-EDF 43 includes non-wake | 8,415 | 0 | 0 |

Each start overlaps its neighbors. A start counts as awake when all 11 checks end in human-scored wake. A non-wake start includes at least one check ending in N1 or sleep. Any unscored time in the full 80 seconds excludes that start, including 1,305 Sleep-EDF starts. Signal failures stay in the denominator. BOAS 8 contributed to calibration. Sleep-EDF 43 supplied a separate lab recording with different electrode positions. Both use the same frozen headband weights in this comparison. These two people cannot establish a wearer-level error rate.

On the [UNIVERSE recordings](WEARABLE_DATES.md), the strict rule found at least one eligible review in **1 of 22 field visits** and the sustained candidate in **2 of 22**. Neither completed a review on the 44 lab visits. The lab screen used the interval from second 60 to 540 and the field screen used the complete cached prefix after second 60. Failed four-second blocks retained their positions. These recordings lack human sleep labels, so the counts describe availability alone. New scored wearable nights are needed before changing the live rule.

### Why the spectral adjustment stays offline

A separate experiment aligned the 12 mean log-power bands of each frontal electrode. It shifted them by 75% of the difference between the BOAS 8 wake median and the median across eligible first lab visits of UNIVERSE participants 101–111. Each participant contributed one median from more than 20 usable windows. The other 11 lab participants contributed no calibration values. The lab groups had already been screened with the strict rule. The 22 field visits share participants with the lab set.

The adjusted rule required a positive wake margin above 0.4 from every original window, plus a sustained decision after adjustment. It passed 204 wake and zero non-wake starts on BOAS 8. On Sleep-EDF 43, it passed 4,022 wake starts and **132 non-wake starts**. This result rules out using that adjustment in the headset monitor.

After inspecting the errors, we added a second check requiring both sides of the unadjusted sequence to average at least the original cutoff and every individual margin to reach 4.0. This retained 133 and 1,572 wake starts on the two nights and rejected every non-wake start in the rerun. It found a usable review in one of 22 development lab visits, zero of 22 reserved lab visits and one of 22 field visits. This comparison reused the same data and requires independent replication. No adjusted score reaches a signer.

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

The original measurements use the 30-second scoring grid. The headband dataset has two channels and no signing or blink challenges. It cannot measure approval reliability, false signatures or accuracy on physical Muse S Athena hardware.

## Separate laboratory study

The [laboratory model](models/alertness-v1.json) uses [Sleep-EDF Expanded v1.0.0, Kemp et al.](https://www.physionet.org/content/sleep-edfx/1.0.0/), with Fpz–Cz and Pz–Oz sampled at 100 Hz. The study used first nights from 40 participants. We mapped technician-scored W to wake, stage 1 to drowsy and stages 2–4 and REM to sleep. Unknown and movement annotations were excluded. All other labeled epochs were retained, including long periods of daytime wakefulness.

The [laboratory results](metrics/alertness-v1.json) separate 16 training participants, eight calibration participants, eight initial evaluation participants and a final independent group of eight. A single-window prediction marked one non-wake epoch awake in the initial evaluation. Requiring a second consecutive wake reading reduced this to zero. The final group tests the resulting rule.

| Sleep-EDF group | Single-window false wake | Two-window false wake | Two-window wake accepted | People with a wake acceptance |
| --- | ---: | ---: | ---: | ---: |
| Initial evaluation | 1 / 6,183 | 0 / 6,183 | 8,047 / 15,402 | 8 / 8 |
| Independent confirmation | 2 / 6,711 | 0 / 6,711 | 6,973 / 14,682 | 8 / 8 |

A development check on the four initial wearable calibration participants exposed a montage shift. Directly applying the laboratory model to the two headband channels yielded 26 false wake decisions across 3,383 non-wake epochs before signal-quality filtering. This motivated the separate wearable model. The browser uses only the wearable model.

## Reproduce

After setup, the following checks run offline. The rolling report uses the two cached recordings above and both UNIVERSE manifests. The optional `--evaluate-boas` flag requires all eight previously reserved nights and the participant table in the local cache.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m ml.eval.awake
.venv/bin/pytest -q ml/eval/test_awake.py services/neuro/tests/test_awake.py
```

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

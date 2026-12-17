# Recognizing returning Muse 2 wearers

This offline study tests a specific question. Can the same 12 people who supplied public development recordings unlock and sign on later dates? It uses [HEROIC](https://doi.org/10.5281/zenodo.11493897), recorded with a Muse 2 in the [home study by Sugden et al.](https://doi.org/10.1186/s12859-024-05865-9). The [acquisition notes](../data/MUSE.md) document exclusions, units and the 256 Hz signal checks. The original [laboratory model transfer](INDEPENDENT.md#heroic-muse-2) used shorter resting recordings and accepted other people. It remains a separate experiment.

## Locked protocol

The [manifest](models/muse-v1.json) pins the archive, signal loader, [encoder](../services/neuro/noha/muse.py), helper, thresholds and dates. The [evaluation](eval/muse.py) checks this manifest before loading EEG.

| Visit | Role |
| --- | --- |
| 1 | Lab development check, including cross-person helper strengths. One recording has no usable four-channel epochs. |
| 2 | First home visit. Issue a credential using two disjoint sets of four-second windows from this visit alone. |
| 2 and 3 | Fit the population model on paired home visits from all 12 people. |
| 4 | Evaluate all 12 on a later date. The previous transfer experiment also evaluated this visit. |
| 5 | Evaluate all eight available fifth visits after restoring every vault to a fresh device key. These dates were unused in the earlier model studies. |

Each set spans the full recording, including task changes. A contains alternating windows beginning with the first, B contains the other windows. All four channels must pass in at least 12 windows per set. A and B share no samples. They come from one visit and can share environmental, contact and physiologic effects. These are replay readings, with no live-presence or response-time measurement.

## What the headband model learns

1. Detrend each four-second window separately. Estimate a complex cross-spectrum in 38 one-Hz bins from 2 to below 40 Hz using seven Slepian tapers. Keep the native Fpz reference.
2. Summarize seven views of the four electrodes. Use real log-covariance, its 15–39 Hz slice, partial and ordinary coherence, imaginary log-covariance, the shape of its real diagonal and the power of pairwise electrode differences. Trim 15% of each tail per coordinate across windows and keep 12 cosine-transform components per view. Drop the first two components for the diagonal shape.
3. Standardize with the pooled development mean and scale. Clip to three standard deviations, apply a tenth-power scale correction and normalize each view. The 15–39 Hz view receives twice the squared weight. The result has 576 continuous coordinates.
4. For the two development visits let A and B be the matrices of normalized whole-visit vectors, paired by participant. Whiten the span of normalized sums with ridge 0.1. Retain a 0.1 residual of the original vector. Fit once in memory using the shared population matrices. No person identifier, visit number, device identifier, task cue or timestamp enters a feature.
5. For a probe x, require cosine agreement of at least 0.40 between Ax and Bx. Compute it with the three aggregate second moments. This check rejects a signal that gives inconsistent responses across the two training days. The check receives no claimed identity and supplies no signing key.
6. Require the sealed correlation threshold of 1.55, then BCH recovery and authenticated decryption. The largest observed other-person strength in five development helper draws was 1.388. The chosen threshold leaves an additional margin. No threshold adjustment or alternate encoder runs on a refusal.

Only the encrypted biometric helper is persisted in the vault alongside the protected signing material. The shared model uses the same participants as the evaluation, including visit 3. Enrollment uses one recording after that model is fitted. Testing on later dates measures this closed cohort. It cannot establish accuracy for unseen people, new headsets or live captures.

## Reproduce

Run `make setup` then `make eval-muse`. The first run retrieves the [verified public archive](../data/HEROIC.md#run). The report goes to `ml/metrics/muse.local.json`. It contains aggregate counts only. Each run issues 12 independent secrets, helpers and signers before reading the evaluation EEG.

For each return, test A and B separately against every vault with its correct device factor, including B after an A failure. Each accepted probe must sign a fresh random challenge and verify under the enrollment commitment. These challenges carry no payment instructions. Count early refusals, separate the number reaching the cryptographic gate, and retain the intersection of successful return dates across all five issuances. Repeating random helpers tests stability on the same recordings.

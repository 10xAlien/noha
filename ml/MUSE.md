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

## Rejection of unfamiliar recordings

The original [single-day study](metrics/muse-v1.json) verified both readings on 10 of 20 later visits. Each of five runs recorded zero of 440 wrong-person signatures among those same 12 people. A cross-study control exposed a different failure. A weak response could become a strong match after projection and unit normalization.

We tested all [102 independent Muse 2 recordings](../data/AHN.md) from 27 people against each of the 12 enrollments. In this experiment a match means recovery of an exact disposable random gate secret. The [first model](metrics/muse-v1-controls.json) allowed 85 recordings to reach the helper. It recovered 31, 30, 30, 30 and 32 wrong-person secrets in 1,224 scheduled comparisons per run. These tests used no account or signing key.

The browser now requires the [signal guard](../services/neuro/noha/muse_guard.py) before the original agreement and signing checks. Its [second manifest](models/muse-v2.json) binds both versions. We developed this addition after seeing the first study and the aggregate external failure. All tasks for one external person stay together. Sorting participant numbers by the hash rule in the manifest selected nine people for development. We reserved individual results for the remaining 18 during this revision. The same HEROIC dates were used again for comparison.

- **Reconstruction error.** Before clipping the 576 standardized coordinates, project them onto the span of all 24 development recordings. Require the root mean square of the unexplained component to be at most 1.05. The highest first-visit development value was 1.049.
- **Response magnitude.** Require a norm of at least 0.40 after the shared projection and before adding the residual or normalizing. In development, withholding one person at a time exposed strong directional matches even with a projection norm below 0.40. The correction rejects weak directions and leaves the helper threshold unchanged.

### Results with the guard

| Test | Verified | Rejected before key recovery | Reached key recovery |
| --- | ---: | ---: | ---: |
| [Owners, single-day enrollment](metrics/muse.json) | 16–17/40 | 19 | 21 |
| [Other enrolled wearers](metrics/muse.json) | 0/440 | 209 | 231 |
| [Omit each wearer from the fit and gallery](metrics/muse-unseen.json) | 0/440 | 407 | 33 |
| [External development, 9 people](metrics/muse-controls.json) | 0/432 | 432 | 0 |
| [External confirmation, 18 people](metrics/muse-controls.json) | 0/792 | 792 | 0 |

Each row gives the counts per run. The same outcomes held across five fresh credential sets. In the omission study the probe wearer contributes no rows to the model or credentials for that fold. We used the population during algorithm development. The external study tested rejection only. All external signals stopped before key recovery, and those recordings used a different acquisition protocol. The experiment cannot distinguish an unfamiliar wearer from a shift in task or signal distribution. Zero observed matches does not establish a zero population error rate.

The single-day browser profile completed both steps on **4/12 fourth visits** and **4/8 fifth visits**, seven to nine calendar days after enrollment. **Six of 12** people completed both on at least one date. Three completed both on every date available to them, including two of the eight with two return dates. These were the same successful visits across all five runs.

In the [exploratory two-day variant](metrics/muse-paired.json), the helper takes one whole visit each from visits 2 and 3. It verified 19/40 readings and both steps on 9/20 visits for six people. There were zero other-person signatures per 440 comparisons. The [earlier unguarded variant](metrics/muse-v1-paired.json) completed 11 visits. Enrollment on one day remains the browser path.

## Commands

| Command | Purpose |
| --- | --- |
| `NOHA_MUSE=1 make demo` | Open the local public Muse replay with the guard enabled |
| `make test-muse` | Verify setup, refusal, two payments and a restored signer in Chromium |
| `make eval-muse-wallet` | [Exercise all available dates through the wallet](../docs/MUSE_TRANSACTIONS.md) |
| `make eval-muse` | Verify both individual readings for all wearers, including after an unlock refusal |
| `make eval-muse-paired` | Repeat with two enrollment dates |
| `make eval-muse-unseen` | Refit 12 times, omitting the probe wearer on each fold |
| `.venv/bin/python -m data.ahn --download` then `make eval-muse-controls` | Repeat the independent negative controls |
| `PYTHONPATH=services/neuro:. .venv/bin/python -m ml.eval.muse --original` | Reproduce the first profile without the signal guard. Add `--paired` for the earlier two-day study |
| `PYTHONPATH=services/neuro:. .venv/bin/python -m ml.eval.muse_controls --original` | Reproduce the historical failure. A recovered wrong-person secret returns a failing exit status |

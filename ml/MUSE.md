# Recognizing returning Muse 2 wearers

This offline study tests a specific question. Can the same 12 people who supplied public development recordings unlock and sign on later dates? It uses [HEROIC](https://doi.org/10.5281/zenodo.11493897), recorded with a Muse 2 in the [home study by Sugden et al.](https://doi.org/10.1186/s12859-024-05865-9). The [acquisition notes](../data/MUSE.md) document exclusions, units and the 256 Hz signal checks. The original [laboratory model transfer](INDEPENDENT.md#heroic-muse-2) used shorter resting recordings and accepted other people. It remains a separate experiment.

## Current browser profile

The default paired replay uses **v3.1**. The paired model fits visits 2 and 3. The credential uses two separate sets of clean EEG from visit 2. In five fresh credential sets, the same **8 of 12 wearers** unlocked and signed on **11 of 20 later dates**. Five completed every available date. Of the eight people with two later dates, three completed both. The longer evidence requirement retained the same count of successful wearers as v3 and reduced the successful dates from 12 to 11.

The [v4.2 one-date profile](MUSE_V4_2.md) fits and enrolls on Visit 2 alone. Use `make muse-local` for the offline browser flow. Previously issued credentials keep their original profile.

Each v3.1 return reading needs **36 clean four-second epochs**. The [encoder](../services/neuro/noha/muse_v3_1.py) runs the full paired-date checks, then splits the reading into three disjoint blocks in recording order. Each block generates its own ridge response. To vote for the whole reading, a block must have a positive projection onto the whole direction, with at least four times the average residual energy per remaining axis. Two blocks must agree. This score tests consistency over time. The sealed 1.80 cutoff and vault signature verify the credential separately.

The [benchmark](eval/muse_v3_1.py) includes all available returns, including readings below the new length requirement. Each enrollment has its own device key. It tests A and B independently against all credentials and restores each vault before visit 5. The omission test refits the reference model without the probe wearer. The external controls use the 102 Ahn recordings. For each recording longer than 12, 24, 32, 36 or 48 clean epochs, the study also challenges the first, middle and last windows at that length. Overlapping windows count as separate stress tests. They provide no additional independent people.

### Measured results for v3.1

All 12 enrolled. Across the [five credential sets](metrics/muse-v3.1.json), 22 of 40 owner readings produced verified ML-DSA signatures per run. Seventeen stopped at the signal checks and one failed key recovery. Six of 12 wearers completed both steps on visit 4, and five of eight did so after restoration on visit 5. Run `make eval-muse-v3-1` with both public archives available to generate `ml/metrics/muse-v3.1.local.json`.

| Wrong-person signatures per run | Full readings | 12 epochs | 24 epochs | 32 epochs | 36 epochs | 48 epochs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Other enrolled wearers | 0/440 | 0/1,144 | 0/924 | 0/924 | 0/924 | 0/825 |
| Refit without the probe wearer | 0/440 | 0/1,144 | 0/924 | 0/924 | 0/924 | 0/825 |
| External recordings | 0/1,224 | 0/3,564 | 0/3,420 | — | — | — |

All windows under 36 epochs stopped before recovery. All external recordings fell below that minimum, so this external result measures the length rule. Of the 159 longer owner excerpts, 52/84 verified at 36 epochs and 56/75 verified at 48 epochs. Six longer omitted-person excerpts reached the vault. All six failed on all 11 remaining credentials in each set. Across all groups, the 16,466 additional wrong-person comparisons include early refusals.

The [manifest](models/muse-v3.1.json) records the model, test code and inputs. The benchmark reuses a known population. The shifted-window failures described below informed model selection. The results measure observed performance on these recordings. They do not establish a zero population false-acceptance rate.

An additional calibration experiment included the earlier lab visit in the reference direction when a complete pair was available. It improved a development comparison but produced strong wrong-person similarities on later dates. The released profiles exclude this variant. All model studies use random challenges with no payment or ledger instruction.

## Historical paired profile v3

All 12 people enrolled with two nonoverlapping readings from **visit 2 alone**. In [five fresh credential sets](metrics/muse-v3.json), the same **8 of 12** unlocked and signed on at least one later date, seven to nine days after enrollment. Six succeeded on every date available to them. Four of the eight with two return dates succeeded on both. The [wallet journal](../docs/MUSE_TRANSACTIONS.md) records 12 verified payments and eight refused unlocks, including results after backup restoration. Participant 5 completed both dates in Chrome.

| Measure per credential set | [V2](metrics/muse.json) | [V3](metrics/muse-v3.json) |
| --- | ---: | ---: |
| Enrolled on one date | 12/12 | 12/12 |
| People completing both steps at least once | 6/12 | 8/12 |
| Successful on every available date | 3/12 | 6/12 |
| Successful on both dates where two exist | 2/8 | 4/8 |
| Visit 4, unlock A and sign B | 4/12 | 7/12 |
| Visit 5 after restore, unlock A and sign B | 4/8 | 5/8 |
| All successful return dates | 8/20 | 12/20 |
| Individual owner signatures | 16–17/40 | 24/40 |
| Owner readings refused before key recovery | 19/40 | 15/40 |
| Other enrolled wearers signing | 0/440 | 0/440 |

A direct comparison of five fresh issuances per profile retained all eight previously successful visits and added four. All six previously successful people remained in the group.

### What changed

The [v3 manifest](models/muse-v3.json) binds the [encoder](../services/neuro/noha/muse_consensus.py), [acquisition rule](../data/MUSE.md#selecting-complete-readings-for-muse-v3), helper and reference inputs. The model keeps the original seven spectral views. A and B of the return visit each go through every check separately.

1. **More usable signal.** Keep the original fixed readings when both have at least 12 clean four-second windows. When either is short, select a new pair before encoding, moving half a second after a failed signal check. The new grid recovered enough signal for one more visit. Both grids use the same four-channel quality checks.
2. **Repeatability.** Split each of the 24 development recordings into two nearly equal halves. Downweight coefficients that differ between halves. For each standardized coordinate with mean squared difference D, multiply the previous weight by `1 / sqrt(1 + D/2)`.
3. **Signal consistency.** Measure the unexplained RMS of the standardized signal outside the development span. Divide by `sqrt(0.4 + 32/n)` for n clean epochs, accounting for the higher sampling variance of short records. Require at most 1.05 and retain the 0.40 minimum cosine between responses on the two development days.
4. **Spectral agreement.** Split the first two retained cosine coefficients of each view from the other ten. Fit separate ridge projections of these broad and fine spectral patterns onto paired development signals. Require the broad response to have at least 0.40 support on each day. The full projection’s alignment with the input, plus half the cosine between the broad and fine responses, minus 0.8 times the normalized error, must reach 0.10.
5. **Key recovery.** Using normalized paired directions U and full signal x, form `r = x Uᵀ (U Uᵀ + 0.1 I)^−1.4`. Return the unit vector along `(r × abs(r)) U + 0.07 x`, with elementwise multiplication. This reduces the influence of small coefficients without choosing an identity. The helper enforces a sealed threshold of 1.70 before BCH recovery, authenticated decryption and ML-DSA signing.

The public reference directions stay in memory. The encoder receives EEG only. The vault supplies its authenticated cutoff to select exactly one model. Existing v2 credentials retain their original 1.55 cutoff, encoder and acquisition method after restore or reissue.

### Evidence and scope

| V3 wrong-person study | Verified per run | Reached key recovery | Refused earlier |
| --- | ---: | ---: | ---: |
| [Other enrolled wearers](metrics/muse-v3.json) | 0/440 | 275 | 165 |
| [Refit without each returning wearer](metrics/muse-v3-unseen.json) | 0/440 | 11 | 429 |
| [External development group, 9 people](metrics/muse-v3-controls.json) | 0/432 | 0 | 432 |
| [External comparison group, 18 people](metrics/muse-v3-controls.json) | 0/792 | 0 | 792 |

Every eligible comparison uses the correct device key for the challenged vault. In the omission test, each fold removes the returning person from both the model and the vaults. The external test verifies a positive challenge for every newly issued credential. All 102 external recordings stopped before key recovery, including three with insufficient clean EEG. The other study used a different acquisition protocol, so rejection can reflect both the wearer and the recording conditions.

**This is a repeated benchmark of known wearers.** Like v2, the shared fit uses visits 2 and 3 from all 12 people. The credential itself uses visit 2. We compared candidates on previously measured return visits, including the effect of short recordings. The reported visits contributed to model selection. Five random issuances measure stability on the same EEG. They provide no additional independent people. Zero observed wrong-person signatures does not establish a zero population error rate. Returning-owner performance on a new population remains unmeasured.

### Does one day also suffice to calibrate the model?

The v3 model uses two distinct calibration dates per wearer. A separate experiment replaced the target wearer's development pair with A and B of visit 2. The other 11 people retained their original pairs. Each of 12 folds built only the target vault and challenged it with every reading from visits 4 and 5. The cutoff and all other settings remained fixed.

| Five fresh issuances on the same recordings | Paired calibration | One target date for calibration |
| --- | ---: | ---: |
| Owner signatures per run | 24/40 | 12–14/40 |
| Other signatures per run | 0/440 | **1/440** |
| Return dates passing both steps in every run | 12/20 | 6/20 |
| People passing both steps at least once on the same date across runs | 8/12 | 3/12 |

Two readings from one date cannot replace the second calibration date in this model. The browser never uses that variant. This test issued only offline challenges and made no transactions.

<details>
<summary>Reproduce the calibration comparison with the pinned public archive</summary>

Run the following from the repository root. A match by another person is a measured failure of the experimental variant. The helper is never used for a payment.

```sh
PYTHONPATH=services/neuro:. OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python - <<'PYTHON'
from data import heroic
from ml.eval.muse import PEOPLE, RETURNS, RUNS, Version, issue, probe, totals
from ml.eval.recovery import recover_probe
from noha.muse_consensus import ConsensusMuse
import numpy as np

v = Version.CONSENSUS
v.check()
roster = {(d, p) for p in PEOPLE for d in RETURNS if len(heroic.days(p)) >= d}
returns = {k: v.load(k[1], k[0]) for k in roster}
passed = [set() for _ in range(RUNS)]
owner = [0] * RUNS
other = [0] * RUNS
for target in PEOPLE:
    reads = v.load(target, 2)
    pairs = [(np.concatenate(v.load(p, 2)), np.concatenate(v.load(p, 3)))
             for p in PEOPLE if p != target]
    model = ConsensusMuse.fit(pairs + [reads])
    sessions = model.enroll(reads)
    original = [issue(v, sessions) for _ in range(RUNS)]
    restored = [row.restore() for row in original]
    for (day, person), pair in returns.items():
        samples = [probe(model, x) for x in pair]
        for run, row in enumerate(restored if day == 5 else original):
            hits = [x is not None and recover_probe(row.reopen(), row.device, x)
                    for x in samples]
            if target == person:
                owner[run] += sum(hits)
                if all(hits):
                    passed[run].add((day, person))
            else:
                other[run] += sum(hits)
print(owner, other, totals(set.intersection(*passed), roster))
PYTHON
```

</details>

### Minimum-length check

The [original short-reading study](metrics/muse-v3-short.json) takes the first and last 12 clean epochs of each reading longer than 12. Each excerpt contains 48 seconds of EEG. Of 70 owner excerpts, 24 reached recovery and 19 verified. Wrong-person signatures were 0/770 among enrolled wearers and 0/2,376 on 198 external excerpts. Three external excerpts reached recovery.

**The v3 edge result did not hold for other windows.** One further set of offline challenges verified wrong-person signatures on 2/1,188 centered 12-epoch external comparisons, 2/2,280 first or last 24-epoch comparisons and 1/1,140 centered 24-epoch comparisons. These signatures used throwaway challenges. No payments were authorized. The replay interface selects complete public readings. The expanded study is why newly issued v3.1 credentials require longer evidence and agreement across independent blocks. The original v3 credentials retain their historical acceptance rule.

<details>
<summary>Reproduce the historical v3 external window stress test</summary>

Run from the repository root with both public archives available. The helper uses fresh randomness.

```sh
PYTHONPATH=services/neuro:. OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python - <<'PYTHON'
from collections import Counter
from data import ahn
from ml.eval.muse import PEOPLE, Version, issue, probe, recover_probe

v = Version.CONSENSUS
model = v.checked_model()
vaults = [issue(v, model.enroll(v.load(i, 2))) for i in PEOPLE]
attempts, verified = Counter(), Counter()
for person, task in ahn.catalog():
    x = ahn.load(person, task)
    for n in (12, 24):
        extra = len(x) - n
        if extra <= 0:
            continue
        for start in dict.fromkeys((0, extra, extra // 2)):
            key = (n, "edge" if start in (0, extra) else "center")
            attempts[key] += len(vaults)
            sample = probe(model, x[start : start + n])
            if sample is not None:
                verified[key] += sum(recover_probe(row.reopen(), row.device, sample) for row in vaults)
print(verified, attempts)
PYTHON
```

</details>

## Original protocol and earlier models

The [manifest](models/muse-v1.json) pins the archive, signal loader, [encoder](../services/neuro/noha/muse.py), helper, thresholds and dates. The [evaluation](eval/muse.py) checks this manifest before loading EEG.

| Visit | Role |
| --- | --- |
| 1 | Lab development check, including cross-person helper strengths. One recording has no usable four-channel epochs. |
| 2 | First home visit. Issue a credential using two disjoint sets of four-second windows from this visit alone. |
| 2 and 3 | Fit the population model on paired home visits from all 12 people. |
| 4 | Evaluate all 12 on a later date. The previous transfer experiment also evaluated this visit. |
| 5 | Evaluate all eight available fifth visits after restoring every vault to a fresh device key. These dates were unused in the earlier model studies. |

Each set spans the full recording, including task changes. A contains alternating windows beginning with the first, B contains the other windows. All four channels must pass in at least 12 windows per set. A and B share no samples. They come from one visit and can share environmental, contact and physiologic effects. These are replay readings, with no live-presence or response-time measurement.

### Original spectral model

1. Detrend each four-second window separately. Estimate a complex cross-spectrum in 38 one-Hz bins from 2 to below 40 Hz using seven Slepian tapers. Keep the native Fpz reference.
2. Summarize seven views of the four electrodes. Use real log-covariance, its 15–39 Hz slice, partial and ordinary coherence, imaginary log-covariance, the shape of its real diagonal and the power of pairwise electrode differences. Trim 15% of each tail per coordinate across windows and keep 12 cosine-transform components per view. Drop the first two components for the diagonal shape.
3. Standardize with the pooled development mean and scale. Clip to three standard deviations, apply a tenth-power scale correction and normalize each view. The 15–39 Hz view receives twice the squared weight. The result has 576 continuous coordinates.
4. For the two development visits let A and B be the matrices of normalized whole-visit vectors, paired by participant. Whiten the span of normalized sums with ridge 0.1. Retain a 0.1 residual of the original vector. Fit once in memory using the shared population matrices. No person identifier, visit number, device identifier, task cue or timestamp enters a feature.
5. For a probe x, require cosine agreement of at least 0.40 between Ax and Bx. Compute it with the three aggregate second moments. This check rejects a signal that gives inconsistent responses across the two training days. The check receives no claimed identity and supplies no signing key.
6. Require the sealed correlation threshold of 1.55, then BCH recovery and authenticated decryption. The largest observed other-person strength in five development helper draws was 1.388. The chosen threshold leaves an additional margin. No threshold adjustment or alternate encoder runs on a refusal.

Only the encrypted biometric helper is persisted in the vault alongside the protected signing material. The shared model uses the same participants as the evaluation, including visit 3. Enrollment uses one recording after that model is fitted. Testing on later dates measures this closed cohort. It cannot establish accuracy for unseen people, new headsets or live captures.

### Reproducing the signature tests

Run `make setup` then `make eval-muse`. The first run retrieves the [verified public archive](../data/HEROIC.md#run). The v3 report goes to `ml/metrics/muse-v3.local.json`. Add `--previous` to the Python module commands for v2. It contains aggregate counts only. Each run issues 12 independent secrets, helpers and signers before reading the evaluation EEG.

For each return, test A and B separately against every vault with its correct device factor, including B after an A failure. Each accepted probe must sign a fresh random challenge and verify under the enrollment commitment. These challenges carry no payment instructions. Count early refusals, separate the number reaching the cryptographic gate, and retain the intersection of successful return dates across all five issuances. Repeating random helpers tests stability on the same recordings.

## Rejection of unfamiliar recordings

The original [single-day study](metrics/muse-v1.json) verified both readings on 10 of 20 later visits. Each of five runs recorded zero of 440 wrong-person signatures among those same 12 people. A cross-study control exposed a different failure. A weak response could become a strong match after projection and unit normalization.

We tested all [102 independent Muse 2 recordings](../data/AHN.md) from 27 people against each of the 12 enrollments. In this experiment a match means recovery of an exact disposable random gate secret. The [first model](metrics/muse-v1-controls.json) allowed 85 recordings to reach the helper. It recovered 31, 30, 30, 30 and 32 wrong-person secrets in 1,224 scheduled comparisons per run. These tests used no account or signing key.

V2 added the [signal guard](../services/neuro/noha/muse_guard.py) before the original agreement and signing checks. Its [second manifest](models/muse-v2.json) binds both versions. We developed this addition after seeing the first study and the aggregate external failure. All tasks for one external person stay together. Sorting participant numbers by the hash rule in the manifest selected nine people for development. We reserved individual results for the remaining 18 during this revision. The same HEROIC dates were used again for comparison.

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

The v2 browser profile completed both steps on **4/12 fourth visits** and **4/8 fifth visits**, seven to nine calendar days after enrollment. **Six of 12** people completed both on at least one date. Three completed both on every date available to them, including two of the eight with two return dates. These were the same successful visits across all five runs.

In the [exploratory two-day variant](metrics/muse-paired.json), the helper takes one whole visit each from visits 2 and 3. It verified 19/40 readings and both steps on 9/20 visits for six people. There were zero other-person signatures per 440 comparisons. The [earlier unguarded variant](metrics/muse-v1-paired.json) completed 11 visits. Enrollment on one day remains the browser path.

## Commands

| Command | Purpose |
| --- | --- |
| `NOHA_MUSE=1 make demo-native` | Open the public Muse replay with v3.1 for new enrollments |
| `make eval-muse-v3-1` | Verify the current paired model, omission folds and shifted-window controls |
| `make eval-muse-v4`, `make eval-muse-v4-1` | Verify one-date models and their control sets |
| `make test-muse` | Verify setup, refusal, two payments and a restored signer in Chromium |
| `make eval-muse-wallet` | [Exercise all available dates through the wallet](../docs/MUSE_TRANSACTIONS.md) |
| `make eval-muse` | Reproduce the original v3 full-reading study |
| `PYTHONPATH=services/neuro:. .venv/bin/python -m ml.eval.muse_short` | Test minimum-length excerpts after downloading both archives |
| `PYTHONPATH=services/neuro:. .venv/bin/python -m ml.eval.muse --previous` | Reproduce v2. The same flag applies to `muse_controls` and `muse_unseen` |
| `make eval-muse-paired` | Repeat the v2 study with two enrollment dates |
| `make eval-muse-unseen` | Refit 12 times, omitting the probe wearer on each fold |
| `.venv/bin/python -m data.ahn --download` then `make eval-muse-controls` | Repeat the independent negative controls |
| `PYTHONPATH=services/neuro:. .venv/bin/python -m ml.eval.muse --original` | Reproduce the first profile without the signal guard. Add `--paired` for the earlier two-day study |
| `PYTHONPATH=services/neuro:. .venv/bin/python -m ml.eval.muse_controls --original` | Reproduce the historical failure. A recovered wrong-person secret returns a failing exit status |

# Cross-day EEG verification at two independent sites

In a second, disjoint group of 24 people, [longer enrollment](#longer-enrollment-on-a-new-group) verified both return readings for **18/24 with Extended** and **14/24 with Weighted**. Both observed **0/1,104 other-person signatures per issuance**.

The [Dortmund lab-cap study](metrics/dortmund.json) verified **33–37 of 46 owner attempts** and **0 of 1,058 other-person attempts** per issuance. Between 14 and 16 of 23 enrolled owners verified on both return readings, several years after enrollment.

**Transfer to the HEROIC Muse 2 recordings failed.** The [wearable study](metrics/heroic.json) verified only **4–5 of 21 owner attempts** per issuance. Other people produced **2–3 valid signatures in 231 attempts**. None of the seven enrolled owners verified on every return day. The [headband replay](MUSE.md) uses a dedicated model and reports the independent negative controls separately.

## What each study measures

The [independent evaluator](eval/independent.py) uses the shorter [Margin encoder](MARGIN.md) with a threshold chosen on Dortmund development data. We kept that threshold for the separate wearable study. The [public replay default](eval/extended.py) uses longer enrollment and a different threshold. A [separate evaluator](eval/reserved.py) tests both longer profiles on a further 24 people at the fixed external cutoff.

| Protocol | Enrollment per person | Return recordings | Helper cutoff |
| --- | --- | --- | ---: |
| [Weighted, OpenNeuro ds004148](metrics/weighted.json) | Two sessions on day one, **120 seconds per eye condition in each** | Five readings from one visit about a month later | 0.86 |
| [Extended and Weighted, reserved Dortmund group](../data/DORTMUND.md#reserved-cohort-for-longer-enrollment) | Two sessions, 120 seconds per eye condition in each | Two readings at the second visit | 1.35 |
| [Margin, Dortmund](../data/DORTMUND.md) | Two recordings on day one, 60 seconds per condition in each | Before and after tasks at one later visit | 1.35 |
| [Margin, HEROIC](../data/HEROIC.md) | One first-day recording split into two disjoint sets of usable intervals | One recording on each of three later dates | 1.35 |

All protocols use AF7, AF8, TP9 and TP10 in volts at 160 Hz. A return reading pairs up to 60 seconds with eyes open and 60 seconds with eyes closed. The [Extended encoder](../services/neuro/noha/extended.py) trims extreme values during enrollment and uses Margin for each return. The shorter Dortmund and HEROIC studies use Margin throughout. The [Weighted model](WEIGHTED.md) adjusts pooling separately within each enrollment and probe. The 14 feature weights and shared projections were fitted on participants 01–32 of ds004148. Each study issues credentials to its own participants.

The [local file importer](../docs/RECORDINGS.md#use-two-of-your-own-visits) uses the Dortmund cutoff with either two 60-second or two 120-second first-day readings per condition. The HEROIC study instead splits a single shorter recording. Transfer to a new headset, recording procedure or reference requires its own measurements.

## Selection and calibration

**Dortmund.** The [OpenNeuro ds005385 v1.0.3 protocol](../data/DORTMUND.md#frozen-selection) identifies 208 participants with two visits among 608 participants. Excluding 35 with late trigger flags left 173. Sorting the public labels by SHA-256 fixed the first 16 for development and the next 24 for validation before signal analysis. Calendar years differed by four to six across the 40 selected people. The reader keeps the FCz reference and uses seconds 60 through 120, excluding the endpoint, of every recording.

**Threshold selection.** In the [development diagnostic](eval/site_calibration.py) we used both first-visit recordings and both return readings of the 16 Dortmund development participants. For each of five draws, we generated a fresh [projection helper](../services/neuro/noha/vault/drift.py) for every eligible enrollment using an all-zero BCH word. This preserves the maximum correlation because the codeword permutes the candidate symbols. Each usable later reading was compared with every available helper. The diagnostic used Margin weights rounded to eight decimal places and skipped missing values. It measured helper strengths before decoding or signing.

| Cumulative draws | Owner 30th percentile | Owner median | Other-person 99th percentile | Other-person maximum |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1.340 | 1.461 | 1.114 | 1.183 |
| 2 | 1.338 | 1.459 | 1.117 | 1.190 |
| 3 | 1.336 | 1.456 | 1.120 | 1.203 |
| 4 | 1.337 | 1.452 | 1.121 | 1.203 |
| 5 | 1.338 | 1.461 | 1.121 | 1.203 |

We chose **1.35** above the observed other-person maximum of 1.203. This choice also excludes some genuine readings. The threshold is a minimum helper strength, which can exceed one. The evaluator uses the [full-precision weights](../services/neuro/noha/margin.py) and the same fixed cutoff for every credential at both sites. Neither validation group contributed to that choice.

**HEROIC.** The [archive audit](../data/HEROIC.md#chronology-and-duplicate-checks) excluded two of 14 participant folders because they contained duplicate sessions. All 12 remaining people had at least four distinct recording dates. We used the first four visits in timestamp order. The first took place in a lab and the others at home. The three return visits fell 1–11, 3–14 and 9–18 calendar days after enrollment. The Muse 2 used an Fpz reference. This transfer changed the device, reference, setting and available enrollment duration together.

## How a signature counts

1. For each condition and channel, subtract the mean within each four-second interval. Keep an interval only if all four channels pass the [signal checks](../services/neuro/noha/matching.py) in both conditions. Require at least ten complete paired intervals per recording. For HEROIC enrollment, split the retained intervals in time order **after** this check. The second half gets any extra interval.
2. Issue three independent sets of credentials with fresh device keys, signers and random projections. Finish every enrollment for a site before loading its return readings into the evaluator.
3. Test every return reading against every enrolled credential. Supply the correct device key even on other-person attempts. Each usable comparison gets a [fresh random challenge](eval/recovery.py). A success requires passing the sealed cutoff, recovering the BCH secret, opening the encrypted signer, matching the original public-key commitment and verifying an ML-DSA-44 signature.
4. Before the final reading, [restore the credential](eval/sealed.py) from an ML-KEM backup under a new device key. Confirm the public commitment is unchanged. Each comparison gets one attempt. Prior results never update the credential.

The JSON field `by_minute` uses slot labels. Dortmund slots 4 and 5 mean pre-task and post-task at the second visit. HEROIC slots 3, 4 and 5 mean the second, third and fourth recording dates. Slot 5 always follows restore. Every comparison signs a local challenge or fails. The study submits no ledger transactions.

## Recorded outcomes

### Dortmund lab cap

One of the 24 validation participants could not enroll. All 24 supplied usable return recordings. Each issuance therefore includes 23 × 2 owner attempts and 23 × 23 × 2 other-person attempts.

| Issuance | Before tasks / 23 | After tasks and restore / 23 | Owner / 46 | Both readings / 23 | Other person / 1,058 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 21 | 16 | 37 | 16 | 0 |
| 2 | 17 | 16 | 33 | 14 | 0 |
| 3 | 20 | 16 | 36 | 16 | 0 |

Including the two scheduled readings for the participant who could not enroll gives **37, 33 and 36 owner signatures out of 48**. Zero observed other-person signatures in this group cannot establish a zero false-acceptance probability.

### Longer enrollment on a new group

The [reserved study](../data/DORTMUND.md#reserved-cohort-for-longer-enrollment) selected people 41–64 from the same ordering. No one in this group contributed to training, calibration or the shorter Dortmund trial. We fixed Extended as the primary model and the 1.35 cutoff before collecting their recordings. We added Weighted as a secondary comparison during collection, before scoring any recordings from this group. Both used the same 24 people, enrollment data, time windows and criteria. We retained both results. We chose Extended for long imports after seeing the comparison.

The enrollment sessions used seconds 60–180 per condition. Each needed 20 of 30 aligned clean intervals. Both return readings used seconds 60–120 and needed 10 of 15. Recording years differ by five for 23 participants and by six for one. The different people in the shorter trial prevent a direct estimate of the effect of enrollment duration.

| Model | Issuance | Enrolled | Pre / 24 | Post after restore / 24 | Owner / 48 | Both / 24 | Other / 1,104 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Extended](metrics/reserved.json) | 1 | 24 | 19 | 18 | 37 | 18 | 0 |
| Extended | 2 | 24 | 19 | 19 | 38 | 18 | 0 |
| Extended | 3 | 24 | 19 | 19 | 38 | 18 | 0 |
| [Weighted](metrics/reserved-weighted.json) | 1 | 24 | 18 | 16 | 34 | 14 | 0 |
| Weighted | 2 | 24 | 18 | 16 | 34 | 14 | 0 |
| Weighted | 3 | 24 | 18 | 15 | 33 | 14 | 0 |

Two owner and 46 other-person attempts per issuance had insufficient signal, leaving 46 and 1,058 usable attempts respectively. The [separate API trial](../docs/IMPORTED_TRIAL.md) ran Extended with fresh keys on the same 24 people. It restored each credential before the first return reading, then required a successful unlock before requesting a payment signature. It recorded 18 verified payments.

### HEROIC Muse 2

Five of 12 participants could not enroll. All 12 supplied return recordings. Each issuance includes 7 × 3 owner attempts and 7 × 11 × 3 other-person attempts. Six owner attempts and 57 other-person attempts lacked usable readings and count as failures.

| Issuance | Second date / 7 | Third date / 7 | Fourth date after restore / 7 | Owner / 21 | Final two dates / 7 | Other person / 231 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2 | 1 | 1 | 4 | 1 | 3 |
| 2 | 2 | 1 | 1 | 4 | 0 | 2 |
| 3 | 2 | 2 | 1 | 5 | 1 | 3 |

Including all scheduled return dates gives **4, 4 and 5 owner signatures out of 36**. Even restricting the counts to usable readings gives only 4–5 successes out of 15 for owners and 2–3 successes out of 174 for other people. The [subsequent signal analysis](../data/HEROIC.md#signal-mismatch-after-the-blind-transfer-test) examines missing intervals, drift and reference differences separately.

**Reference electrode follow-up.** We also refit the projections after subtracting Fpz from the four training channels, keeping the same feature weights. This diagnostic reused the home recordings. At a separate cap-derived cutoff of 1.15, [three follow-up runs](metrics/heroic-fpz.json) verified 9/21 owner attempts and 13–14/231 other-person attempts. At 1.35 they verified 1–2/21 and 2/231 respectively. Neither setting qualified for the browser.

The three issuances reuse the same people and recordings. They measure sensitivity to random credential generation. Combining them would overstate the number of independent people or visits. These are offline replay measurements. They do not test live presence.

## Reproduce

Run from the repository root after `make setup`. The [Dortmund audit](../data/DORTMUND.md#reproduce) checks the roster, years and event metadata. Preparing the complete Dortmund cache takes about 2.50 GB of transfer and stores about 49 MB. The [HEROIC archive](../data/HEROIC.md#run) takes about 86 MB. Both caches stay local.

```sh
.venv/bin/python -m data.dortmund --audit
.venv/bin/python -m data.dortmund
.venv/bin/python -m data.heroic
PYTHONPATH=services/neuro:. .venv/bin/python -m ml.eval.site_calibration
make eval-dortmund
make eval-reserved
make eval-imported
make eval-heroic
.venv/bin/python -m pytest -q data/test_dortmund.py data/test_heroic.py ml/eval/test_independent.py
```

The reserved group needs another 2.25 GB of transfer on a cold cache. Its two outputs are `ml/metrics/reserved.local.json` and `ml/metrics/reserved-weighted.local.json`. The shorter evaluations write aggregate counts to `ml/metrics/dortmund.local.json` and `ml/metrics/heroic.local.json`. They use the fixed cutoff and new credentials, so counts can vary. The following hashes identify the evaluator, encoder and readers recorded before validation. They identify source versions without supplying a trusted timestamp.

```sh
shasum -a 256 -c <<'SHA256'
af406ecb6a5113bf78f7683304a35efc91551678f17070c927afc0ea207b0799  ml/eval/independent.py
d4d5a9417ce21772e767d007a06ac0b62b16b1517e5747df43348c8bf2db337b  services/neuro/noha/margin.py
8f928997a6852fe65b039acf46e0c0c9587e45378672db6193cd129918e745ff  data/dortmund.py
837ceca5f9e44acb3ff74515b2df8528aba3ef103be4a3e9eb3d082f0bc3a62a  data/heroic.py
SHA256
```

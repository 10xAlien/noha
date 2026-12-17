# One-date authentication on independent recordings

The v4.1 model increased two-step success from **0 to 3 of 16** in the month-apart study. In the Dortmund study, it decreased from **11 to 10 of 24**. Both studies used lab caps. The independent Muse 2 study covers repeated recordings within a single day.

The [original v4](metrics/muse-v4-independent.json) and [v4.1](metrics/muse-v4.1-independent.json) reports include each run. Early refusals count attempts stopped by the signal checks before key recovery. Signature and refusal counts are per run. An incorrect signature means that a reading from another person unlocked the signer and verified a challenge.

| Dataset | Version | Enrolled | Both steps all runs | Owner signatures | Owner attempts refused early | Incorrect signatures | Other-person attempts refused early |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Month-apart cap | v4 | 16/16 | 0/16 | 5/32 | 25 | 0/480 | 375 |
| Month-apart cap | v4.1 | 16/16 | 3/16 | 12/32 | 19 | 0/480 | 285 |
| Dortmund cap | v4 | 24/24 | 11/24 | 26–27/48 | 16 | 0/1104 | 368 |
| Dortmund cap | v4.1 | 24/24 | 10/24 | 24/48 | 24 | 0/1104 | 552 |
| Ahn Muse 2, same day | v4 | 14/15 | 2/15 | 11/28 | 15 | 0/392 | 223 |
| Ahn Muse 2, same day | v4.1 | 14/15 | 0/15 | 8/28 | 20 | 0/392 | 288 |

With v4.1, **195** other-person attempts reached key recovery in the month-apart cohort, **552** in Dortmund and **104** in Ahn. None signed. These are observed results on a limited group of participants.

Each Ahn reading contains at most 28 epochs and can fall below the 24 clean epochs needed for a challenge. One person could not enroll. No wearer completed both steps with v4.1 in all five credential sets. To establish independent cross-day Muse recognition, a second wearable cohort needs recordings collected on different dates.

## Study design

The [offline evaluator](eval/muse_independent.py) measures the one-date authentication algorithm on three datasets outside the [HEROIC development cohort](MUSE_V4_1.md). These datasets have appeared in earlier Noha research. The new analyses keep the same encoder settings and credential cutoff for every site within a model version. Each site supplies its own day-one enrollment data for fitting, exactly as in the HEROIC replay. This measures the method's transfer to a new cohort after local enrollment. It does not measure a fixed HEROIC model on unseen identities.

- [OpenNeuro ds004148](../data/README.md#additional-minutes-for-cross-day-authentication) supplies 16 lab-cap participants numbered 45–60. Sessions 1 and 2 occurred on the same first day, each with two minutes of eyes-open and two minutes of eyes-closed rest. Session 3 took place about a month later. Minutes 1–2 of both eye conditions supply the first challenge. Minutes 4–5 supply the second challenge. The third minute is unused. The reader subtracts Fpz from each channel before resampling from 500 Hz.
- [Dortmund ds005385](../data/DORTMUND.md#reserved-cohort-for-longer-enrollment) supplies 24 lab-cap participants from positions 41–64 of the fixed roster. The recording years differ by five for 23 participants and six for one. The pre-task and post-task recordings from each visit supply two distinct readings. Each uses two minutes of each eye condition on enrollment and one minute of each on return. The 160 Hz cache preserves the FCz reference.
- [Ahn Muse 2](../data/AHN.md) supplies a **same-day** comparison. We exclude the nine people in the existing development split. Among the remaining 18, three lack the four distinct recordings required for this trial. All 15 complete participants have four non-overlapping EDF files on one date. The first two recordings by start time supply enrollment and the other two supply the challenges. Each recording contributes up to 28 clean four-second epochs from the resting intervals outside its task. The study provides no second-date reference for these wearers.

The cap readers use AF7, AF8, TP9 and TP10. Each minute is centered and resampled in isolation to 256 Hz. We split it into 15 four-second epochs and apply the same [four-channel checks](../data/muse.py) as the native Muse recordings. The cap tests preserve the enrollment and return boundaries. They do not reproduce a physical Muse headset.

## What counts as success

Each of five runs issues fresh local credentials before loading any return signal. Each eligible person receives a vault with the model's fixed cutoff. Every reading faces every enrolled vault with the corresponding device key. The second reading follows a backup restore and runs even when the first fails. A success requires signature verification on a fresh random message with the original ML-DSA signer. There are no transfers, approvals of payments or ledger transactions.

The two-step result counts the same people who verified on both readings in **all five runs**. Its denominator includes enrollment refusals. Owner signature attempts count two challenges per enrolled person. Other-person attempts include probes from participants who could not enroll. Reissuing fresh credentials measures sensitivity to randomness in key recovery. The people and source signals are unchanged across runs.

## Reproduce locally

Run from a prepared workspace containing the [month-apart](../data/README.md#additional-minutes-for-cross-day-authentication), [Dortmund extended](../data/DORTMUND.md#reserved-cohort-for-longer-enrollment) and [Ahn](../data/AHN.md) caches. Missing or damaged recordings stop the run without downloading anything.

```sh
export PYTHONPATH=services/neuro:.
.venv/bin/python -m ml.eval.muse_independent --baseline
.venv/bin/python -m ml.eval.muse_independent
.venv/bin/python -m pytest -q ml/eval/test_muse_independent.py
```

The commands write aggregate reports to `ml/metrics/muse-v4-independent.local.json` and `ml/metrics/muse-v4.1-independent.local.json`. Each records the cutoff and source hashes. The evaluator exits with an error if any wrong-person signature verifies.

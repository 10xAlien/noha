# Muse v5 · Local replay and wearable validation

The public replay uses a cohort of 12 Muse 2 wearers. A separate experimental model enrolls one person at a time. The live headset uses its own [local protocol](../docs/LIVE.md). These are three different tests.

## Try a later date

With the [verified HEROIC archive](../data/HEROIC.md) cached, run `make muse-v5-local`. Open **Authentication**, choose participant **12**, check the signal and enroll with Visit 2. Unlock with **Visit 4 · A**. Choose **Sign a local payment** and approve with **Visit 4 · B**. Restore the encrypted backup from Security and repeat with Visit 5. The receipt checks the same signer after restoration. Stellar is disabled.

The [browser journal](../docs/MUSE_V5_TRANSACTIONS.md) separates simulated instructions from research challenges. To repeat a complete browser session, use `NOHA_MUSE_V5=1 NOHA_TEST_WEARER=12 make test-muse`. To try one return date, use `NOHA_MUSE_V5=1 NOHA_TEST_WEARER=8 NOHA_TEST_VISIT=4 make test-muse`.

## HEROIC development results

| Across five fresh credential sets | [v4.2](metrics/muse-v4.2.json) | [v5](metrics/muse-v5.json) |
| --- | ---: | ---: |
| Enrolled | 12/12 | 12/12 |
| At least one later date complete | 8/12 | 9/12 |
| Every available later date complete | 4/12 | 6/12 |
| Both dates complete among wearers with two | 3/8 | 4/8 |
| Complete return visits | 11/20 | 13/20 |
| Owner signatures per run | 22/40 | 26/40 |
| Wrong-wearer signatures per run | 0/440 | 0/440 |
| Omitted wearers | 0/440 | 0/440 |
| Ahn Muse 2 controls | 0/1,224 | 0/1,224 |
| Short and shifted controls | 0/7,248 | 0/7,248 |

Both checks succeeded on Visits 4 and 5 for participants 2, 5, 11 and 12. Participants 3, 6, 7 and 8 completed Visit 4. Participant 4 completed Visit 5. Participants 6 and 8 have one recorded return. Participants 1, 9 and 10 completed neither check on a return date. Ten of 40 readings had fewer than 24 clean four-second epochs. All remain in the denominator. The model learned its cohort statistics from Visit 2 alone. The team inspected later recordings during development. These results describe these specific replays.

The [cohort encoder](../services/neuro/noha/muse_v5.py) retains v4.2’s spatial and phase checks. When those checks lack support it compares the reading against both halves of each enrollment. It measures fine spectral shape, power, phase and coherence across nine bands. For wearers with repeatable enrollment spectra it tests phase at two scales and bounds the absolute spectral error. Exactly one enrollment must have support. The strongest spatial response must also lead on spectral evidence. The encoder combines the full set of continuous responses with the probe vector. Participant numbers and file names stay outside the model.

The credential authenticates a cutoff of 1.96. A and B use disjoint sources. Each successful comparison recovers an ML-DSA signature over a new challenge. The evaluation tests B even after a refused A and restores the signer before Visit 5. The [window scan](metrics/muse-v5-stress.json) also screens every contiguous clean slice of at least 24 epochs and challenges high-similarity pairs with real credentials. Overlapping windows and repeated credentials on the same EEG are correlated. Zero observed errors describes a finite test.

## Independent Muse S recordings

[UNIVERSE](https://zenodo.org/records/10371068) by Anders et al. provides the Muse S recordings under CC BY 4.0. Noha reads the first Lab1 visit and either Lab2 or the first Wild session. The [field manifest](../data/universe_wild.json) adds 22 field recordings and the additional Lab1 recording needed for that roster. The two 22-person cohorts overlap by 21 people. The date gaps are 3–16 days in the lab and 1–64 days in the field. Seventeen field visits occurred within four days. The [reader](../data/universe_wild.py) verifies each ZIP member and SHA-256, then applies the [extended protocol](WEARABLE_DATES.md). It splits clean four-second epochs in chronological order. Both dates met the signal floor for 17 of 22 field participants.

### Transfer of the v5 cohort method

The [transfer test](metrics/muse-v5-transfer.json) fits the unchanged method on each roster’s first lab recording. All thresholds stay fixed. The second recording supplies two disjoint chronological halves. The test restores the original signer before B and checks every usable probe against all issued credentials. Short readings remain refusals.

| Per run | Later lab visit | Field recording |
| --- | ---: | ---: |
| Enrolled | 20/22 | 21/22 |
| A signed | 7/22 | 6/22 |
| B signed | 2/22 | 6/22 |
| Both signed | 2/22 | 4/22 |
| Wrong-person signatures | 0/840 | 0/882 |
| Wrong-person comparisons reaching the credential | 171 | 240 |

The first three owner rows include people unable to enroll. The v5 replay uses the fixed HEROIC calibration group. Transfer fits a separate group of enrollments. Neither result establishes accuracy for a lone new wearer.

### One-person enrollment

The [one-person experiment](metrics/muse-portable.json) compares a probe only with one wearer's two enrollment readings. The vault receives a fresh vector from the current probe. Neither the comparison nor the vault uses the other participants to calibrate this enrollment. Eleven Lab2 participants with IDs above 112 stayed out of this model's development. All Wild return recordings were first scored after freezing the comparison. Earlier v4.2 research had already measured the lab cohort.

The one-person variant failed the release check and remains disabled. Of 22 people, two completed both lab checks and none completed both field checks. In each run, one wrong reading signed among 840 usable Lab2 comparisons and one among 722 field comparisons. The two errors each repeated across the five credential sets. No wrong wearer passed both steps, but a single wrong signature disqualifies a model. Restricting both sides to the 11 reserved participants gave one complete lab visit, no complete field visit, one wrong signature among 220 usable lab comparisons and none among 180 usable field comparisons.

### Requiring agreement before signing

The [follow-up](metrics/muse-quorum.json) keeps enrollment unchanged. Each return reading needs 48 clean epochs. The entire reading and its two disjoint halves must match before the vault receives a signing challenge. The stricter test saw zero wrong matches in 802 usable lab comparisons and 642 usable field comparisons, with one owner signature in the lab and none in the field. No wearer completed both steps. These recordings had already been inspected. This operating point stays disabled.

## Reproduction

Use `PYTHONPATH=services/neuro:.` for the Python modules. The only download commands are explicit. With the local caches and dependencies installed the evaluations run offline.

```sh
export PYTHONPATH=services/neuro:.
.venv/bin/python -m data.universe --download
.venv/bin/python -m data.universe_wild --download
.venv/bin/python -m data.universe_wild
.venv/bin/python -m ml.eval.muse_v5
.venv/bin/python -m ml.eval.muse_v5 --stress
.venv/bin/python -m ml.eval.muse_v5_transfer
.venv/bin/python -m ml.eval.muse_quorum
.venv/bin/python -m ml.eval.muse_portable --heroic
```

The research commands print JSON and return a failing exit status for a wrong-person signature. The one-person studies also fail for a raw wrong-wearer match even when the credential rejects it. The last command reproduces the disqualified model. The [model manifest](models/muse-v5.json) pins the public replay code and the parent protocol. No personal samples or signing material appear in the reports.

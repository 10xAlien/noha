# Does a longer reading help under the same credential rule?

This exploratory [offline comparison](eval/consensus.py) tests a fixed first reading against a longer decision combining three consecutive readings. The same enrolled credential and device factor are used for both. A single reading takes **40 seconds** of recorded signal. Consensus takes **120 seconds**. Neither result can trigger a retry, replace a credential or influence the other arm.

## Design

[Wang et al.](https://www.nature.com/articles/s41597-022-01607-9) recorded two sessions on one day and a third session approximately one month later. The study uses laboratory EEG. We reuse four positions, AF7, AF8, TP9 and TP10, from [OpenNeuro ds004148](https://doi.org/10.18112/openneuro.ds004148.v1.0.0). The [joint encoder](JOINT.md) fits only participants 01–32. The study design and cutoff were fixed using the original training and calibration partitions before running this comparison on participants 45–60. The same evaluation people and recordings have appeared in [previous experiments](CROSSDAY.md). These results are exploratory.

Each recording minute supplies 60 seconds each of eyes-open and eyes-closed rest. Split both into three non-overlapping 20-second blocks, keeping the two eye conditions aligned. Apply [signal-quality checks](../services/neuro/noha/matching.py) to each aligned four-second interval. A block needs four of five intervals usable in both conditions. Each block produces a unit embedding. The single arm always takes block one, even if later blocks would pass.

Consensus requires two or more usable block embeddings and at least ten clean four-second intervals in the minute. Compute the geometric median of the valid directions using 32 inverse-distance updates with a distance floor of 10⁻⁶, then normalize. This limits the influence of an unusual block. Two valid vectors give their normalized mean. The result enters one verification attempt. The arms share the first block. Comparisons are paired.

Use consensus independently on minute one of each day-one session and require both session vectors for enrollment. The resulting [day profile](DRIFT.md) uses four minutes of day-one signal. Finish all enrollments before loading the evaluation return probes. For each of the five non-overlapping minute pairs of session three, verify the single and consensus arms independently on the same credential. Restore through ML-KEM under a new device factor before minute five. No return data updates enrollment.

## Common cutoff

Calibration uses participants 33–44. A first-minute-only check had 99 usable different-person pairings for the short reading, below the minimum of 100. Keep the quality checks and include both available calibration minutes for both arms. Five random helper projections per owner give repeated measurements on the same 12 people. For each arm compute the lowest cutoff allowing at most 1% of usable different-person strengths, then keep the larger cutoff for both.

| Arm | Usable comparisons | Candidate cutoff | Reaching common cutoff |
| --- | ---: | ---: | ---: |
| Single | 1,045 | 0.967736 | 0 |
| Consensus | 1,155 | 1.154985 | 11 |

The frozen cutoff is **1.154985430450035**. It is more conservative for the short reading. This comparison tests a shared credential policy, so it cannot establish an advantage over a short-reading system with its own threshold. The change also combines longer signal acquisition, robustness to missing blocks and the aggregation method. It cannot isolate which change explains a difference.

## Verification and counting

For every enrolled owner, compare both arms with their own later recording and those of all other evaluation participants. Include probes even from people whose enrollment failed. Supply the target credential's correct device factor for every comparison. Each reported success requires decoding the gate, unwrapping the seed, matching the enrolled public commitment, and verifying a new ML-DSA-44 signature over a random, transaction-free digest. An unusable probe counts as a failed attempt. Failed enrollments also count in whole-cohort genuine opportunity totals.

Three independent sets of disposable credentials reuse the same recordings and cutoff. Five minutes from the same return visit are correlated. Treat neither repeated projections nor repeated minutes as new people or independent dates. This offline replay does not establish liveness, wearable performance or permission to authorize a transaction.

## Results

**The longer reading helped relative to the fixed short reading.** It produced 12–16 additional genuine signatures per run among 70 paired attempts. Two of the 16 participants failed enrollment quality checks in all runs. The [original results](metrics/consensus.json) include paired outcomes for every minute.

| Run | Single genuine / 70 | Consensus genuine / 70 | Single wrong person / 1,050 | Consensus wrong person / 1,050 | All five genuine, single / 14 | All five genuine, consensus / 14 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 33 | 49 | 1 | 0 | 3 | 7 |
| 2 | 34 | 48 | 1 | 0 | 3 | 6 |
| 3 | 36 | 48 | 1 | 0 | 3 | 6 |

| Run | Both verified | Only single verified | Only consensus verified | Neither verified | Single misses including enrollment / 80 | Consensus misses including enrollment / 80 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 32 | 1 | 17 | 20 | 47 | 31 |
| 2 | 33 | 1 | 15 | 21 | 46 | 32 |
| 3 | 34 | 2 | 14 | 20 | 44 | 32 |

Eight genuine probes were unusable in the single arm and two in the consensus arm. In each run, three of the consensus-only successes occurred when the single reading was unusable. The remaining 11–14 consensus-only successes occurred when both readings were available. The single arm also verified one or two probes that failed consensus.

Wrong-person comparisons include 104 unusable single readings and 26 unusable consensus readings. In each run, the single arm produced one wrong-person signature after the minute-five restore. Consensus rejected that attempt and every other wrong-person attempt. The absence of observed consensus errors on this small reused cohort cannot establish a zero error rate.

Including enrollment failures, consensus verified 48–49 of 80 opportunities (60.0–61.25%). The [earlier full-length joint experiment](CROSSDAY.md#reopen-with-no-enrollment-embedding) verified 49–52 of 80 with a different enrollment rule and cutoff on the same recordings. There is no evidence here of an improvement over that full-length approach. The longer reading also triples acquisition time compared with the short arm. The remaining genuine failures and observed wrong-person signatures rule out relying on this experiment for payments.

## Reproduce

From the project root with the [existing research data](../data/README.md#additional-minutes-for-cross-day-authentication) and dependencies available, run the following commands. The optional calibration check generates new projection draws and leaves the original cutoff unchanged. A new evaluation writes only aggregate counts to ignored `ml/metrics/consensus.local.json` and preserves the original report.

```sh
export NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=services/neuro:.
.venv/bin/python -m ml.eval.consensus --calibration-only
.venv/bin/python -m ml.eval.consensus
.venv/bin/python -m pytest -q ml/eval/test_consensus.py
```

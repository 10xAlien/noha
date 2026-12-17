# A full heartbeat followed by a short check

**Six of 15 enrolled participants verified at both steps.** One other person produced a valid signature on the short check after restore. That claimant failed the earlier heartbeat. No different-person comparison passed both steps in this run. The [recorded results](metrics/paced.json) include the failed enrollment and every unusable probe.

## What the clock means

The [OpenNeuro ds004148 study](https://www.nature.com/articles/s41597-022-01607-9) recorded eyes-open and eyes-closed rest in separate blocks, with two sessions on one day and a third session about a month later. The protocol pairs matching offsets from those two condition files. A full reading uses 60 seconds of each condition. A short reading uses 20 seconds of each.

The 120-second heartbeat and 40-second check refer to amounts of recorded signal. The sequence of eye changes, the elapsed time between steps and any countdown are simulated. The recordings cannot demonstrate a response to a fresh cue, continuous presence or an actual 160-second workflow. All five return readings come from a single visit. The four channels come from a laboratory cap.

## Locked protocol

- Fit the [phase encoder](PHASE.md) on participants 01–32. Keep the original full-minute cutoff of **0.8375191198884061**, calibrated on participants 33–44. Use that cutoff unchanged on short readings. The calibration applies to full readings and gives no guarantee of an error rate for shorter signals.
- Reuse participants 45–60 for an exploratory comparison. Issue one disposable credential per eligible participant using the first full minute of each condition in sessions one and two. This takes four minutes of recorded signal. Finish all enrollment before opening any evaluation return probe. No enrollment update, threshold change or retry is allowed.
- For each minute in session three, the [short reader](eval/paced.py) verifies the local source checksum and channel metadata. It crops the leading 20 seconds of each condition at 500 Hz **before resampling** to 160 Hz. This keeps the resampling filter from using later samples. Split into five aligned four-second epochs. Retain a pair of epochs only if both pass the [quality checks](../services/neuro/noha/matching.py). Require at least four of five clean pairs. Missing or damaged source data abort the run. Unusable signals count as failed attempts.
- The heartbeat uses the full fourth minute of each condition and requires ten of fifteen clean aligned epochs. The final probe uses the short fifth-minute reading. These two legs share no samples. The fourth short control overlaps the heartbeat. The fifth short control is exactly the restored probe and contributes one decision. These controls cannot be counted again as independent trials.
- For each enrolled owner and each claimant, verify the full heartbeat. Restore the same credential through ML-KEM under a fresh device key for that ordered pair. Check the short probe from the same claimant even if the heartbeat failed. Counting both steps independently reveals errors that a stop-on-failure rule would hide. The paired result requires both successes for the same owner and claimant.
- Supply the correct device factor for each credential, including different-person comparisons. Each success requires authenticated recovery, a fresh transaction-free challenge, the original signer commitment and a verified ML-DSA-44 signature. No ledger actions occur. Only aggregates are saved.

## Original run

Fifteen people enrolled and one did not. All 16 supplied comparison probes. Each minute therefore has 15 genuine comparisons and 225 different-person comparisons. The unusable columns are included in the respective denominators.

| Short return reading | Genuine verified / 15 | Genuine unusable | Different person verified / 225 | Different person unusable |
| --- | ---: | ---: | ---: | ---: |
| Minute 1 | 8 | 4 | 0 | 56 |
| Minute 2 | 11 | 1 | 0 | 14 |
| Minute 3 | 11 | 0 | 0 | 0 |
| Minute 4 | 8 | 2 | 0 | 28 |
| Minute 5 after restore | 6 | 1 | 1 | 14 |
| All five | 44/75 | 8 | 1/1,125 | 112 |

Four of 15 enrolled people passed all five short readings. Including the missed opportunities from the failed enrollment, 44 of 80 genuine readings passed and 36 failed.

| Same claimant across both steps | Genuine verified | Different person verified | Genuine verified including failed enrollment |
| --- | ---: | ---: | ---: |
| Full minute 4 heartbeat | 11/15 | 0/225 | 11/16 |
| Restored minute 5 short probe | 6/15 | 1/225 | 6/16 |
| Both steps | 6/15 | 0/225 | 6/16 |

All heartbeats were usable. One genuine and 14 different-person final probes were unusable. Five enrolled people passed only the heartbeat and four passed neither step. Ten of the 16 original participants did not complete the full flow. The small reused cohort, repeated comparisons, supplied device factors and one randomized issuance limit the evidence. Observing zero wrong-person pairs here cannot establish a zero false-acceptance rate or support payment authorization.

## Reproduce

Run `make eval-paced` to prepare the evaluation return files and run the experiment. For a direct invocation, prepare the [existing public recording cache](../data/README.md#additional-minutes-for-cross-day-authentication), including session-three minutes 1–5 for the evaluation cohort. The short reader requires verified local files. From the project root run the commands below. A new issuance can produce different counts. Reruns write ignored `ml/metrics/paced.local.json` and leave the original aggregate in place.

```sh
export NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONPATH=services/neuro:.
.venv/bin/python -m ml.eval.paced
.venv/bin/python -m pytest -q ml/eval/test_paced.py
```

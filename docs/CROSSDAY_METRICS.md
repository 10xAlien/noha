# Historical cross-month verification counts

The local replay service includes optional historical counts in the existing `GET /metrics` response under `measurements`. They come from the checked-in [in-memory comparison](../ml/metrics/crossday.json) and [sealed comparison](../ml/metrics/sealed.json). The endpoint starts no experiment and does not read `*.local.json` reports. The counts are independent of the replay displayed on screen and the optional local signature trial.

## How to interpret the counts

Each experiment used 16 participants from OpenNeuro ds004148. Fifteen enrolled. Sessions 1 and 2 were recorded on the first visit. Session 3 supplied repeated readings about one month later. Each reading combined 60 seconds of eyes-open rest and 60 seconds of eyes-closed rest. The four-position channels and the full 61-channel montage both came from laboratory recordings.

Each enrolled owner has one same-person comparison and 15 other-person comparisons per reading, including unusable attempts. Verification means the offline signature check succeeded. A verified other-person comparison is a false acceptance. The three randomized runs reused the same people and recordings. The table gives per-run counts or the observed range, never the sum across runs.

| Prefix | Readings | Same verified / attempts | Other verified / attempts | Owners verified every time |
| --- | ---: | ---: | ---: | ---: |
| `crossday_memory_four_paired` | 3 | 31/45 | 0/675 | 8/15 |
| `crossday_memory_cap61_paired` | 3 | 33/45 | 1/675 | 9/15 |
| `crossday_sealed_four_joint` | 5 | 49–52/75 | 1–3/1,125 | 6–7/15 |
| `crossday_sealed_four_paired` | 5 | 46–47/75 | 0/1,125 | 4–5/15 |

The sealed experiment restored the credential before reading 5. Readings 4 and 5 are a subset of the five-reading results. The number of owners verified on both comes from the recorded intersection of owners, which cannot be inferred by comparing the two per-reading totals.

| Sealed model | Same verified on readings 4 and 5 | Other verified on readings 4 and 5 | Owners verified on both |
| --- | ---: | ---: | ---: |
| Joint | 20–21/30 | 0/450 | 10/15 |
| Paired | 16/30 | 0/450 | 5–6/15 |

The in-memory profiles each had 11 owners verify on at least two of three readings. Small, repeated samples cannot establish a live false acceptance rate. Zero observed other-person verifications do not establish zero risk. These experiments included no liveness challenge or ledger transaction.

## Field contract

Append an underscore and a field below to the exact prefix in the first table. A count that agrees across all three runs uses the unsuffixed key. A varying count appears as two fields ending in `_min` and `_max`, with no unsuffixed value. For example, `crossday_sealed_four_joint_other_verified_min` is 1 and `crossday_sealed_four_joint_other_verified_max` is 3.

| Fields | Meaning |
| --- | --- |
| `participants`, `enrolled`, `runs`, `readings` | Evaluation roster, successful enrollments per run, number of repeats, readings per participant |
| `same_attempts`, `same_verified` | All scheduled owner attempts and successful signature checks |
| `other_attempts`, `other_verified` | All scheduled different-person attempts and successful signature checks |
| `owners_all` | Enrolled owners who verified on every reading in the run |
| `owners_at_least_two` | In-memory profiles only, owners verified two or three times |
| `owners_both_final` | Sealed profiles only, owners who verified on both readings 4 and 5 |
| `final_same_attempts`, `final_same_verified`, `final_other_attempts`, `final_other_verified` | Sealed profiles only, totals restricted to readings 4 and 5 |

If a reference file is absent, the [history reader](../services/neuro/noha/history.py) omits just that file's keys. Invalid required fields, inconsistent counts, malformed files and symbolic links return HTTP 503 with a generic error. Unknown input fields are ignored. No individual scores, calibration cutoffs, samples, credentials or diagnostic strings enter these measurements. The [API tests](../services/neuro/tests/test_replay.py) check the exact keys and counts, missing files, malformed inputs and isolation from local experiments.

# Historical cross-visit verification counts

The local replay service includes optional historical counts in the existing `GET /metrics` response under `measurements`. The original study counts come from the checked-in [in-memory comparison](../ml/metrics/crossday.json) and [sealed comparison](../ml/metrics/sealed.json). The endpoint starts no experiment and does not read `*.local.json` reports. The counts are independent of the replay displayed on screen and the optional local signature trial.

## How to interpret the counts

Each experiment used 16 participants from OpenNeuro ds004148. Fifteen enrolled. Sessions 1 and 2 were recorded on the first visit. Session 3 supplied repeated readings about one month later. Extended and Weighted used 120 seconds per condition in each first-day session. Each return reading combined 60 seconds of eyes-open rest and 60 seconds of eyes-closed rest. The four-position channels and the full 61-channel montage both came from laboratory recordings.

Each enrolled owner has one same-person comparison and 15 other-person comparisons per reading, including unusable attempts. Verification means the offline signature check succeeded. A verified other-person comparison is a false acceptance. The three randomized runs reused the same people and recordings. The table gives per-run counts or the observed range, never the sum across runs.

| Prefix | Readings | Same verified / attempts | Other verified / attempts | Owners verified every time |
| --- | ---: | ---: | ---: | ---: |
| `crossday_memory_four_paired` | 3 | 31/45 | 0/675 | 8/15 |
| `crossday_memory_cap61_paired` | 3 | 33/45 | 1/675 | 9/15 |
| `crossday_sealed_four_joint` | 5 | 49–52/75 | 1–3/1,125 | 6–7/15 |
| `crossday_sealed_four_paired` | 5 | 46–47/75 | 0/1,125 | 4–5/15 |
| `crossday_sealed_four_phase` | 5 | 56/75 | 2/1,125 | 8/15 |
| `crossday_sealed_four_mixed` | 5 | 51–52/75 | 0/1,125 | 8/15 |
| `crossday_sealed_four_margin` | 5 | 57–58/75 | 0/1,125 | 9/15 |
| `crossday_sealed_four_extended` | 5 | 62–63/75 | 0/1,125 | 9–10/15 |
| `crossday_sealed_four_weighted` | 5 | 65–67/75 | 0/1,125 | 10/15 |

The sealed experiment restored the credential before reading 5. Readings 4 and 5 are a subset of the five-reading results. The number of owners verified on both comes from the recorded intersection of owners, which cannot be inferred by comparing the two per-reading totals.

| Sealed model | Same verified on readings 4 and 5 | Other verified on readings 4 and 5 | Owners verified on both |
| --- | ---: | ---: | ---: |
| Joint | 20–21/30 | 0/450 | 10/15 |
| Paired | 16/30 | 0/450 | 5–6/15 |
| Phase | 21/30 | 0/450 | 10/15 |
| Mixed | 20/30 | 0/450 | 10/15 |
| Margin | 22–23/30 | 0/450 | 11/15 |
| Extended | 24–25/30 | 0/450 | 11–12/15 |
| Weighted | 27–29/30 | 0/450 | 13–14/15 |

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
| `same_unusable`, `other_unusable` | Sealed profiles only, attempts with insufficient signal, included in totals |
| `owners_both_final` | Sealed profiles only, owners who verified on both readings 4 and 5 |
| `final_same_attempts`, `final_same_verified`, `final_other_attempts`, `final_other_verified` | Sealed profiles only, totals restricted to readings 4 and 5 |

If a reference file is absent, the [history reader](../services/neuro/noha/history.py) omits just that file's keys. Invalid required fields, inconsistent counts, malformed files and symbolic links return HTTP 503 with a generic error. Unknown input fields are ignored. No individual scores, calibration cutoffs, samples, credentials or diagnostic strings enter these measurements. The [API tests](../services/neuro/tests/test_replay.py) check the exact keys and counts, missing files, malformed inputs and isolation from local experiments.

## External four-visit study

The external profiles use OpenNeuro ds007176 v1.0.2 with the joint encoder trained on ds004148. Both use four lab-cap positions (AF3, AF4, TP7, TP8) referenced to FCz and 60 seconds per eye condition. Visits 1 and 2 supplied enrollment, visit 3 supplied a first return and visit 4 a return after credential restoration. The final visit is V4 for the original control participants and V3 for the remaining participants. The first three are V0, V1 and V2. [Incomplete date metadata](../ml/HOLDOUT.md#chronology-and-signal-separation) precludes a confirmed elapsed time for every person.

| Prefix and snapshot | Enrolled | Same verified / attempts | Other verified / attempts | Owners verified on both returns |
| --- | ---: | ---: | ---: | ---: |
| [`external_longterm_four_joint`](../ml/metrics/longterm.json) | 16/16 | 32/32 | 64–65/480 | 16/16 |
| [`external_holdout_four_joint`](../ml/metrics/holdout.json) | 13/13 | 16/26 | 0/312 | 6/13 |

**The original external test produced 64–65 false acceptances in 480 other-person attempts per run.** The [first experiment](../ml/LONGTERM.md) used calibration from the training study. Those 16 external participants then became the development group for a [site-adjusted follow-up](../ml/HOLDOUT.md) on 13 different people from the same site. In that group, ten of 26 genuine attempts failed per run. Different participants, calibration and preprocessing prevent attributing the difference to any single change. Zero false acceptances in the smaller group cannot establish safety. All verification attempts supplied the correct credential's device factor. Neither experiment tested a live headset or moved funds.

| Group and visit | Same verified / attempts | Other verified / attempts |
| --- | ---: | ---: |
| Original, visit 3 | 16/16 | 32/240 |
| Original, visit 4 | 16/16 | 32–33/240 |
| Site adjusted, visit 3 | 7/13 | 0/156 |
| Site adjusted, visit 4 | 9/13 | 0/156 |

Each external prefix uses the same `participants`, `enrolled`, `runs`, `readings`, `owners_all`, `same_attempts`, `same_verified`, `other_attempts` and `other_verified` fields above. Here `readings` is 2. `same_opportunities` counts both scheduled returns for every participant, including failed enrollments. Actual attempts cover enrolled credentials and include unusable readings. For each enrolled credential, all other participants supply a different-person attempt on each visit.

Prepend `visit3_` or `visit4_` to any of the four attempt and verification fields for that visit. For example, `external_longterm_four_joint_visit4_other_verified_min` is 32 and `external_longterm_four_joint_visit4_other_verified_max` is 33. The reader first totals visits within an issuance, then reports the range across three issuances with the same recordings. It never sums repeated issuances. The [external reader tests](../services/neuro/tests/test_history.py) check file isolation, configuration, enrollment denominators, possible owner intersections and consistency of attempt counts.

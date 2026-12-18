# Reading the signal matching charts

Run `make demo-native`, open **Transparency** and choose a probe duration. The two curves compare the learned metric with a fixed-feature reference using the same 16 held-out participants from PhysioNet EEGMMIDB 1.0.0. They enrolled with 60 seconds of eyes-open rest and returned for eyes-closed rest during the same visit. Both models used AF7, AF8, T9 and T10 on a laboratory cap. The Muse and cross-day vault studies measure separate outcomes.

At 20 seconds, the learned metric rejected 14 of 48 genuine comparisons and accepted 6 of 720 other-person comparisons. The reference rejected all 48 genuine comparisons and accepted none of the 720 other-person comparisons. Reporting both counts makes the cost of a strict cutoff visible.

## Reproduction

Use the repository root. Run `make setup` first. The evaluator downloads any missing public recordings and verifies checksums. Use the committed encoder to reproduce the existing results.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m ml.eval.curves --check
.venv/bin/pytest -q ml/eval/test_curves.py
```

Run `make eval-curves` to regenerate `ml/metrics/curves.json`. The evaluator checks every held-out trial count, equal error rate and fixed-cutoff error rate against `ml/metrics/metric.json`. Run `make eval` to regenerate the original reports. See the [model card](../ml/MODEL_CARD.md) for the training split and [dataset attribution](../data/README.md) for source terms.

## How to read the curves

- Each point comes from a threshold sweep of measured scores from disjoint probes. Equal scores move together. The chart omits intermediate points along horizontal and vertical lines. It exports only aggregate error counts and plotting coordinates. No scores, identities or EEG recordings appear in the chart data.
- The receiver operating characteristic (ROC) plots the false accept rate against the proportion of genuine comparisons accepted. Upper left gives the fewest errors.
- The detection error trade-off (DET) plots the false accept and false reject rates on normal probability axes. Lower left gives the fewest errors. Plotting clips the tails at 0.01% and 99.99% to keep the endpoints finite. The counts and displayed rates retain their exact boundaries.
- Markers show cutoffs frozen before evaluation. Each duration and method had its own threshold, selected to keep empirical false accepts at or below 1% in a separate group of 12 people. The held-out false accept rate can exceed that target. Equal error rate uses a separate interpolated crossing on the test set.
- The 95% intervals come from the original 1,000 bootstrap draws over whole probe participants with a fixed enrolled gallery. Repeated probes share people and templates.

## Disjoint probes at the frozen cutoffs

| Probe | Genuine / other comparisons | Learned false rejects | Learned false accepts | Reference false rejects | Reference false accepts |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 s | 240 / 3,600 | 123 (51.25%) | 36 (1.00%) | 229 (95.42%) | 4 (0.11%) |
| 12 s | 80 / 1,200 | 22 (27.50%) | 10 (0.83%) | 80 (100%) | 0 |
| 20 s | 48 / 720 | 14 (29.17%) | 6 (0.83%) | 48 (100%) | 0 |
| 60 s | 16 / 240 | 3 (18.75%) | 3 (1.25%) | 16 (100%) | 0 |

## Continuous scoring on the same minute

The evaluator checks a trailing window every four seconds using the same templates and frozen cutoffs. The first check follows a complete window. For example, 20-second checks end at seconds 20, 24, 28 and so on through 60. Adjacent 20-second windows share 16 seconds of EEG. Counts describe correlated decisions from the same people. This experiment supplies no live lock policy, signature or payment.

| Window | Checks per person | Learned false rejects | Learned false accepts | Reference false rejects | Reference false accepts |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 s | 15 | 123/240 (51.25%) | 36/3,600 (1.00%) | 229/240 | 4/3,600 |
| 12 s | 13 | 59/208 (28.37%) | 33/3,120 (1.06%) | 205/208 | 0/3,120 |
| 20 s | 11 | 47/176 (26.70%) | 23/2,640 (0.87%) | 176/176 | 0/2,640 |
| 60 s | 1 | 3/16 (18.75%) | 3/240 (1.25%) | 16/16 | 0/240 |

Each entry in `vertices` and `fixed` stores false accepts, false rejects and the two normalized DET plotting coordinates. `timeline` stores false accepts and false rejects per check across 240 other-person and 16 genuine comparisons. The first timeline entry corresponds to the selected duration. `frrInterval` and `eer` are fractions.

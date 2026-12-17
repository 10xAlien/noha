# Muse v7 · one wearer at a time

[The encoder](../services/neuro/noha/muse_v7.py) fits one wearer from one enrollment date against a background of public recordings. The [local replay](../README.md) uses pinned UNIVERSE field recordings. Other devices, arbitrary files and live EEG stay outside this credential profile.

## Results

Eight of 22 field wearers and seven of 22 lab wearers verified both readings in each of five credential sets. No other wearer reached key recovery on the tested UNIVERSE challenges.

| UNIVERSE result | Lab 2 | Field |
| --- | ---: | ---: |
| Enrolled from Lab 1 | 20/22 | 21/22 |
| Enrolled with two usable later readings | 20/22 | 17/22 |
| First challenge verified | 12/22 | 10/22 |
| Second challenge verified after restore | 7/22 | 8/22 |
| Both challenges, v6 roster | 4/22 | 6/22 |
| Both challenges, v7 individual | **7/22** | **8/22** |
| Both, wearers outside the reference group | 5/11 | 4/12 |
| Other-person matches per usable comparison | 0/840 | 0/722 |
| Total other-person comparisons including short signals | 840 | 882 |

The evaluator tests each challenge separately, including the second after a first refusal. In the app, a refused unlock stops the payment flow. Participants 101, 102, 107, 108, 112, 117, 119 and 123 completed both field checks. The lab group and field group share 21 wearers.

For an additional check, the UNIVERSE credentials rejected all 840 usable other-person Lab 1 comparisons, 1,974 from HEROIC and 1,995 from Ahn. Some UNIVERSE negative readings also appear among the public background examples. Both external groups stay outside that background.

The comparison with [v6](MUSE_V6.md) uses the same chronological return halves. V6 calibrated a whole roster together. V7 fits each wearer alone, with a fixed development panel. Wearers 112 and above never enter that panel. Their return recordings informed the final decision rule. These measurements describe development performance. Estimating generalization requires a fresh cohort.

The [repeated-date test](metrics/muse-v7-repeat.json) tracks a single signer through two different return dates. Among the 21 wearers with both returns, 20 returned on two distinct dates and 15 supplied enough clean signal for all four readings plus enrollment. Three completed all four challenges in all five runs. Participant 101 returned 2 and 8 days after enrollment, 117 returned 1 and 3 days later, and 123 returned 5 and 9 days later. The same commitment verified all four signatures per run, including after backup recovery between the return dates. The pre-screen rejected all 1,528 usable other-person comparisons.

## Signal and credential

- Only four EEG channels in volts enter the model. The protocol supplies 256 Hz AF7, AF8, TP9 and TP10. Each reading needs at least 24 usable four-second epochs, or 96 seconds of clean signal. Enrollment needs two such readings from one date. Actual recordings often span several minutes.
- The [UNIVERSE reader](WEARABLE_DATES.md) splits the cleaned chronological epochs into two non-overlapping halves. Lab 1 supplies enrollment. Lab 2 and the field recording are separate returns. The [HEROIC reader](../data/muse_single.py) uses disjoint interleaved epochs from each visit.
- The background contains up to 28 complete public visits from UNIVERSE participants 101–111. These include their first lab recordings, second lab recordings and field visits. For a participant in that range, every recording of that participant is removed before fitting. Only the two enrollment summaries for the current wearer are then added. One probe never changes another probe's calibration.
- Twenty-eight views compare the spatial cross spectrum, coherence, partial coherence, phase lags, bipolar power and whitened fine structure. Each view combines a directional match with a penalty for absolute distance. The signal must lead all background examples, meet an absolute floor and show agreement between mid-scale and fine spectral structure. An additional phase and spectral-variation test rejected two wrong matches exposed when using other people's Lab 1 recordings as probes.
- The embedding combines all reference directions continuously with the probe's own residual. The device factor and sealed cutoff of 1.98 are required. Each successful reading recovers the signer and verifies a fresh ML-DSA-44 challenge under the original commitment. A matcher decision alone earns no signature credit.
- The evaluator screens other wearers before issuing any test credential. A wrong match blocks the corresponding signing experiment. Every accepted challenge signs only a fresh random message. These runs make no transfers or ledger transactions. Five separate credential sets test the stability of the randomized cryptographic step on the same readings.

## A second headband

HEROIC supplies a different public multi-day cohort recorded with Muse 2. The test uses Visit 2 for enrollment and Visits 4 and 5 where available for returns. An initial transfer using the UNIVERSE panel produced 11 wrong matches in 330 usable other-person comparisons. Replacing that panel with same-day Ahn recordings produced 143. Both screens stopped before key recovery. [The report](metrics/muse-v7.json) retains these outcomes separately.

The exploratory joint rule applies one additional veto on both headband datasets. It checks lag alignment and requires strong joint evidence or agreement between partial coherence and broad connectivity. The team examined HEROIC results before selecting this veto. Ahn is a same-day rejection control. These checks do not demonstrate live headset accuracy.

| Fixed UNIVERSE panel | Field | Lab 2 | HEROIC Visits 4–5 |
| --- | ---: | ---: | ---: |
| Wrong matches with replay rule | 0/722 | 0/840 | 10/330 |
| Wrong matches with joint rule | 0/722 | 0/840 | 0/330 |
| Verified visits with joint rule | 5/22 | 5/22 | 8/20 |

Twelve HEROIC wearers supplied 20 later visits, including 15 with two usable readings. Under the joint rule, wearers 2, 5, 6 and 11 completed every available visit. Wearers 2, 5 and 11 completed two later visits. All ten short readings were refused. The stricter gate also rejected 704 other-person comparisons from HEROIC Visits 1–3 and 1,140 from the Ahn control when tested against HEROIC enrollments.

Using the Ahn panel instead of UNIVERSE left 42 wrong matches in 330 usable HEROIC comparisons even with the joint rule. The evaluator never issues credentials under that panel.

The v7 browser profile exposes the UNIVERSE field replay only. The joint rule remains in the evaluator. Reported zeroes count observed decisions under the specified rule and recordings. The dataset, reference visits, participants and repeated comparisons overlap.

## Run offline

Prepare the pinned UNIVERSE lab and field caches, HEROIC archive and Ahn cache. The evaluators read local files and stop if required recordings are missing or damaged.

```sh
export PYTHONPATH=services/neuro:.
.venv/bin/python -m ml.eval.muse_v7
.venv/bin/python -m ml.eval.muse_v7_repeat
.venv/bin/pytest -q ml/eval/test_muse_v7.py
```

The [manifest](models/muse-v7.json) pins the evaluator, encoder and recording protocols. The [main report](metrics/muse-v7.json) includes owner challenges, short readings, all comparison counts and the stricter transfer check. The [two-date evaluator](eval/muse_v7_repeat.py) checks later dates in calendar order and stops each sequence at its first refusal.

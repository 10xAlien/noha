# HEROIC Muse 2 recordings

[Richard Sugden’s HEROIC dataset](https://doi.org/10.5281/zenodo.11493897) (2024) is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Sugden et al.](https://doi.org/10.1186/s12859-024-05865-9) describe an in-person demonstration and repeated home EEG sessions with a Muse 2. The [authors’ rest analysis](https://github.com/diamandis-lab/HEROIC/blob/main/Public_HEROIC_Resting_State_Analysis.ipynb) specifies the sample rate, event codes and conversion for MNE. The [Noha loader](heroic.py) selects the paired resting tasks, changes channel order, converts units and resamples complete epochs.

## Run

From the repository root, after `make setup`, run the following commands.

```sh
.venv/bin/python -m data.heroic
.venv/bin/python -m pytest data/test_heroic.py
```

The first command downloads the [public ZIP](https://zenodo.org/api/records/11493897/files/public_software_paper_data.zip/content) once into the ignored directory `data/cache/heroic/` and prints aggregate durations. The loader verifies the archive before reading members directly in memory. The release contains 86,207,990 bytes. The downloaded ZIP matched Zenodo’s MD5 `5335b561341914b03762594756967d2d`. Noha pins SHA-256 `f2a54d6ee413aaf5b9ad8027c83f28a1c04384d5e3581c19cc9e4e1c3849be22`.

```python
from data import heroic

person = heroic.participants()[0]
offsets = heroic.days(person)
seconds = heroic.durations(person)
first = heroic.load(person, 1)
second = heroic.load(person, 2)
```

Participant and visit ordinals start at 1. Each array contains float64 volts shaped `[2, 4, 640 × k]`. The first axis is eyes open then eyes closed. The second axis is AF7, AF8, TP9, TP10. Each consecutive block of 640 samples is a four-second epoch at 160 Hz. Boundaries can mark a break in recording. Compute features within epochs. Never treat the flattened sequence as a continuous stream.

## Chronology and duplicate checks

The release has 65 recording folders under 14 participant folders. Four recordings appear in two different participant folders with identical session identifiers, start times and SHA-256 hashes of their EEG files. The loader excludes both ambiguous folders in full, including the additional visit unique to one folder. The remaining 12 participant folders contain 56 visits. Inclusion depends on archive provenance alone.

The loader sorts by the local start timestamp inside each session JSON and checks for a distinct calendar date per visit. Day offsets count calendar boundaries from the first visit. Every retained series starts in the lab, followed by home recordings. Four people have four days and eight have five. The second visit falls 1–11 calendar days after the first, the third 3–14 days, the fourth 9–18 days and the optional fifth 10–19 days. These intervals come from the released metadata.

## Epoch boundaries

The native sample rate is 256 Hz with Fpz reference. The source order is TP9, AF7, AF8, TP10. CSV values are in µV. Noha retains the reference and converts to volts by multiplying by `1e-6`. The paper describes a 1–55 Hz bandpass for its analysis. The authors’ public notebook uses 0.5–45 Hz. To keep native signal artifacts available to downstream checks, this loader applies only the anti-alias filter in the rate conversion.

1. Read each timed rest task from the session log and check its stimulus mapping. Use the first through last observed closed cue (3) or open cue (4) inside that task. Exclude instructions, oddball events and relaxation tasks. Forty-seven visits contain one nominal minute per condition. Nine contain two alternating half-minute pairs.
2. Preserve CSV row order. Split when adjacent timestamps differ by more than 62.5 ms in either direction. This tolerance permits 16 native ticks of timestamp jitter. In each resulting run, retain consecutive non-overlapping blocks of 1,024 observations whose first-to-last elapsed time is within the same tolerance of 1,023/256 seconds. Discard incomplete tails and blocks outside the task. This timing check cannot detect every dropped packet.
3. Match complete open and closed blocks by order within each task pair. Keep the shorter count, up to 15 blocks for a minute or 7 for each half-minute. No samples fill gaps or extend short tasks.
4. Apply a separate polyphase FIR to each block with ratio 5/8 and reflected boundaries. Each output block has 640 samples. No filter reads across an epoch or task boundary.

| Retained seconds per condition | 12 | 16 | 20 | 24 | 28 | 36 | 40 | 44 | 48 | 52 | 56 | 60 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All visits | 1 | 1 | 2 | 1 | 2 | 1 | 4 | 4 | 3 | 7 | 21 | 9 |
| First visits | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 2 | 5 | 1 |

These durations precede all EEG artifact screening and model decisions. This dataset tests transfer to a Muse 2 with Fpz reference. Day one supplies one recording per participant. Splitting it into two disjoint sets of epochs yields shorter enrollment samples from that single recording. The laboratory protocol uses two separate first-day recordings with one minute per condition in each.

## Signal mismatch after the blind transfer test

This follow-up examines the first four visits for each of the 12 participants. It leaves the [blind trial](../ml/eval/independent.py) unchanged. All 48 CSV headers agree on channel order. The median observed rate across rest blocks was 255.98 samples/s. In 22 visits at least one timestamp jump exceeded 62.5 ms. The loader splits at those jumps.

| Stage | First visit | Return visits |
| --- | ---: | ---: |
| Visits considered | 12 | 36 |
| Fewer than 10 complete paired epochs | 1 | 6 |
| Further visits below 10 after artifact checks | 4 | 3 |
| Visits meeting the signal requirement | 7 | 27 |
| Paired epochs failing artifact checks across all visits | 42/148 | 46/438 |

The same checks rejected 0 of 480 paired epochs from the first visit of the 32 [laboratory training participants](README.md#cross-visit-research-data). Among the 88 rejected Muse epochs, 47 had at least one failing channel with more than half its power below 2 Hz. None had a failing channel dominated by 59–61 Hz power. A diagnostic 57–63 Hz band-stop filter left the number of eligible visits unchanged at 34. Slow drift and large steps warrant attention during acquisition. EEG alone cannot establish their cause.

**Reference choice affects spatial features.** On visits meeting the signal requirement, median AF7–AF8 correlation was 0.11 on Muse and 0.56 on the laboratory cap. Subtracting the cap’s recorded Fpz channel from the four cap channels brought its median correlation to 0.00. The Frobenius distance between the two median channel correlation matrices fell from 1.00 to 0.65. These measurements use a fourth-order 2–40 Hz Butterworth filter applied forward and backward within each epoch, with half a second trimmed from each end.

**Spectral shape is a candidate for further testing.** We measured log power in 38 one-Hz bins from 2 to below 40 Hz using a Hann periodogram per four-second epoch. With the cap referenced to Fpz, the median absolute difference between the two cohorts’ median spectra was 1.94 dB. Removing each channel’s fitted intercept and linear slope across frequency reduced that difference to 0.48 dB. Across 36 same-person Muse visit pairs, the median absolute difference between visit spectra fell from 1.85 to 1.10 dB. These exploratory measurements describe signal drift. Authentication also requires separation between people, which needs an independent test.

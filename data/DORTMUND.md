# Dortmund Vital Study recording protocol

The [Dortmund reader](dortmund.py) extracts two eyes-open and two eyes-closed recordings on each of two visits per person. [Getzmann et al.](https://www.nature.com/articles/s41597-024-03797-w) describe three minutes of rest per condition before and after a cognitive test battery lasting about two hours. The source is [Wascher et al., OpenNeuro ds005385 v1.0.3](https://doi.org/10.18112/openneuro.ds005385.v1.0.3), released under [CC0](https://s3.amazonaws.com/openneuro.org/ds005385/dataset_description.json).

## Frozen selection

We fixed the cohort using only [published participant metadata](https://s3.amazonaws.com/openneuro.org/ds005385/participants.tsv). Of 608 participants, 208 have `session1=yes` and `session2=yes`. The [data dictionary](https://s3.amazonaws.com/openneuro.org/ds005385/participants.json) flags late triggers as potential recording discontinuities. Requiring `late_ses1=0` and `late_ses2=0` excluded 35 and left 173 eligible people.

Sort the 173 public labels by the ascending SHA-256 digest of the exact ASCII string `sub-###`, preserving leading zeroes and omitting the newline. Use the first 16 for development and the next 24 for validation. This bounds network traffic and separates the groups before any signal or matching checks. Keep every selected participant in the roster, including failed enrollments and refusals.

Each [session index](https://s3.amazonaws.com/openneuro.org/ds005385/sub-404/sub-404_sessions.tsv) supplies a recording year. All 40 second visits occurred in later calendar years. Subtracting the recorded years gives four for one participant, five for 34 and six for five. These differences describe calendar years. Exact elapsed time is unavailable.

## Mapping to the vault

Each call to `load(person, ordinal)` returns a float64 array of volts with shape `(2, 4, 9600)`. Axis order is eyes open then closed, AF7/AF8/TP9/TP10, then samples at 160 Hz. Each participant contributes two recording days.

| Ordinal | Visit | Acquisition | Role |
| --- | --- | --- | --- |
| 1 | First | Before tasks | First enrollment reading |
| 2 | First | After tasks | Second enrollment reading |
| 3 | Follow-up | Before tasks | Unlock reading |
| 4 | Follow-up | After tasks | Separate approval reading |

The [EEG sidecars](https://s3.amazonaws.com/openneuro.org/ds005385/sub-404/ses-1/eeg/sub-404_ses-1_task-EyesOpen_acq-pre_eeg.json) for all 320 files report continuous 64-channel recordings at 1,000 Hz with an FCz reference. Preserve that reference. All [event tables](https://s3.amazonaws.com/openneuro.org/ds005385/sub-096/ses-1/eeg/sub-096_ses-1_task-EyesOpen_acq-post_events.tsv) contain an initial boundary. Four files for one participant also report an early actiCAP USB connection warning. The latest onset is 41, labelled in [milliseconds](https://s3.amazonaws.com/openneuro.org/ds005385/sub-096/ses-1/eeg/sub-096_ses-1_task-EyesOpen_acq-post_events.json). We use the fixed interval **[60, 120) seconds** in every file. It starts after all listed events even if the onset values are interpreted as seconds. The reader never searches for a higher-quality interval.

## Integrity and storage

Each EDF header is 16,896 bytes. Each one-second record contains 1,000 signed little-endian 16-bit samples for each of 64 EEG channels and one status channel. Within a record, samples for one channel are contiguous.

1. Request inclusive bytes `0–16895` and validate channel labels, units, sampling rates, record size and duration.
2. Request inclusive bytes `7816896–15616895` for exactly 60 records. Require HTTP 206 and the matching `Content-Range`. Check the total file size against the EDF record count.
3. Apply the physical and digital minimum and maximum from each selected channel’s header. Convert microvolts to volts. Independently resample each condition by 4/25 with `scipy.signal.resample_poly`.
4. Cache only the four reduced channels per condition as little-endian float32 volts under the ignored `data/cache/dortmund/` directory. A cold run transfers about 2.50 GB and stores 49.15 MB of reduced samples.

Every [manifest](dortmund.sha256) row holds three locally computed SHA-256 digests and a relative source path. The digests cover the header, selected source range and reduced bytes, respectively. The loader requires 320 distinct range hashes and 320 distinct reduced hashes. It checks cached bytes before use and refetches a missing or damaged entry. A source checksum mismatch stops the load. The roster audit separately pins a sorted digest list of 683 metadata files, including the participant table, visit years, recording descriptions and event tables.

## Reproduce

Run from the repository root after `make setup`. The audit retrieves metadata only. The second command fetches missing excerpts. The tests use synthetic inputs and check the real cache offline when present.

```sh
.venv/bin/python -m data.dortmund --audit
.venv/bin/python -m data.dortmund
.venv/bin/python -m pytest -q data/test_dortmund.py
```

```python
from data import dortmund

person = dortmund.DEVELOPMENT[0]
first = dortmund.load(person, 1)
second = dortmund.load(person, 2)
```

## Reserved cohort for longer enrollment

The [extended reader](dortmund_extended.py) uses the next 24 participants, positions 41–64 in the same one-based [metadata ordering](#frozen-selection). The first 40 remain separate. The recording years differ by five for 23 participants and six for one. All 192 recordings have the required duration, 1,000 Hz sampling and FCz reference. Every event table reports an initial boundary. Four tables also report an actiCAP USB warning at onset 1, before the selected interval.

The [reserved study](../ml/eval/reserved.py) keeps the original mapping from visit and acquisition to ordinal. It extends both first-visit readings, leaving the later readings at one minute per eye condition.

| Ordinals | Source interval per condition | Inclusive EDF bytes | Returned array shape |
| --- | --- | --- | --- |
| 1, 2 · enrollment before and after tasks | [60, 180) seconds | `7816896–23416895` | `(2, 4, 19200)` |
| 3, 4 · return before and after tasks | [60, 120) seconds | `7816896–15616895` | `(2, 4, 9600)` |

Each [checksum row](dortmund_extended.sha256) covers the EDF header, **one contiguous source range** and the reduced bytes for that condition. The loader refuses a short recording. It resamples each complete minute separately, keeping the filter inside that minute. The cache stores one or two consecutive blocks of four channels × 9,600 float32 samples per file. The reader joins minutes along each channel’s time axis and returns float64 volts in the original order. It checks for duplicate source and reduced hashes across both manifests.

The evaluator subtracts each channel’s mean per four-second interval. Each enrollment recording needs at least 20 of 30 aligned intervals and each return needs 10 of 15. The primary Extended evaluation and the secondary Weighted evaluation use the same recordings and the [Dortmund cutoff of 1.35](../ml/INDEPENDENT.md#selection-and-calibration). The second return follows a backup restore. The two enrollment-duration studies use different participants, so their results cannot isolate the effect of duration.

The audit verifies the roster, visit years and 411 metadata files. The signal download transfers about 2.25 GB on a cold cache and keeps 44.24 MB in `data/cache/dortmund_extended/`. Run these commands from the repository root.

```sh
.venv/bin/python -m data.dortmund_extended --audit
.venv/bin/python -m data.dortmund_extended
.venv/bin/python -m pytest -q data/test_dortmund_extended.py
```

# Blink challenge experiment

The [detector](../services/neuro/noha/liveness.py) checks whether a completed
signal window matches a cue. A matching pattern establishes neither identity nor
the physical presence of a headset. No prompted human trials have been collected.

## Local contract

Pass `detect(challenge, samples)` a [local challenge](PRESENCE.md) and a
contiguous 4 × 720 floating-point array in volts. Rows are AF7, AF8, T9 and
T10 at 160 Hz. The three 1.5-second slots each cue one or two blinks.
Set `simulated=True` for all replay and synthetic fixtures. The only output is
a protocol `Result` with challenge ID, pass decision and simulation label.

The trusted capture owner must start after the cue, verify timestamps and
source continuity, and pass the result to `PresenceMachine.resolve` for the
intent, deadline, mode and single-use checks. The detector has no clock or
source attestation. A 4.5-second capture exceeds the machine's 3-second
signal timeout. Maintain valid observations during acquisition or let the
session lock. Keep blink artifacts out of identity matching.

## Signal checks

Missing, flat, duplicate, extreme or discontinuous channel data can invalidate
a window. Each complete slot is processed independently. A short Hann smoother
and a running median separate positive frontal excursions from local drift.
The detector applies an amplitude floor and an adaptive threshold based on
median absolute deviation. It checks pulse width, cue margins, spacing,
coincident AF7/AF8 activity and frontal dominance over temporal activity.
All three counts must match. The detector uses fixed engineering thresholds. Their performance on the
intended montage and reference remains unmeasured.

[BLINKER](https://doi.org/10.3389/fnins.2017.00012) and
[MNE's ocular event documentation](https://mne.tools/stable/generated/mne.preprocessing.find_eog_events.html)
informed the use of frontal channels and pulse shape. This is an independent
heuristic. See [the research notes](research/R8-liveness.md) for limitations.

## Reproducible public checks

From the repository root after `make setup`, run the following commands.

```sh
.venv/bin/python -m data.eegmmidb --subjects 1 2 --runs 3
.venv/bin/python -m data.eegmmidb --subjects 3 4 5 6 7 8 9 10 11 12 13 14 --runs 1 2
.venv/bin/pytest -q -s services/neuro/tests/test_liveness.py
```

| EEGMMIDB input | Check | Matching decisions |
| --- | --- | ---: |
| S001R03, simulated response | All patterns, then wrong first slot | 8/8 expected, 0/8 wrong |
| S002R03, simulated response | All patterns, then wrong first slot | 8/8 expected, 0/8 wrong |
| S003–014 R01, unprompted eyes open | 156 windows × 8 patterns | 1/1,248 |
| S003–014 R02, unprompted eyes closed | 156 windows × 8 patterns | 0/1,248 |

The [replay helper](../services/neuro/noha/blink_replay.py) accepts only
checksum-pinned public R03 recordings from the two demo subjects. It assembles
a temporary response from manually selected same-subject clips, runs the same
detector and returns only a simulated result. Missing or altered fixtures raise
`ValueError`. The wrong-slot control changes the response while preserving the
cue. No expected pass or refusal is imposed on the result.

[PhysioNet EEGMMIDB](https://physionet.org/content/eegmmidb/1.0.0/) labels
tasks. R03 is a hand-movement recording without blink annotations. Its selected
excursions are plausible examples only. For each baseline the test uses
nonoverlapping 4.5-second windows from the start and drops incomplete tails.
Each window is tested against all eight patterns. The eyes-open coincidence is
a real limitation. These repeated comparisons cannot estimate live acceptance,
rejection or replay resistance. See [data attribution](../data/README.md).

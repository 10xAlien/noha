# Full-session Muse 2 readings

[Richard Sugden’s HEROIC recordings](https://doi.org/10.5281/zenodo.11493897) (2024, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) contain resting EEG, visual oddball tasks and relaxation videos. The [full-session loader](muse.py) uses the [verified archive, duplicate exclusions and visit order](HEROIC.md) from the rest study. It retains the native 256 Hz rate and Fpz reference. Every part of each recording contributes candidate windows, including instructions and task transitions.

## Run

From the repository root after `make setup`, run the following with the [HEROIC archive](HEROIC.md#run) in `data/cache/heroic/`. The tests inspect only visits 1–3 and skip the archive check if the file is absent.

```sh
.venv/bin/python -m pytest -q data/test_muse.py
.venv/bin/python - <<'PY'
from data import muse

a, b = muse.load(1, 2)
print(a.shape, b.shape)
visits = muse.development()
print(len(visits), visits[0][0].shape, visits[0][1].shape)
PY
```

Participant and visit ordinals start at one. Each result of `load` contains raw float64 volts in shape `[epochs, 4, 1024]` with channels AF7, AF8, TP9, TP10. A and B contain disjoint windows interleaved throughout one recording. Both cover the same visit. Use distinct visit ordinals to test recognition across days.

`development()` opens the ZIP once and returns 12 entries in participant order. Each entry contains the second and third visits. Each visit contains all accepted A epochs followed by all accepted B epochs. Compute features inside each epoch because consecutive entries can have gaps in time.

For diagnostics, `candidates(person, ordinal)` returns pairs `(raw, valid)` for A and B. The Boolean mask has shape `[epochs, 4]` with one decision per channel per epoch. Failed channels remain visible in the diagnostic arrays. `load` includes only epochs passing all four channels. A failed acquisition returns an array with zero epochs. Only EEG samples enter the feature arrays. Timestamps, markers, task labels, participant identities and quality masks stay outside them.

## Window selection and quality

1. Preserve CSV row order. Split whenever adjacent timestamps differ by more than 62.5 ms in either direction. Begin at the first row of each run and take nonoverlapping four-second windows of 1,024 samples. Drop incomplete tails. Keep a complete window when its first-to-last elapsed time differs from 1,023/256 seconds by less than 62.5 ms. These checks tolerate Bluetooth clock jitter and cannot detect every missed packet.
2. Number the retained windows from zero in recording order. Drop the final window if the count is odd. Assign even indices to A and odd indices to B before inspecting signal quality. A rejected window leaves a gap in its original set. No sample contributes to both sets.
3. Reorder channels and convert µV to volts by multiplying by `1e-6`. Preserve the recorded offset. There is no interpolation, resampling, filtering, padding or channel substitution.
4. Require finite readings with absolute amplitude below 950 µV, standard deviation of 1–250 µV in each of the four one-second blocks and adjacent steps no larger than 300 µV. Reject 25 consecutive unchanged steps on any channel. These checks screen gross artifacts. Motion, muscle activity and other noise can remain in the accepted signal.

## Development inventory

These counts cover the first three chronological visits of all 12 retained people. Visits 4 and 5 are outside this inventory.

| Visit | Candidates per set | Clean A | Clean B | People with both sets |
| --- | ---: | ---: | ---: | ---: |
| 1 | 647 | 508 | 507 | 11/12 |
| 2 | 667 | 606 | 605 | 12/12 |
| 3 | 666 | 561 | 559 | 12/12 |

One first visit yielded zero windows passing on all four channels. Visits 2 and 3 provided at least 18 clean epochs per set for every participant. These counts measure available signal. Recognition results require separate comparisons between people and across days.

## Selecting complete readings for Muse v3

The [capture loader](muse_capture.py) first checks the two fixed sets above. When both have at least 12 clean epochs, it keeps both unchanged. If either falls short, the loader discards both sets before encoding. It scans the same native samples starting with A. A failed clock or quality check advances by 128 samples and keeps the same slot. A pass consumes all 1,024 samples and switches slots. The process never retries a refused match. Both sets still require the original clock, amplitude and contact checks and at least 48 clean seconds each.

Of 56 public recordings, 52 had sufficient fixed sets and retained identical samples. Among the 20 later visits, this recovered one pair with 12 clean windows per set, bringing usable pairs from 18 to 19. The other short visit lasts 95.3 seconds, below the 96 seconds required for two readings. All visits stay in the signature counts. Run `.venv/bin/python -m pytest -q data/test_muse_capture.py` to check source indices, gaps and the minimum duration.

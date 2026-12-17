# Independent Muse 2 recordings

Minkyu Ahn and Yeeun Lee released [EEG dataset of consumer- and research-grade systems, version 1](https://doi.org/10.6084/m9.figshare.30162868.v1). The [source README](https://ndownloader.figshare.com/files/58088449) and [dataset description](https://ndownloader.figshare.com/files/58088458) specify [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [study](https://doi.org/10.1038/s41597-026-06962-5) documents the recording devices and protocol. The [Noha loader](ahn.py) selects Muse 2 resting intervals, reorders channels, converts physical units and removes epochs that fail the [native signal checks](MUSE.md#window-selection-and-quality).

The release covers 30 people across several devices. The raw archive contains 102 distinct Muse 2 EDFs from 27 participant folders. Each recording contributes one reading for a wrong-person comparison against an independently enrolled HEROIC cohort. Several recordings come from the same person. These data measure responses to unfamiliar people. They provide no cross-day owner trials.

## Install and verify

From the repository root after `make setup`, run the following commands. Only the first command accesses the network.

```sh
.venv/bin/python -m data.ahn --download
.venv/bin/python -m data.ahn
.venv/bin/python -m pytest -q data/test_ahn.py
```

The downloader requests 43,104,107 bytes from [sourcedata.zip](https://ndownloader.figshare.com/files/58088461) using HTTP ranges. The full ZIP contains 400,410,665 bytes. The final 262,144 bytes include its central directory. The downloader verifies that index, retrieves each selected member with its local header, checks the file name, length and CRC, and computes SHA-256 over the uncompressed EDF. It checks the complete ordered manifest before installing the EDFs and `sources.sha256` in the ignored directory `data/cache/ahn/`. Each local read verifies the manifest and selected EDF.

| Input | SHA-256 |
| --- | --- |
| ZIP index range | `a76efa83c99299a831a14298f31c88fad996ddafc08ef665c4eb8405b90784c3` |
| Ordered manifest | `c82ae37c8e7025f62afb983fdd1d6ab72a6aacb160e106399241091659347250` |

## Reading the data

```python
from data import ahn

sources = ahn.catalog()
epochs = ahn.load(*next(iter(sources)))
```

`catalog()` maps each pair of source participant number and task code to its raw EDF digest. `load(person, task)` returns float64 volts shaped `[0–28, 4, 1024]` at 256 Hz. The channel order is AF7, AF8, TP9, TP10. Compute features within individual four-second epochs. A zero-length result records a failed acquisition.

| Task between the resting intervals | Code | Muse 2 recordings |
| --- | --- | ---: |
| Jaw clenching | BT | 26 |
| Eye blinking | EB | 26 |
| Head movements with eyes closed | MVC | 25 |
| Head movements with eyes open | MVO | 25 |

Each EDF contains 184 one-second records. The four source channels are TP9, AF7, AF8 and TP10. Auxiliary channels, secondary timestamps and annotations stay outside the EEG array. The EDF physical unit fields are blank. The study used BlueMuse for acquisition, and [BlueMuse defines its EEG stream in microvolts](https://github.com/kowalej/BlueMuse/blob/master/BlueMuse.App/Misc/Constants.cs). The loader applies the per-channel digital-to-physical calibration in the EDF header and multiplies by `1e-6` to obtain volts.

The loader checks the EDF+ event onsets for experiment start, task start, task end and experiment end at seconds 1, 61, 124 and 184. It trims two seconds from both ends of each resting minute. The resulting intervals are `[3, 59)` and `[126, 182)` seconds. Each yields 14 disjoint four-second epochs. The task itself contributes no EEG. The loader preserves the native rate and recorded voltage offset, with no interpolation or padding.

Across 102 source files, 2,716 of 2,856 candidate epochs passed all four channel checks. This count precedes any model-specific duration or consistency checks.

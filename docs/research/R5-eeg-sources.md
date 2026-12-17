# R5 · EEG sources and replay

## Findings

**Public replay.** PhysioNet EEGMMIDB 1.0.0 contains EDF+ recordings with 64 scalp channels at 160 Hz. Its checksum list includes both baselines for each of S001 through S109. R01 is eyes open and R02 is eyes closed. R03/07/11 and R04/08/12 are executed and imagined left/right hand movement respectively. R05/09/13 and R06/10/14 use both hands versus feet. These are different runs and conditions. They do not establish performance across visits or days.

The [loader](../../data/eegmmidb.py) checks the PhysioNet SHA-256, normalizes case and trailing periods, rejects missing or duplicate channels and retains the recorded locations in the FIF file.

| Raw EDF label | FIF | Display position in replay |
| --- | --- | --- |
| `Af7.` | AF7 | AF7 |
| `Af8.` | AF8 | AF8 |
| `T9..` | T9 | TP9 proxy |
| `T10.` | T10 | TP10 proxy |

The cap omits TP9 and TP10. The Neural Console labels the temporal channels as proxies. MNE reads the EDF amplitudes into volts. The [replay stream](../../services/neuro/noha/replay.py) sends band power and signal variation to the browser. Only mock mode exposes synthetic sample traces. The source and converted files stay in the ignored [local cache](../../data/README.md) with attribution under ODC-By 1.0.

**Device.** Muse S Athena has four EEG sensors, four amplified auxiliary inputs, an FPz reference, 14-bit sampling at 256 Hz, and optical sensors including fNIRS. OpenMuse's default p1041 preset exposes eight EEG inputs. Its README mentions `Muse_EEG` but the inspected outlet uses `Muse-EEG (<device_id>)` with stream type `EEG`. Resolve by type, verify the selected device and channel metadata, and select `EEG_AF7`, `EEG_AF8`, `EEG_TP9`, `EEG_TP10` by name. Ignore auxiliaries. The decoder scales to microvolts. Check actual stream units before converting to volts exactly once. Keep Bluetooth identifiers and raw packets out of logs.

**Playback.** MNE-LSL's `PlayerLSL` accepts a FIF path or Raw object and loops indefinitely by default. Noha processes its replay file in memory and keeps each analysis window within the recording. The separate [live adapter](../LIVE.md) selects a named local LSL stream with explicit consent. Its integration test uses a synthetic outlet.

**Other candidates.** The Muse 2 repository describes eight volunteers, six activities and 256 Hz CSV channels including TP9 and TP10. The repository displays MIT, but recordings are in an external archive and the README describes academic and research use. Confirm the archive's terms separately before incorporating it. NeuroIDBench uses COG-BCI (three sessions, Zenodo release under CC BY 4.0) and Lee2019 (two sessions). Both can test chronological evaluation. Check montage, tasks and rights for the chosen release before ingestion.

## Sources

- [PhysioNet dataset and license](https://physionet.org/content/eegmmidb/1.0.0/), [checksums](https://physionet.org/files/eegmmidb/1.0.0/SHA256SUMS.txt), [sample EDF](https://physionet.org/files/eegmmidb/1.0.0/S001/S001R01.edf).
- [MNE run mapping](https://mne.tools/stable/generated/mne.datasets.eegbci.load_data.html), [EDF reader](https://mne.tools/stable/generated/mne.io.read_raw_edf.html), [RawArray](https://mne.tools/stable/generated/mne.io.RawArray.html), [PlayerLSL](https://mne.tools/mne-lsl/stable/generated/api/mne_lsl.player.PlayerLSL.html).
- [Muse S Athena specifications](https://choosemuse.com/products/muse-s-athena), [OpenMuse presets](https://github.com/DominiqueMakowski/OpenMuse), [stream implementation](https://github.com/DominiqueMakowski/OpenMuse/blob/a9be252188321e269537eabf609bc207be293f8c/OpenMuse/stream.py), [decoder](https://github.com/DominiqueMakowski/OpenMuse/blob/a9be252188321e269537eabf609bc207be293f8c/OpenMuse/decode.py).
- [Muse 2 repository and usage guidelines](https://github.com/yueeyue/Muse2-eeg), [NeuroIDBench multi-session protocol](https://arxiv.org/html/2402.08656v5), [COG-BCI release](https://zenodo.org/records/6919170).

## Decision

The [authentication trial](../AUTHENTICATION.md) uses checksum-pinned S001R01, S001R02, S001R03 and S002R02. The [trained metric](../../ml/MODEL_CARD.md) excludes the two demo subjects from fitting, calibration and evaluation. [Cross-visit tests](../metrics.md) use OpenNeuro ds004148 and ds007176. The live adapter retains no personal recording.

Docker replays the [HEROIC Muse 2 release](../datasets.md#docker-replay) under CC BY 4.0. The optional live path requires separate validation of stream units, contact quality and local-only LSL transport on each host.

## Cross-visit follow-up

[Wang et al.](https://www.nature.com/articles/s41597-022-01607-9) provide eyes-open measurements on two visits one month apart. The [dataset release](https://doi.org/10.18112/openneuro.ds004148.v1.0.0) includes the four target positions. Verified the CC0 declaration, channel units, reference, sampling frequency, file layout and support for range requests. This allows a bounded download for the [repeat-visit experiment](../../data/README.md#cross-visit-research-data). Use participants 01–32 for fitting, 33–44 for calibration and 45–60 for evaluation. Flag any follow-up analysis of the same participants after initial testing.

### Repeated readings

The [study design](https://www.nature.com/articles/s41597-022-01607-9) allows two eyes-open and eyes-closed enrollment sessions on day one. Use the first minute of each condition in session 3 to calibrate on participants 33–44. Reserve the next two minutes of each condition in session 3 for participants 45–60 as additional probes. Verified the closed-eye BrainVision header and the first 360 [minute ranges](../../data/README.md#additional-minutes-for-cross-day-authentication). A repeat within one visit tests consistency. Longer-term permanence needs additional dates and new participants.

The last two minutes of each evaluation condition have 64 [separate range checksums](../../data/visits_return.sha256). They were set aside for the encrypted helper experiment after completing the first three-minute comparison. They share participants and recording sessions with that comparison.

For the exploratory four-minute verification, [24 extra segments](../../data/visits_pooled.sha256) supply a duration-matched calibration set from participants 33–44. Minutes 1–2 and 4–5 of the evaluation recordings are reused in disjoint pairs. No further dates or people enter this comparison.

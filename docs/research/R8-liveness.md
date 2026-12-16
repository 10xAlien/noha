# R8 · Blink challenges and replay

## Findings

Blink artifacts are large enough to detect on frontal EEG. BLINKER documents how channel position and signal quality affect detection. MNE's offline `find_eog_events` accepts frontal EEG channels and defaults to a 1–10 Hz passband. Its default long filter is useful for offline marking. A live detector must use past samples only and account for acquisition and filtering latency. A blink is an ocular event. It carries little evidence of identity.

Alpha activity near 10 Hz often increases with eyes closed, particularly in occipital recordings. Neither Muse temporal electrodes nor T9/T10 replay proxies occupy those sites. Any use of alpha reactivity would require a baseline and validation on the actual montage.

## Sources

- [BLINKER study](https://www.frontiersin.org/journals/neuroscience/articles/10.3389/fnins.2017.00012/full), [MNE EOG event detection](https://mne.tools/stable/generated/mne.preprocessing.find_eog_events.html).
- [Eyes-closed occipital alpha study](https://pubmed.ncbi.nlm.nih.gov/35075196/), [PhysioNet task labels](https://physionet.org/content/eegmmidb/1.0.0/).
- [NIST SP 800-63B on biometric authentication and sensor integrity](https://pages.nist.gov/800-63-4/sp800-63b/authenticators/).

## Decision

1. Gate on contact quality and identity before issuing an unpredictable, single-use pattern. Bind the challenge to the active session, source and pending intent. Use a monotonic deadline inside the engine. Expire on any source change, signal gap, mismatch, removal or attempt.
2. Check both AF7 and AF8 for coincident blink candidates relative to a rolling robust baseline. Enforce spacing and timing windows, reject clipped or missing data, and exclude blink windows from identity scoring. Calibrate with separate, consented recordings. Keep alpha reactivity experimental.
3. A fresh pattern can reject an unrelated old sequence. It cannot establish the integrity of the sensor or rule out an adaptive injected stream. Retain spend policies and additional factors.
4. EEGMMIDB annotates tasks, not prompted blinks. For a replay demonstration, select plausible same-subject blink segments from a disjoint part of a recording, splice into a temporary buffer and run the detector. If no suitable segments exist, report unavailable. A mocked result must be explicitly simulated. Both cases require `simulated: true`; neither counts toward live performance or authorizes a live session.

## Open questions

What spacing and timing are accessible across users? How often do natural blinks, jaw movements or bad contacts pass by accident? Measure false challenges, non-response, completion latency and genuine failures on repeated headset sessions before enabling live approval.

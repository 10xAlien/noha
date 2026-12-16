# Experimental local EEG input

This adapter has passed synthetic loopback tests only. It has no recording, signing or outbound sample API. Do not use these experimental signals to protect funds. An LSL outlet can forge timestamps, samples and metadata. A successful capture establishes neither identity nor liveness.

## Verify without a headset

From the repository root, install the optional dependency group and run the tests.

```sh
uv sync --frozen --group replay --group live
.venv/bin/pytest -q services/neuro/tests/test_live.py
PYTHONPATH=services/neuro .venv/bin/python services/neuro/tests/test_live.py
```

Pytest uses only a fake inlet. The last command explicitly opens a synthetic outlet on the local machine. A random session and source name isolate the fixture. Its inlet guard checks the exact source and outlet UID before connecting. The test exercises three continuous 1.5-second reads of simulated 256 Hz waves. It requires local socket access and saves no samples.

## Before any live session

Obtain the participant's consent. Keep the acquisition process, publisher and consumer on one isolated computer. Disable any publisher recording or packet logs. Restrict the outlet's network access independently. [LSL discovery configuration](https://labstreaminglayer.readthedocs.io/projects/liblsl/guide/configuration.html) controls which streams are found. It does not encrypt data or authenticate a publisher. Noha configures machine-only discovery in memory before the first LSL operation. Run it in a fresh process.

Supply the exact local outlet name intentionally. Importing `noha.live` starts no discovery. `open_stream(name)` requests only that name, requires one result with local hostname, source ID and outlet UID, and disables automatic reconnection. The [MNE-LSL resolver](https://mne.tools/mne-lsl/stable/generated/api/mne_lsl.lsl.resolve_streams.html) may merge identical stream descriptors. Use distinct names and source IDs, and stop other publishers.

Required metadata and behavior follow.

- A floating-point EEG stream with a regular, even integer sampling rate from 128 to 1024 Hz and 4 to 128 channels.
- Exactly one AF7, AF8 and matched TP9/TP10 or T9/T10 pair. An `EEG_` prefix is accepted. Other channels are ignored. T9 and T10 are different sites and remain proxies for comparison with the public cap dataset.
- Each selected channel must declare V, mV, uV, µV, μV or a spelled-out voltage unit. Numeric codes and missing units are refused. The [OpenMuse version inspected for R5](https://github.com/DominiqueMakowski/OpenMuse/blob/a9be252188321e269537eabf609bc207be293f8c/OpenMuse/stream.py#L199-L202) publishes labels alone. That outlet needs publisher-side unit metadata verified against the decoder before use.
- Timestamps must use the local LSL clock. The adapter rejects gaps over 1.5 sample periods, intervals under half a period, more than 20 ms of block drift, late blocks over 500 ms old and timestamps more than 10 ms ahead. No interpolation repairs a gap. Each channel must vary by at least 0.5 µV per half-second block and stay below 2 mV in absolute value. These are uncalibrated signal checks. They cannot measure electrode impedance.

## Engine API

```python
from noha.live import open_stream

with open_stream(selected_name) as stream:
    window = stream.read(2)
    captured_at = stream.captured_at
    next_window = stream.read(2, fresh=False)
```

`read` accepts half-second increments through 60 seconds and returns contiguous float64 volts in AF7, AF8, left temporal, right temporal order at 160 Hz. A fresh read flushes queued samples and discards any in-flight pre-prompt samples. For a 4.5-second challenge, use one fresh read or three 1.5-second slots with only the first fresh. Continuous checks should use the last-sample monotonic `captured_at` and keep enforcing the presence deadline. Never treat a blink as a new identity match. On `LiveError` invalidate the challenge, lock the session and require explicit reselection.

The [MNE-LSL inlet](https://mne.tools/mne-lsl/stable/generated/api/mne_lsl.lsl.StreamInlet.html) provides raw chunks with their timestamps. The adapter copies selected channels and applies [polyphase resampling](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.resample_poly.html) independently to each completed block. Check edge artifacts and contact thresholds with consented hardware before drawing any performance conclusions.

## Local proof

Run `make auth-live` in a terminal. This installs the pinned optional dependencies if needed. Consent and the exact outlet name are required before discovery. Rest with eyes open for a 60-second enrollment. Press Enter for a separate 20-second verification, then follow three consecutive 1.5-second blink prompts. The acquisition process rejects gaps and delayed input. A successful trial verifies a one-time local ML-DSA proof against the enrollment commitment and terminates. It never sends this proof or any readings to Stellar. The device factor, template, and signing credential exist only for this process. There is no saved identity to recover or delete afterward.

The detector has no headset validation. A live capture can fail even on the correct wearer. No test of the public dataset establishes who is on the other side of an LSL outlet.

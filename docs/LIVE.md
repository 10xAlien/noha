# Local headset proof

Noha reads one explicitly selected LSL stream and verifies a one-time local ML-DSA-44 proof. Raw EEG stays in the engine process. The browser can request one fixed local review. The headset path has no network payment operation.

An LSL publisher can forge timestamps, samples and metadata. The [wake estimates](../ml/AWAKE.md) use labeled public recordings. The acquisition and signing flow has synthetic device tests. Physical Muse S Athena behavior remains unmeasured. Keep this experiment isolated from funds.

## Awake to sign

1. With consent, connect a local outlet. Wait for good contact at AF7, AF8, TP9 and TP10. Start enrollment and rest with eyes open for 60 seconds. Noha builds a session-only reference, a device factor and a sealed credential from this reading.
2. Every two seconds, the monitor checks two distinct 30-second windows of frontal EEG. Both must indicate wakefulness. A drowsy, asleep or uncertain estimate blocks enrollment completion and cancels a pending approval. Signal quality and identity still require all four channels.
3. Review the local intent. The monitor collects 20 new seconds of EEG, comparing the latest 12 seconds at seconds 16, 18 and 20 and the full 20 seconds at the final check. These correlated comparisons form a single identity decision. The live encoder uses the local same-session protocol. Public cross-day replay uses separate encoders.
4. Follow three consecutive 1.5-second cues. Blink once or twice as shown. The response must match the random pattern and the current request within six seconds. Deliberate blink samples stay out of the identity and wake windows. Three failed challenges trigger a 30-second cooldown.
5. Confirm within 60 seconds. Confirmation consumes the candidate once, recovers the signing key inside the vault and verifies the signature against the enrolled public-key commitment. Cancellation, expiry or a wrong digest clears the pending candidate. Continued identity and wake checks can shorten this interval.

Stop clears the in-memory session. The monitor checks signal quality every half second and revokes the session on lost contact during enrollment or approval, stream failure, repeated sample blocks or 1.25 seconds without a fresh block. A locked session needs a new connection. The repeated-block guard catches literal copies within a session. A changed replay can evade it.

## Verify without a headset

From the repository root, install the optional dependency group and run the tests.

```sh
uv sync --frozen --group replay --group live
.venv/bin/pytest -q services/neuro/tests/{test_live,test_live_api,test_awake}.py
PYTHONPATH=services/neuro .venv/bin/python services/neuro/tests/test_live.py
```

Pytest uses fake inlets and optional local public datasets. The last command explicitly opens a synthetic outlet on the local machine. A random session and source name isolate the fixture. Its inlet guard checks the exact source and outlet UID before connecting. The test exercises three continuous 1.5-second reads of simulated 256 Hz waves. It requires local socket access and saves no samples.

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

## Separate terminal identity experiment

Run `make auth-live` in a terminal. This installs the pinned optional dependencies if needed. Consent and the exact outlet name are required before discovery. Rest with eyes open for a 60-second enrollment. Press Enter for a separate 20-second verification, then follow three consecutive 1.5-second blink prompts. The acquisition process rejects gaps and delayed input. A successful trial verifies a one-time local ML-DSA proof against the enrollment commitment and terminates. It never sends this proof or any readings to Stellar. The device factor, template, and signing credential exist only for this process. There is no saved identity to recover or delete afterward.

The terminal trial checks identity and blink response. Use the browser flow for the additional wake gate and explicit final confirmation.

## Browser session

From the repository root run `make live` or choose a free pair of ports with `NOHA_INSTANCE=7 make live`. The latter opens [the headset console](http://localhost:3007/live). The service binds to IPv4 loopback and starts with discovery off. Enter the exact outlet name, read the consent notice and select **Connect headset**. Follow the contact indicators and the enrollment, verification and blink prompts. Choose **Sign 1.00 local XLM** to confirm the fixed Ada instruction once. No testnet account is connected in this mode.

The [loopback service](../services/neuro/noha/live_api.py) requires a local origin and a random tab identifier. A second tab cannot access the active session. The page stops on visibility loss or navigation. The service expires an abandoned session after five seconds without a poll. Explicit stop clears the session. Run in a trusted browser on a trusted device. Origin checks and a tab identifier do not authenticate local processes.

The journal at `.cache/live/transactions.md` records request time, fixed local amount, outcome and digest. The API accepts neither a caller-selected digest nor arbitrary recipient details. The server checks the enrolled commitment and ML-DSA signature over the reviewed instruction plus a fresh nonce. The browser receives the public digest after verification.

# Local headset wallet

Noha reads one explicitly selected LSL stream. Each review signs the chosen recipient and amount with ML-DSA-44 and produces a downloadable receipt. The headset wallet starts each session with 100.00 simulated XLM. It has no network payment operation. The engine processes the EEG locally and sends status and payment details to the browser.

An LSL publisher can forge timestamps, samples and metadata. The [wake estimates](../ml/AWAKE.md) use labeled public recordings. The acquisition and signing flow has synthetic device tests. Physical Muse S Athena behavior remains unmeasured. Keep this experiment isolated from funds.

## Muse S Athena on the host

1. Use the [native development tools](../AGENTS.md#run-and-test) on the computer with Bluetooth. Run `make setup`, then `make live` to install the locked headset dependencies and start the console. Stop Docker first if it occupies ports 3000 and 8787.
2. With consent, connect the headband over Bluetooth using a local Muse-compatible LSL publisher. Verify its [channel names, units and timing](#before-any-live-session). A publisher omitting units requires [explicit calibration settings](#verified-muse-outlet-without-unit-metadata).
3. Open the printed `/live` URL. Enter the exact stream name, accept the processing notice and select **Connect headset**. Look for **LIVE** during acquisition. Follow the [enrollment and approval steps](#awake-to-sign).

The Docker wallet replays [recorded data](datasets.md#docker-replay) in the browser. It needs no engine, Bluetooth or LSL publisher.

## Offline launcher

With dependencies already installed, run `make live-local`. This starts only the loopback UI and engine and performs no package installation. If the live dependencies are in a separate virtual environment, pass its executable directory as `PY`, for example `make PY=.cache/live-deps/bin live-local`. Use a local LSL publisher. The engine waits for consent before connecting.

To start from the paired wallet, run `make wallet-local` with the replay recordings, live dependencies and local contract build dependencies cached. Open the private link printed by the launcher and choose **Use a live headset** from Authentication or the locked Security screen. Stay in the same tab. The two modes have separate signers, balances and recordings. The [Guarded contract check](GUARDED_LOCAL.md) runs on the replay path. Neither path sends a network payment in this launcher.

### Check the setup before connecting

Run `make live-check` from the repository root with the same shell variables as the live launcher. The check and `make live-local` use `.cache/live-deps/bin` when the isolated live environment is present and `.venv/bin` otherwise. Set `PY` on the make command line to choose another environment. With the default environment, the equivalent Python command is below.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m scripts.live_check
```

The check compares ten live package versions with `uv.lock`, verifies the identity and headband wake model hashes, and inspects permissions on the optional vault directory. It uses unbound MNE-LSL metadata and four synthetic half-second blocks to test channel mapping, voltage conversion, sample timing and resampling to 160 Hz. It never discovers streams, opens a socket, reads a headset, creates a vault, accesses the Keychain or signs a request. A pass describes the supplied configuration. Confirm the physical device, actual units and signal quality separately with consent.

The default example uses `TP9,AF7,AF8,TP10` at 256 Hz with declared microvolts. Supply the publisher's labels in their original order. Column numbers in the result start at one. Use one unit for every channel or a comma-separated list. This example includes an auxiliary channel.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m scripts.live_check \
  --channels 'TP9,AF7,AF8,TP10,AUX' --units 'uV,uV,uV,uV,none' --rate 256 --json
```

For a [verified unitless Muse outlet](#verified-muse-outlet-without-unit-metadata), set both variables below in the launcher shell and pass `--name 'Exact outlet name' --units absent`. The check tests that the selected name matches the configured one. It cannot determine the voltage offset from synthetic samples. Any failed check returns a nonzero exit status.

## Awake to sign

1. With consent, connect a local outlet. Wait for good contact at AF7, AF8, TP9 and TP10. Start enrollment and rest with eyes open for 60 seconds. Noha builds a reference, a device factor and a sealed credential from this reading. The default mode keeps them in memory until the session ends.
2. Once 60 seconds are available, the monitor checks two consecutive 30-second windows of frontal EEG every two seconds during normal capture and again at the end of each reading. Both windows must indicate wakefulness. Signal quality and identity require all four channels. Drowsy, asleep and unknown decisions block enrollment completion, cancel pending reviews and revoke saved unlock grants.
3. In **Headset wallet**, choose Ada, Leo, Orbit Books or a valid Stellar G address. Enter a positive amount with up to two decimal places within the displayed balance. Select **Approve with your mind**. The monitor collects 20 new seconds of EEG, comparing the latest 12 seconds at seconds 16, 18 and 20 and the full 20 seconds at the final check. These correlated comparisons form a single identity decision. The live encoder uses the local same-session protocol. Public cross-day replay uses separate encoders.
4. Follow three consecutive 1.5-second cues. Blink once or twice as shown. The response must match the random pattern and the current request within six seconds. The monitor checks wakefulness every half second during these cues and while awaiting confirmation. Prompted blinks enter the wake history and stay out of the identity template. Three failed challenges trigger a 30-second cooldown.
5. Review the amount and resolved address. Choose **Sign** with the displayed local XLM amount within 60 seconds. Confirmation consumes the candidate once, recovers the signing key inside the vault and verifies the signature against the enrolled public-key commitment. Expiry, lost contact, identity mismatch or loss of wakefulness can close the review earlier. An incorrect confirmation ID cannot authorize it.
6. Choose **Download receipt** before leaving the tab or starting another review. Each verified instruction reduces the session balance. Stopping the session resets that balance, including when you keep an encrypted enrollment.

Stop clears the in-memory session. The monitor checks signal quality every half second and revokes the session on lost contact during enrollment or approval, stream failure, repeated sample blocks or 1.25 seconds without a fresh block. The [wake gate](../ml/AWAKE.md) also rejects nearly identical or inverted channels, sudden changes in gain and signal faults spanning adjacent windows. A locked session needs a new connection. The repeated-block guard catches literal copies within a session and exact enrollment blocks after a saved enrollment is reopened. A changed or shifted replay can evade it.

## Return to the same signer on another day

On macOS, use a private directory outside the checkout for the browser vault. Run these commands in the same shell. The directory must have a physical path without symlinks.

```sh
export NOHA_LIVE_VAULT_DIR="$HOME/.noha-headset"
mkdir -p -m 700 "$NOHA_LIVE_VAULT_DIR"
make live-local
```

1. Consent to live processing. When all four contacts are ready, select **Save an encrypted enrollment on this Mac for future sessions** and enroll. Copy the full public commitment. A new enrollment allows one review to start within 60 seconds.
2. Stop the session. On a later date, launch with the same directory and connect with fresh consent. Check that the displayed commitment matches. Noha requires the original electrode layout, sample rate and model files. It gathers 60 seconds of new EEG for the awake and contact checks. The stored reference cannot authorize a review on its own.
3. Select **Unlock with EEG**. A fresh 20-second identity check and three blink cues must recover the enrolled signing key. The engine signs and verifies a random unlock challenge internally, then clears the candidate. A successful unlock allows one review to start within 60 seconds. Loss of wakefulness cancels this permission.
4. Review a recipient and amount. Signing takes another independent 20-second reading and new blink cues. Confirm the current request. A rejected or expired review requires a new unlock. The unlock itself makes no payment and produces no transaction receipt.

After a restored vault verifies the unlock signature, Noha makes a second reference in memory for the next review. It combines 90% of the original enrollment direction with 10% of the verified unlock direction, then normalizes the result. Each identity check during the review and while confirmation waits must pass against both references. The extra check can reject a reading. It cannot override the original check or recover the signing key. The vault still requires the fresh review reading.

The second reference expires with the unused unlock or the review. Cancellation, loss of wakefulness or a session reset also clears it. Each new unlock starts from the unchanged enrollment. Noha never writes the second reference to disk or sends it to the browser.

The engine stores a sealed credential, device factor, derived reference, model and sensor binding, and fingerprints of the enrollment blocks in an AES-GCM encrypted file under `live-v1`. The Mac Keychain holds the encryption key and expected file digest. Missing or changed saved state blocks use. Keep this directory separate from replay data and protect the macOS account. Anyone who controls the running engine or can access both the Keychain and saved file can read the derived reference. Noha saves neither raw EEG nor a reusable unlock decision.

To erase the enrollment, stop the engine, set the same environment variable and substitute the full 64-character commitment below. Erasure invalidates the Keychain entry and removes the encrypted file. This action cannot be undone. Omit `NOHA_LIVE_VAULT_DIR` at startup for an in-memory session.

```sh
PYTHONPATH=services/neuro .venv/bin/python -m noha.live_vault --erase FULL_COMMITMENT
```

The restart tests use synthetic waveforms, a simulated clock, a test key store and a controlled wake decision. They exercise real credential recovery, ML-DSA verification and the local HTTP flow. They establish no physical cross-day recognition rate. The live encoder and the public multi-day Muse benchmark have separate operating points.

## Verify without a headset

The [earlier live test journal](LIVE_V5_TESTS.md) lists the fixed Ada requests used in that run. The [payment tests](../services/neuro/tests/test_live_api.py) also cover selectable recipients, amounts and receipt verification.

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
- By default, each selected channel must declare V, mV, uV, µV, μV or a spelled-out voltage unit. Numeric codes and missing units are refused.
- Timestamps must use the local LSL clock. The adapter rejects gaps over 1.5 sample periods, intervals under half a period, late blocks over 500 ms old and timestamps more than 10 ms ahead. The 20 ms drift limit applies to individual reads and accumulates across continuous half-second reads for up to a minute. A fresh prompt discards previously consumed timestamps. No interpolation repairs a gap. Each channel must vary by at least 0.5 µV per half-second block and stay below 2 mV in absolute value. These are uncalibrated signal checks. They cannot measure electrode impedance.

### Verified Muse outlet without unit metadata

The [inspected OpenMuse publisher](https://github.com/DominiqueMakowski/OpenMuse/blob/a9be252188321e269537eabf609bc207be293f8c/OpenMuse/stream.py#L199-L202) supplies channel labels alone. If you have independently verified that your publisher outputs **microvolts**, set the exact outlet name and its documented zero point together. For a centered stream, use the following command after replacing the name.

```sh
NOHA_LIVE_MUSE_UV='Exact outlet name' NOHA_LIVE_MUSE_ZERO=0 make live-local
```

Set `NOHA_LIVE_MUSE_ZERO=825` only for a verified 0–1650 µV stream with zero at 825 µV. Noha subtracts the specified offset before resampling. It refuses readings at either rail, or a half-second channel median more than 250 µV from the selected zero. These checks catch gross scale and offset errors. The software cannot infer the publisher’s calibration.

This opt-in requires that exact local name, a 256 Hz rate, AF7, AF8, TP9 and TP10, and absent unit fields on all four selected channels. Partial or conflicting units, alternate electrode sites and other outlet names stop acquisition. An enrollment created in this mode requires the same voltage convention on later visits. Omit both variables for normal typed outlets.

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

From the repository root run `make live-local` or choose a free pair of ports with `NOHA_INSTANCE=7 make live-local`. The latter opens [the headset console](http://localhost:3007/live). The service binds to IPv4 loopback and starts with discovery off. Enter the exact outlet name, read and accept the processing notice and select **Connect headset**. Saving a new enrollment requires separate storage consent. Connecting alone never starts a review.

The [loopback service](../services/neuro/noha/live_api.py) requires an allowed local origin and a fresh tab identifier in `X-Noha-Session`. One tab owns the headset session. Hiding or leaving the page requests a stop. The service ends an abandoned session after five seconds without a poll. Explicit stop clears the session.

The standalone console posts to `/live`. In the paired wallet, `/live?wallet=1` sends commands to `/headset/live` and includes the launcher's random `X-Noha-Pairing` value. The browser moves this value from the private URL fragment into session storage and removes the fragment. Keep the terminal and URL private. A new launcher run creates a new pairing value. Use a trusted browser and host. Pairing grants access to the local service and cannot authenticate the EEG publisher or establish physical presence.

## Local receipts and journal

The [instruction](../services/neuro/noha/live_payment.py) binds the enrolled commitment, contact or G address, resolved address, XLM amount in stroops, timestamp and fresh nonce to the `offline-headset-v2` scope. The engine supplies the instruction digest as `proofId` after identity and blink verification. The browser checks the returned details against the draft and echoes that ID once. The engine verifies the expected signer and ML-DSA-44 signature before returning the signed receipt.

To verify a downloaded JSON file independently, substitute its path and the 64-character signer commitment copied at enrollment.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m noha.receipt /path/to/receipt.json --commitment FULL_COMMITMENT
```

The verifier checks the public key against the supplied commitment, validates the recipient, recomputes the instruction digest and verifies the signature. Without `--commitment`, it trusts the signer identified inside the file. The receipt proves a local signature. It provides no Stellar ledger result.

The journal at `.cache/live/transactions.md` records the UTC time, recipient, amount, outcome and digest for requested reviews and their verified, refused or cancelled outcomes. Protect both the journal and downloaded files. They can reveal transaction details. Erasing an enrollment leaves them intact.

# Sign from a return recording

Run `make demo` to open the [Neural Console](http://localhost:3000). The **REPLAYED** vault signs locally with ML-DSA-44. The balance and transfer are simulated. A stored recording can be played again. This flow demonstrates key recovery across visits without establishing live presence.

## Try the public recordings

1. Choose **Enroll with EEG → Enroll vault** with participant **46**. The engine uses the first minute of eyes-open and eyes-closed rest from each of two first-day sessions. It seals one signing key before it reads any return data.
2. Choose **Unlock vault** with the same participant and **Minute 4** of session 3, recorded about a month later. The engine uses this reading to recover the key, sign a fresh challenge and verify against the enrolled public-key commitment.
3. Choose **Send**, review the recipient and amount and select **Approve with your mind**. Use **Minute 5** for a separate recovery and signature. Download the receipt to check the signing key and instruction.
4. To exercise a refusal, lock the vault and select participant **45** against the enrollment for 46. To exercise backup recovery, restore the vault, then unlock again with a return recording.

The demonstration pair was selected after running the public data. In eight additional enrollments of 46 with independently randomized credentials, each of the five return readings verified. Participant 45's readings 4 and 5 failed on the same credentials. Replaying the same pair measures repeatability on those files. The [cohort results](metrics.md) include failed enrollments and other-person signatures.

The [loader](../data/visits.py) checks each downloaded byte range against the [pinned manifests](../data/README.md#additional-minutes-for-cross-day-authentication). It requests about 29 MB for the first-day sessions and 15 MB per uncached later reading. OpenNeuro supplies laboratory cap channels AF7, AF8, TP9 and TP10 at 500 Hz. Processing converts microvolts to volts and resamples each minute independently at 160 Hz.

## Verify a receipt

**Download receipt** saves a JSON file after an unlock, payment or reissue. In Security or Manage vault, copy the full 64-character signer commitment. Verify a download using the signer you recorded at enrollment.

```sh
make verify-receipt FILE="$HOME/Downloads/receipt.json" COMMITMENT="${SIGNER:?Set SIGNER to the enrolled commitment}"
```

Replace the filename with the downloaded name and set `SIGNER` to your saved value. Omitting `COMMITMENT` checks the signature against the included key only. The receipt contains the public signer key, payment details, a random nonce, the unlock digest, expiry and the return reading number. Keep it private. A successful verification confirms the signed instruction. The balance lives in the replay service. [Journal](REPLAY_TRANSACTIONS.md)

## Keep the vault or add a passkey

The default vault survives page reloads and ends when the engine stops. For a persistent Mac session, choose a private directory outside the repository. Start with the same path each time. Use separate paths for personal and public visits.

```sh
NOHA_VAULT_DIR="$HOME/noha-public-vault" make demo
```

The engine saves an encrypted snapshot and keeps its key and snapshot hash in the macOS Keychain. It starts locked after a restart. **Restore backup** rebinds the credential to a new device key using the ML-KEM envelope held by this session. Both pieces share one storage boundary. This operation cannot recover a lost directory or Keychain item. **Reissue credential** checks a return reading and refreshes the gate and backup for the same signer. **Replace vault** creates a new signer and resets the local wallet.

To enable the second factor, open [Security](http://localhost:3000/?view=security) in an unlocked replay session. Choose **Add passkey**. The browser asks for user verification. Once registered, an amount above 100 XLM requires both the EEG reading and a WebAuthn assertion over the same digest. The policy survives restore and reissue. A passkey registered in an in-memory session can remain on the authenticator after that session ends.

## Use two of your own visits

Use consented, trusted recordings on one computer. Gather one eyes-open and one eyes-closed resting recording per day. Each file needs at least **120 seconds**. The importer uses the first two minutes, splits them into two disjoint readings and pairs the corresponding minutes of both conditions. The second visit must have a later calendar date. Use the same electrode montage, reference and recording protocol on both days.

Run `make setup` once, then prepare your files from the repository root. Replace the example dates and paths with yours. Choose a new private output directory outside the checkout.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m scripts.prepare_recordings \
  --enroll 2026-10-10 "$HOME/eeg/open-1.edf" "$HOME/eeg/closed-1.edf" \
  --later 2026-11-12 "$HOME/eeg/open-2.edf" "$HOME/eeg/closed-2.edf" \
  --output "$HOME/noha-visits"

NOHA_RECORDINGS="$HOME/noha-visits" make demo
```

- **EDF, BDF or FIF** files must label four EEG channels AF7, AF8, TP9 and TP10. MNE supplies calibrated volts. Confirm channel calibration in the original files.
- **CSV** needs the header `AF7,AF8,TP9,TP10` and one row per sample. Specify the actual sample rate and unit, for example `--csv-rate 256 --csv-units uV`. The importer accepts V, mV and uV.
- Use a whole-number sample rate between 128 and 1024 Hz. The importer rejects nonfinite values, missing channels, recordings shorter than two minutes and samples at or above 1 mV in absolute value.
- The engine accepts only the configured local source. Choose **Reading 1** to unlock and **Reading 2** to sign. Receipts use slots 4 and 5 for these two readings. These slots correspond to minutes 4 and 5 only in the public dataset.
- The vault runs in memory by default. On macOS, set `NOHA_VAULT_DIR` to a separate private vault directory to keep the encrypted vault across restarts with a Keychain device factor. Use a different vault for each recording source.

### Privacy and file integrity

The output directory contains sensitive EEG in **unencrypted** files. Keep it outside cloud sync, source control and shared folders. The importer writes a private directory with mode `0700` and three files with mode `0600`. The engine requires an absolute physical path, refuses symlinks and requires owner-only access. It reads filenames from the fixed format. The browser receives derived variation and band power after a successful operation. It cannot select a filesystem path or retrieve raw samples through the vault.

The manifest contains the two operator-declared dates, SHA-256 digests, channel order, sample rate, unit and format version. Each binary file, `enrollment.f32` or `later.f32`, contains little-endian float32 volts in C order with shape `(2, 2, 4, 9600)`. The axes are reading, condition (open then closed), electrode and sample. The reader checks both files for exact repeated four-second blocks and overlapping slice boundaries. The manifest is pinned in memory after its first successful read. These checks detect accidental data reuse and changes. A person controlling the recording source can fabricate samples or dates.

## Verify the model

[Wang et al., OpenNeuro ds004148](https://openneuro.org/datasets/ds004148/versions/1.0.1) supplied the public data under [CC0](https://s3.amazonaws.com/openneuro.org/ds004148/dataset_description.json). The [pinned JSON model](../ml/models/joint-v1.json) contains six shared linear projections from the [joint encoder](../ml/JOINT.md). Participants 01–32 supplied development data. Calibration used 33–44. The public selector covers 45–60. The [fixed cutoff](../ml/eval/sealed.py) matches `make auth-crossday` and stays inside each sealed credential.

The [reader](../services/neuro/noha/recordings.py) requires at least ten clean four-second intervals out of fifteen, aligned across both conditions. Failure to recover a key leaves the approval unsigned. For an unusable reading, choose another interval or capture a fresh recording. The model's laboratory measurements do not establish performance on a personal headset.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m ml.train.export_joint --check
NUMBA_NUM_THREADS=1 .venv/bin/pytest -q services/neuro/tests/test_recordings.py services/neuro/tests/test_private_replay.py
```

The rebuild downloads about 937 MB of public training recordings on first use and checks every coefficient within numerical tolerance. Use `--output /path/to/new.json` in place of `--check` to export a separate copy. Normal browser use loads the installed model after verifying its SHA-256 digest. It caches shared projections only. Return embeddings, helpers and EEG samples stay out of the model file.

## Private route test journal

The [offline API test](../services/neuro/tests/test_private_replay.py) uses synthetic CSV files and an isolated, in-memory vault. Each run creates a temporary Markdown journal with the unlock and payment digests. There are no Stellar submissions.

| Operation | Result | Local XLM |
| --- | --- | ---: |
| Enroll and restore from ML-KEM backup | Same public-key commitment | 500.00 |
| Unlock with the first return reading | Challenge verified | 500.00 |
| Sign 7.25 XLM to Ada with the unlock reading | Reuse refused | 500.00 |
| Sign 7.25 XLM to Ada with the second reading | ML-DSA signature verified, one debit | 492.75 |

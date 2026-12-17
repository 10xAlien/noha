# Sign from a return recording

This guide covers native OpenNeuro replay and local file imports. For Docker with Muse 2, see the [quick start](../README.md) and [dataset guide](datasets.md).

Run `make setup`, then `make demo-native` from the repository root. The [Neural Console](http://localhost:3000) opens in **REPLAYED** mode. Two first-day EEG readings seal a local ML-DSA-44 signer. One reading from a later visit unlocks it and another authorizes a payment. A stored recording can be replayed, so this exercise measures key recovery across visits.

Use `NOHA_INSTANCE=1 make demo-native` for [port 3001](http://localhost:3001) and engine port 8788. The default pair is 3000 and 8787.

## Guided setup

On the [home page](http://localhost:3000/site), **Play video** opens a two-minute film with captions and five chapters. Choose **Get started** there or [open setup](http://localhost:3000/?view=onboarding). Keep participant **46** for the public example or use [two of your own visits](#use-two-of-your-own-visits).

1. **Check signal** reads day one only. Public enrollment and two-session cap imports need 20 of 30 usable four-second intervals per reading. Short imports and each return check need 10 of 15. All four channels must pass in both eye conditions at the same time. The sensor rows show the lower count across the two readings for each channel.
2. **Enroll vault** seals the signer and creates an encrypted backup. Copy the signer commitment for independent receipt checks. **Test restore** rebinds the backup to a fresh device key and confirms the signer stayed the same.
3. **Unlock vault** checks a return recording. Choose **Minute 4** for the public example or **Reading 1** for local files. The engine recovers the key, signs a fresh challenge and verifies it against the saved commitment. A successful check opens a 90-second signing window.
4. Review your account, optionally add a passkey and choose **Continue**. Download the unlock receipt, open the console or choose a payment flow below.

Opening setup with an existing account takes you to the current vault. Expand **Manage vault** for recovery and reissue controls. Replacing a vault requires an active EEG unlock, including when replacement finishes. Enrollment, restoration and unlock run locally.

## Try the public recordings

For a shortcut from an empty console, choose **Enroll with EEG → Enroll vault** with participant **46**. The engine uses the first two minutes of eyes-open and eyes-closed rest from sessions 1 and 2. Choose **Unlock vault** with the same participant and **Minute 4** of session 3, recorded about a month later. To exercise a refusal, lock the vault and try participant **45** against that enrollment.

We selected this example after running the public data. In [eight prior mixed-model enrollments](../ml/COHERENCE.md#measurements) of 46, all five return readings verified. Participant 45’s readings 4 and 5 failed on the same credentials. See [cohort results](metrics.md) for the wider evaluation.

The [loader](../data/visits.py) checks each downloaded byte range against the [pinned manifests](../data/README.md#additional-minutes-for-cross-day-authentication). It requests about 59 MB for the first-day sessions and 15 MB per uncached later reading. OpenNeuro supplies laboratory cap channels AF7, AF8, TP9 and TP10 at 500 Hz. Processing converts microvolts to volts and resamples each minute independently at 160 Hz.

## Sign a local payment

Choose **Sign a local payment** after setup or **Sign a payment** in the console. Select a recipient, enter an amount and choose **Review**. Check the instruction, choose **Minute 5** or local **Reading 2** and select **Approve with your mind**. The engine verifies the signature before updating the simulated XLM balance. Download the receipt and [verify it independently](#verify-a-receipt).

## Sign on Stellar testnet

Native OpenNeuro replay with an in-memory vault offers **Open Stellar testnet** after setup and in the console. Use `NOHA_TESTNET=0 make demo-native` to hide this flow and disable its engine routes. With `NOHA_MUSE=1`, `NOHA_RECORDINGS` or `NOHA_VAULT_DIR`, the flow is off by default. Add `NOHA_TESTNET=1` to the same launch command to enable it. Testnet publishes the signer’s public key and signed transactions. The recordings stay on this device.

1. Unlock the vault and choose **Open Stellar testnet**. Check the signer and choose 0.01–1.00 test XLM. Select the fee payer or an existing testnet G address. **Create and fund** uses a Friendbot-funded testnet payer. Native replay generates a new payer and Docker reuses the key in `.noha/`. The payer deploys a smart account bound to your signer and deposits the reviewed amount.
2. Wait for the payment review. If prompted, choose **Refresh unlock** or **Unlock with EEG**, then **Unlock vault → Return to testnet**. Approval needs at least 30 seconds left in the signing window.
3. Check the full recipient address and amount. The unlock reading signs the heartbeat. Select a different, unused payment reading such as **Minute 5** or local **Reading 2**. **Approve with your mind** submits the heartbeat and then the signed payment to the reviewed recipient. For Muse, pair A and B from the same return date. The local wallet balance stays unchanged.
4. Keep the engine running through confirmation. **Network activity** links each transaction to Stellar Expert. **View payment** opens the ledger entry. **Download proof** saves the signed transaction envelopes. If a run stops, inspect the listed hashes before starting a new account.

Use `make verify-console FILE=proof.json` on a downloaded Stellar proof. See [browser verification](INTENT.md#browser-approval) for RPC checks. The SDK logs testnet activity to `deployments/transactions.local.md`. The [testnet journal](TRANSACTIONS.md) lists archived runs. The [local journal](REPLAY_TRANSACTIONS.md) covers simulated payments and signed local challenges.

## Verify a receipt

For passkey receipts, set the same `NOHA_INSTANCE` at verification as at signing. Browser assertions bind the localhost port.

**Download receipt** saves a JSON file after an unlock, payment or reissue. In Security or Manage vault, copy the full 64-character signer commitment. Verify a download using the signer you recorded at enrollment.

```sh
make verify-receipt FILE="$HOME/Downloads/receipt.json" COMMITMENT="${SIGNER:?Set SIGNER to the enrolled commitment}"
```

Replace the filename with the downloaded name and set `SIGNER` to your saved value. Omitting `COMMITMENT` checks the signature against the included key only. Keep local receipts private. A payment receipt includes the public signing key, instruction, nonce, unlock digest, expiry and reading number. This command verifies local receipts. Use the ledger links for Stellar testnet proofs.

## Keep the vault or add a passkey

The default vault survives page reloads and ends when the engine stops. For a persistent Mac session, choose a private directory outside the repository. Start with the same path each time. Use separate paths for personal and public visits.

```sh
NOHA_VAULT_DIR="$HOME/noha-public-vault" make demo-native
```

The engine saves an encrypted snapshot and keeps its key and snapshot hash in the macOS Keychain. It starts locked after a restart. **Restore backup** rebinds the credential to a new device key using the ML-KEM envelope held by this session. Both pieces share one storage boundary. This operation cannot recover a lost directory or Keychain item. **Reissue credential** checks a return reading and refreshes the gate and backup for the same signer. **Replace vault** creates a new signer and resets the local wallet.

To enable the second factor, open [Security](http://localhost:3000/?view=security) in an unlocked replay session. Choose **Add passkey**. The browser asks for user verification. Once registered, an amount above 100 XLM requires both the EEG reading and a WebAuthn assertion over the same digest. The policy survives restore and reissue. A passkey registered in an in-memory session can remain on the authenticator after that session ends.

## Use two of your own visits

Use consented, trusted recordings on one computer. Use FCz-referenced laboratory EEG. The file format cannot verify which reference the operator used. The [Muse 2 transfer test](../ml/INDEPENDENT.md#heroic-muse-2) recorded false acceptances. Keep wearable experiments separate.

For the short protocol, gather one eyes-open and one eyes-closed resting recording per day. Each file needs at least **120 seconds**. The importer uses the first two minutes, splits them into two disjoint readings and pairs the corresponding minutes of both conditions. The second visit must have a later calendar date. Use the same electrode montage, reference and recording protocol on both days.

Run `make setup` once, then prepare your files from the repository root. Replace the example dates and paths with yours. Choose a new private output directory outside the checkout.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m scripts.prepare_recordings \
  --enroll 2026-10-10 "$HOME/eeg/open-1.edf" "$HOME/eeg/closed-1.edf" \
  --later 2026-11-12 "$HOME/eeg/open-2.edf" "$HOME/eeg/closed-2.edf" \
  --output "$HOME/noha-visits"

NOHA_RECORDINGS="$HOME/noha-visits" make demo-native
```

For longer enrollment, add `--enroll-second OPEN CLOSED` with two more **120-second** files from a separate session on the first day. Noha uses a full two minutes per condition from each session. Add `--later-second OPEN CLOSED` to use separate recordings from the return date. This option takes the first **60 seconds** from each of the four return files. Either option works independently.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m scripts.prepare_recordings \
  --enroll 2026-10-10 open-1.edf closed-1.edf \
  --enroll-second open-2.edf closed-2.edf \
  --later 2026-11-12 open-3.edf closed-3.edf \
  --later-second open-4.edf closed-4.edf \
  --output "$HOME/noha-long-visits"

NOHA_RECORDINGS="$HOME/noha-long-visits" make demo-native
```

- **EDF, BDF or FIF** files must label four EEG channels AF7, AF8, TP9 and TP10. MNE supplies calibrated volts. Confirm channel calibration in the original files.
- **CSV** needs the header `AF7,AF8,TP9,TP10` and one row per sample. Specify the actual sample rate and unit, for example `--csv-rate 256 --csv-units uV`. The importer accepts V, mV and uV.
- Use a whole-number sample rate between 128 and 1024 Hz. The importer rejects nonfinite values, missing channels, short inputs and, by default, samples at or above 1 mV in absolute value.
- Use `--cap-offsets` only with calibrated FCz cap files that retain a DC offset. It preserves raw samples below 50 mV in absolute value. The engine subtracts the mean of each four-second interval, then enforces the same 1 mV limit, variation, step and dropout checks. Intervals with large transients fail. The flag does not change the credential cutoff.
- The engine accepts only the configured local source. Choose **Reading 1** to unlock and **Reading 2** to sign. Receipts use slots 4 and 5 for these two readings. These slots correspond to minutes 4 and 5 only in the public dataset.
- For [Mac persistence](#keep-the-vault-or-add-a-passkey), give each recording source its own private vault directory.

### Privacy and file integrity

The output directory contains sensitive EEG in **unencrypted** files. Keep it outside cloud sync, source control and shared folders. The importer writes a private directory with mode `0700` and three files with mode `0600`. The engine requires an absolute physical path, refuses symlinks and requires owner-only access. It reads filenames from the fixed format. The browser receives derived variation and band power after a successful operation. It cannot select a filesystem path or retrieve raw samples through the vault.

The manifest contains the two operator-declared dates, SHA-256 digests, channel order, sample rate, unit and format version. Each binary file, `enrollment.f32` or `later.f32`, contains little-endian float32 volts in C order with shape `(2, 2, 4, 9600)` for v1. With `--enroll-second`, the v2 enrollment file has shape `(2, 2, 4, 19200)` and the return shape stays the same. The axes are reading, condition (open then closed), electrode and sample. The reader checks both files for exact repeated four-second blocks and overlapping slice boundaries. The manifest is pinned in memory after its first successful read. These checks detect accidental data reuse and changes. A person controlling the recording source can fabricate samples or dates.

## Verify the model

[Wang et al., OpenNeuro ds004148](https://openneuro.org/datasets/ds004148/versions/1.0.1) supplied the public data under [CC0](https://s3.amazonaws.com/openneuro.org/ds004148/dataset_description.json). Participants 01–32 supplied development data. Calibration used 33–44. The public selector covers 45–60.

New public enrollments use the [weighted model](../ml/WEIGHTED.md) at a cutoff of 0.86. Imported cap recordings use the [Dortmund protocol](../ml/INDEPENDENT.md), with a cutoff of 1.35. Both import formats use Margin for each return reading. Two-session enrollment uses Extended to combine first-day intervals. All models combine the [six joint projections](../ml/models/joint-v1.json) with [eight additional projections](../ml/models/mixed-v1.json) that capture spectral shape, phase and relationships between channels. The [reader](../services/neuro/noha/recordings.py) verifies both file hashes. The authenticated cutoff in each credential selects a single model. Existing joint and mixed credentials keep their original model through restore and reissue. A failed match leaves the approval unsigned.

```sh
export PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m ml.train.export_mixed --check
.venv/bin/pytest -q services/neuro/tests/test_enrollment_preview.py services/neuro/tests/test_recordings.py \
  services/neuro/tests/test_private_replay.py services/neuro/tests/test_mixed.py
make eval-weighted
```

The rebuild downloads missing public training files and checks both sets of coefficients within numerical tolerance. The browser flow loads the installed projections directly. `make eval-weighted` writes aggregate recovery and other-person attempt counts to `ml/metrics/weighted.local.json`.

## Private route test journal

Run `make eval-imported` to test the [longer import through the wallet API](IMPORTED_TRIAL.md) with 24 public participants. It uses separate temporary directories and writes a new Markdown journal under `.cache/imported-study/`.

The [offline API test](../services/neuro/tests/test_private_replay.py) uses synthetic CSV files and an isolated, in-memory vault. It checks all four combinations of short or long enrollment and contiguous or separate return files. Each case creates a temporary Markdown journal with the unlock and payment digests. There are no Stellar submissions.

| Operation | Result | Local XLM |
| --- | --- | ---: |
| Enroll and restore from ML-KEM backup | Same public-key commitment | 500.00 |
| Unlock with the first return reading | Challenge verified | 500.00 |
| Sign 7.25 XLM to Ada with the unlock reading | Reuse refused | 500.00 |
| Sign 7.25 XLM to Ada with the second reading | ML-DSA signature verified, one debit | 492.75 |

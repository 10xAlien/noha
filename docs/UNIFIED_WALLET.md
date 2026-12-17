# Local wallet

The paired wallet runs on loopback. Replay uses public Muse S recordings, ML-DSA-44 signatures and a compiled Stellar smart account on an isolated ledger. The headset tab signs a separate local instruction after explicit consent. These paths have separate credentials and balances. Neither submits to Stellar.

## Start

Use the repository's Node version, Corepack, Python 3.12 and the existing replay and live dependencies. The local launcher uses the combined installation or the separate cached live environment. It needs the [UNIVERSE recordings](../ml/WEARABLE_DATES.md), including the Lab 1, Lab 2 and Wild prefixes, the [pinned Stellar CLI archive](GUARDED_LOCAL.md) and cached Rust dependencies. The launch commands use local files. Missing inputs stop startup.

```sh
make live-check
make wallet-local
```

The launcher opens Authentication at localhost:3000. It generates a fresh pairing secret, passes it in a URL fragment and removes the fragment when the tab loads. Keep the terminal and link private. A fresh tab needs that launch link. The engine validates the origin and pairing on wallet, receipt, headset and WebSocket access. Ctrl-C stops both processes. The default wallet lives in memory. The default launcher leaves external network payments disabled.

If another app occupies port 3000 or 8787, run `NOHA_INSTANCE=45 make wallet-local` to use ports 3045 and 8832. The contract pins WebAuthn to localhost:3000. Use that origin for payments taking the daily total above 100 XLM. Alternate instances refuse these payments.

## Two dates, one signer

1. Select **Get started**. Choose **117**. **Check signal** looks for enough clean EEG in two separate halves of Lab 1. **Enroll vault** seals the signer and prepares its backup. Record the signer commitment separately.
2. On **Unlock with a later recording**, try participant **101**. Check that the vault stays locked. Return to **117**. Use **Field · A**. A successful unlock lasts up to 90 seconds.
3. Select **Sign a local payment**, choose Ada and enter **25**. Review and approve with **Field · B**. Download the receipt. The simulated balance moves from 500 to 475 XLM. Another payment requires another unlock.
4. In **Security**, choose **Freeze spending**. This cancels the pending agent request. Open **Attack Lab** and run the contract checks. The original payment verifies. Missing heartbeat, 91-second heartbeat, changed amount and duplicate transfer all fail. Rechecks leave the wallet unchanged.
5. In **Security**, restore the backup, choose **Lab 2 · A** and unlock. Close the dialog and **Resume spending**. Review another **2 XLM** and approve with **Lab 2 · B**. Verify the same signer and a 473 XLM balance. Restoring a backup keeps the spending freeze in place until explicitly resumed.

Participants **101**, **117** and **123** completed all four readings in the [five-run study](../ml/MUSE_V7.md) and in the [local payment tests](UNIFIED_TRANSACTIONS.md). The initial roster includes all 22 field participants. Participant 112 has only the field return. Short signals and mismatched visits stop before a payment can complete.

Each sign uses the other half of the selected visit. The source reader checks the pinned recordings. An optional SHA-256 checked cache of public reference features under `.cache/` speeds repeat launches. It excludes the current wearer's visits during selection. The first calibration may take tens of seconds. The [portable archive](PORTABLE.md) retains the account's pairing and Guarded requirements.

## Live headset

Select **Use a live headset** from Authentication or Security. Check the outlet, give consent and follow the [headset guide](LIVE.md). A headset session starts with 100 simulated XLM. Confirmation checks the signer, contact, wake estimate, fresh challenge, address, amount and expiry. The monitor checks each half-second block during the blink challenge and confirmation. Signal loss or a non-awake decision cancels the review. Return to replay to access the public-recording wallet.

The physical Muse S Athena and the real macOS Keychain require separate verification. The [wake study](../ml/AWAKE.md) found low acceptance on awake recordings. The headband replay does not certify wakefulness. A recording can be copied. Public replay credentials are for demonstrations.

## Verification

```sh
make build
NOHA_PRODUCTION=1 NOHA_BROWSER=chrome make test-wallet-local
NOHA_BROWSER=chrome make test-wallet-passkey
make guarded-lifecycle
NOHA_TEST_PERSONAL=1 NUMBA_NUM_THREADS=1 PYTHONPATH=services/neuro:. \
  .venv/bin/pytest -q services/neuro/tests/test_personal_replay.py
make eval-muse-v7
make eval-muse-v7-repeat
make eval-awake-local
```

The passkey test uses a virtual CTAP2 authenticator and loopback port mapping in an isolated Chrome profile. The contract verifies the registered origin. The lifecycle test uses disposable software factors. See [contract evidence](GUARDED_LOCAL.md) and the [transaction journal](UNIFIED_TRANSACTIONS.md) for the distinction between a payment and a verification run.

To verify a downloaded receipt, supply its file location and the independently recorded signer commitment.

```sh
PYTHONPATH=services/neuro:. .venv/bin/python -m noha.receipt "$FILE" --commitment "$COMMITMENT"
```

Local replay writes Markdown to `.cache/replay-transactions/`. The host records the original and every recheck in `.cache/guarded/local.md`. Keep receipt JSON, raw recordings, pairing URLs, recovery codes and secret material private.

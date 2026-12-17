# Move a replay vault

1. Open **Security** after a successful EEG unlock. Choose **Export encrypted backup → Download backup**. Save the 64-character recovery code somewhere separate from the `.noha` file. Closing the dialog clears the displayed code.
2. Open an empty engine with the same recording source. For example, `NOHA_INSTANCE=7 NOHA_MUSE=1 make demo-native` starts a separate in-memory Muse vault. Go to **Security → Import encrypted backup** and supply the file and code on that device.
3. Compare the signer with the one you saved at enrollment. Unlock with a later reading. Use a different reading to sign a payment. A registered passkey still needs to be available to authorize payments above the local passkey limit.

The code encodes 32 random bytes. The engine encrypts the portable snapshot with AES-256-GCM using a fresh 12-byte nonce and a versioned domain. The snapshot includes the ML-KEM recovery material and the inner EEG-protected credential, local activity, passkey registration and public receipts. It excludes raw recordings, device keys, the original device ciphertext and the active signing window. The browser handles the file and code in one trusted local tab. The journal records only the operation and outcome.

Import requires an empty vault, the same recording source and an authenticated archive. The engine creates a new device key, reseals the recovered credential and issues fresh backup material. A changed file or code fails before the vault changes. The engine rejects overwrite. A passkey's private key stays with the authenticator.

## Delete local state

Export a fresh backup after a payment, an agent or passkey change, or a credential reissue. Unlock, select **Delete local vault**, and type `DELETE`. This clears the in-memory wallet and invalidates a persistent snapshot's protected key before removing the current ciphertext and its decryption entry. A stale writer cannot delete a newer snapshot. Finish an active Stellar review first.

## What the same installation remembers

Before deletion, the [session store](../services/neuro/noha/vault/session_store.py) saves an opaque checkpoint for the signer. It covers the inner EEG credential, recording owner, wallet balances, spending day, activity, limits, merchant permissions, pending orders, agent revocation, passkey registration and counter, failed readings and retry deadline. It excludes temporary unlock proofs and the random device and recovery wrappers. A backup with the same state still works after a fresh unlock or device rewrap. The engine refuses an older state with HTTP 409. Replacing an enrollment retires the previous signer on that installation, even after deleting the replacement.

With protected storage, each checkpoint occupies a separate Keychain item scoped to the local directory and signer. It retains a digest or retirement marker. It contains no recording, helper, recovery code or decryption key. The engine checks the checkpoint under the same directory lock that commits the imported vault. An unavailable checkpoint blocks import. A restart or a local credential restore keeps the active vault's retry deadline. An active vault blocks portable import, including during a cooldown.

An in-memory engine remembers these checkpoints only until it exits. A different directory, another computer, a cleared Keychain or a new volatile engine has no prior checkpoint. An offline archive cannot establish that it is the newest copy in any of those cases. Protect older archives and their codes. The delete operation leaves separately exported files, recordings, local transaction journals, external passkeys and public ledger entries intact. Stellar enforces its own spending and revocation state. An archive and its code do not revoke a public key. Public EEG also makes the replay identity reproducible by another person.

## Reproduce

`make test-muse` exercises export, confirmation, removal, recovery and fresh signature verification in Chrome with an ephemeral vault. The tests in [test_replay_vault.py](../services/neuro/tests/test_replay_vault.py) check tampered archives, wrong codes, overwrite refusal, stale deletion, key rotation, refused unlock, restored signing and the network interlock with isolated test storage.

Run `.venv/bin/pytest -q services/neuro/tests/test_portable_checkpoint.py services/neuro/tests/test_session_store.py` for [rollback tests](../services/neuro/tests/test_portable_checkpoint.py) with a memory substitute for Keychain. The [transaction journal](PORTABLE_TRANSACTIONS.md) records both payment and restore checks.

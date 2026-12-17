# Move a replay vault

1. Open **Security** after a successful EEG unlock. Choose **Export encrypted backup → Download backup**. Save the 64-character recovery code somewhere separate from the `.noha` file. Closing the dialog clears the displayed code.
2. Open an empty engine with the same recording source. For example, `NOHA_INSTANCE=7 NOHA_MUSE=1 make demo` starts a separate in-memory Muse vault. Go to **Security → Import encrypted backup** and supply the file and code on that device.
3. Compare the signer with the one you saved at enrollment. Unlock with a later reading. Use a different reading to sign a payment. A registered passkey still needs to be available to authorize payments above the local passkey limit.

The code encodes 32 random bytes. The engine encrypts the portable snapshot with AES-256-GCM using a fresh 12-byte nonce and a versioned domain. The snapshot includes the ML-KEM recovery material and the inner EEG-protected credential, local activity, passkey registration and public receipts. It excludes raw recordings, device keys, the original device ciphertext and the active signing window. The browser handles the file and code in one trusted local tab. The journal records only the operation and outcome.

Import requires an empty vault, the same recording source and an authenticated archive. The engine creates a new device key, reseals the recovered credential and issues fresh backup material. A changed file or code fails before the vault changes. The engine rejects overwrite. A passkey's private key stays with the authenticator.

## Delete local state

Unlock, select **Delete local vault**, and type `DELETE`. This clears the in-memory wallet and invalidates a persistent snapshot's protected key before removing the current ciphertext and Keychain entry. A stale writer cannot delete a newer snapshot. Finish an active Stellar review first.

The delete operation leaves separately exported files, recordings, local transaction journals, external passkeys and public ledger entries intact. Protect older archives. An older archive can restore an older local balance or local agent setting in a fresh session. Stellar enforces its own spending and revocation state. An archive and its code do not revoke a public key. Public EEG also makes the replay identity reproducible by another person.

## Reproduce

`make test-muse` exercises export, confirmation, removal, recovery and fresh signature verification in Chrome with an ephemeral vault. The tests in [test_replay_vault.py](../services/neuro/tests/test_replay_vault.py) check tampered archives, wrong codes, overwrite refusal, stale deletion, key rotation, refused unlock, restored signing and the network interlock with isolated test storage.

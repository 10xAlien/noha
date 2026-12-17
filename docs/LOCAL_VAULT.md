# Local cross-day proof storage

This opt-in Python experiment uses public EEG replay embeddings and a disposable local signer. It has no live input, HTTP handler, wallet integration or transaction path. It leaves earlier replay, live and testnet flows unchanged. [Cross-day measurements](../ml/CROSSDAY.md) include successful signatures for other participants. Keep this experiment away from personal EEG and assets.

## Interface

Construct `LocalVault(directory, keys=None)` from [the store module](../services/neuro/noha/vault/store.py). Construction has no side effects. Choose a dedicated, trusted physical absolute path outside the checkout. Its parent must exist. The vault rejects path traversal and symlinks at every component. Use the same spelling and capitalization on every visit. Moving the directory or changing the active Keychain can prevent recovery.

1. On explicit enrollment call `vault.enroll(sessions, profile=DayProfile(cutoff), max_failures=3)`. Supply two or three separate enrollment embeddings and a previously frozen [day profile](../ml/DRIFT.md). Pin the returned 32-byte public commitment separately. Enrollment refuses to replace an existing credential. The caller controls recording, quality checks and disposal of the original embeddings.
2. Reopen the same directory and call `vault.prove(probe, expected_commitment=pin)`. The vault generates a new random 32-byte challenge and requests a single ML-DSA-44 signature on the SHA-256 digest of `noha/offline-public-eeg/v1`, the pinned commitment and the challenge, concatenated in that order. The signature uses the existing `noha:auth:v1` context. Callers cannot provide the challenge or digest for signing.
3. The vault verifies the public key hash and signature before returning a `LocalProof`. To check a receipt again, call `proof.verify(expected_commitment=pin, expected_challenge=challenge)` with independently retained expected values. A successful check returns `None`. The proof contains the challenge, commitment, public key and signature. A saved receipt can be replayed to someone who accepts its own challenge as fresh. This experiment proves local key use only. It cannot establish freshness of the EEG, identity, liveness or payment approval.
4. Explicit `vault.delete()` removes the Keychain item first and unlinks the vault file. The directory remains. Deletion is irreversible for this signer and cannot guarantee erasure from storage media, snapshots or memory. Re-enrollment creates a new commitment.

## What persists

| Location | Contents and controls |
| --- | --- |
| Private directory | Created on enrollment with mode `0700`. The owner must match the effective user. Cooperating processes serialize on an exclusive directory lock. All file operations are relative to the open directory descriptor. |
| `proof.vault` | One `0600` regular file, 4,252 bytes with one link. A version header and random nonce precede AES-256-GCM ciphertext containing the attempt limit, commitment and sealed day credential. The authentication data binds the version and directory slot. A temporary file is flushed and published with an atomic, no-replacement hard link, then the temporary name is removed and the directory flushed. |
| macOS Keychain | A generic password for service `org.noha.research.public-eeg.v1` under an account derived from the physical path. The 97-byte item contains a random 32-byte master, the encrypted file hash, an attempt counter and a slot-bound HMAC. HKDF-SHA3-256 derives separate device and file encryption keys. Neither the master nor an unencrypted enrollment template goes into the vault file. |

The [native adapter](../services/neuro/noha/vault/keystore.py) passes bytes directly to Apple's [SecItem APIs](https://developer.apple.com/documentation/security/keychain-items) through Security and Core Foundation. It scopes queries to the default file-based Keychain. This supports a command-line host without application access-group entitlements. Apple documents the [differences between the file and data protection keychains](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains). The adapter uses the deprecated `SecKeychainCopyDefault` solely to identify that keychain. It depends on local Keychain permissions and may prompt for access. There is no Secure Enclave binding or separate application identity for this Python code. Missing native support, a rejected operation or inconsistent readback blocks the proof. No key is sent in process arguments or environment variables. There is no automatic fallback.

## Failure policy

The encrypted enrollment record fixes a budget of 1–255 consecutive failed attempts, default 3. After validating the file, protected state and expected commitment, the vault writes and reads back a one-attempt reservation **before** the day matcher or BCH decoder runs. A denied probe or interrupted process consumes the reservation. A locally verified proof resets the count after another check of both storage locations. A failed write or readback prevents release of the proof.

An unsuccessful attempt raises `VaultError`. Once the budget is exhausted, further attempts raise `Locked`, a subclass of `VaultError`, even with the correct probe. There is no timer or reset command. Reopening the vault or replacing the file with an earlier copy cannot reset the Keychain counter. Deleting and enrolling again gives a different signer.

The design trusts the local process, default Keychain, operating system and private filesystem. The lock is advisory. Restoring both storage locations together, control over the Python host or access to the master falls outside this protection. The file and Keychain cannot commit together as a single transaction. Power loss during enrollment or deletion can leave an orphaned key, temporary file or unusable credential. The vault refuses malformed records, unexpected links and permissions. It does not silently repair them. The [helper remains sensitive](research/R7-vault.md) and error correction is variable-time.

## Offline tests

```sh
NUMBA_NUM_THREADS=1 .venv/bin/pytest -q services/neuro/tests/test_vault_store.py
```

The [tests](../services/neuro/tests/test_vault_store.py) use synthetic probes, temporary files and an explicitly injected `MemoryKeyStore`. Reuse that instance to simulate protected state across newly constructed vaults. The memory adapter cannot survive an actual process exit. Tests cover interruption, concurrent attempts, file rollback, malformed inputs, missing device state, failed updates, signature verification and deletion. They block native Keychain access. **No actual Keychain reads, writes or restart tests with the native backend were performed.**

## Reopening a vault on the reserved follow-up

The [storage experiment](../ml/eval/storage.py) repeats the [reserved ds007176 protocol](../ml/HOLDOUT.md) with one fresh issuance per participant. It uses the same ds004148 training group, the same 16-person site adjustment, ridge multiplier 3 and cutoff 1.20. All 13 reserved participants supplied visits 1 and 2 before any return was loaded. These are published visit ordinals. Calendar dates are incomplete.

Each participant gets a separate temporary encrypted vault and an explicit `MemoryKeyStore`. On visits 3 and 4 a new `LocalVault` object opens the same file with the original memory store and commitment. Each usable return gets one attempt. Every success requires a verified ML-DSA-44 signature under that commitment and a distinct random challenge. The three-failure budget stays active. The run deletes issued vaults and removes the temporary directories. It uses no native Keychain, backup restore or process restart.

| Return | Verified | Denied | Unusable | No enrollment |
| --- | ---: | ---: | ---: | ---: |
| Visit 3 | 8 | 5 | 0 | 0 |
| Visit 4 | 9 | 4 | 0 | 0 |
| Total | 17 | 9 | 0 | 0 |

[The recorded run](../ml/metrics/storage.json) enrolled all 13 people. **Six verified at both returns.** Nine of 26 genuine opportunities were denied. Only an internal credential unlock rejection counts as a denial. A storage error, failed proof check, lockout or cleanup failure aborts the run before publication. None occurred. The offline evaluator makes this distinction using the exception context while the public vault API still returns its generic failure. A missing or unusable enrollment remains in the denominator.

This demonstration reuses the reserved recordings and measures same-person returns only. It provides no additional different-person or liveness evidence. The [earlier experiment](../ml/metrics/holdout.json) recorded 16 of 26 genuine verifications per issuance. Fresh random helper projections can change borderline outcomes, so the extra verification here gives no evidence that storage improves matching.

With the [training, development and reserved data](../ml/HOLDOUT.md#reproduce) already cached, run the following from the repository root.

```sh
make eval-storage
NUMBA_NUM_THREADS=1 .venv/bin/pytest -q ml/eval/test_storage.py
```

The evaluator refuses downloads and checks the existing recordings against their manifests. Reruns write only aggregate results to `ml/metrics/storage.local.json`. The [synthetic controls](../ml/eval/test_storage.py) cover attempt exhaustion across reopens, denial after deletion, storage errors and the order of enrollment and verification.

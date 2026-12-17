# Local signing gate

These research primitives accept **embeddings**, never EEG samples or network
requests. They run independently of the replay and mock servers. The engine
must validate signal quality, liveness, presence, intent and rate limits before
calling them. Do not expose an arbitrary digest signing or score endpoint.

Run `uv run pytest services/neuro/tests/test_vault_*.py` from the repository root.
The slow tests use synthetic vectors and include the first BCH compilation.
They check key recovery and negative controls without measuring human accuracy.
See [R4](../../../../docs/research/R4-signing.md) for the NIST vectors and native
Soroban checks and [R7](../../../../docs/research/R7-vault.md) for the assumptions.

## Integration

1. The local engine supplies a fresh, random 32-byte device key and at least
   two quality-checked session embeddings to `Credential.enroll`. Each row is a
   session vector of the same dimension. Keep the device key in protected
   storage, away from the ciphertext. The caller must provide that storage.
2. Persist just the public commitment and sealed record. Bind the commitment
   to the intended account. The encrypted record contains the projection seed,
   stable indices, masked BCH codeword and separately wrapped ML-DSA seed.
3. After local approval call `credential.sign` with a fresh embedding, the
   device key and the raw 32-byte authorization digest. The resulting public
   key and signature are the only fields intended for the verifier.
4. For a recovery copy, authenticate the user's ML-KEM-768 public key before
   calling `credential.backup`. Keep its private key offline. Supply a trusted
   account commitment to `Credential.restore` and require a successful fresh
   unlock before replacing local state. A backup alone cannot bypass the gate.
   A malicious party can create an unrelated encrypted envelope for any public
   recovery key. Restoration therefore checks signer identity on unlock.
5. A successful `credential.reissue` creates a new gate and requires a new
   device key. Replace the active record atomically and retire the old key.
   The public commitment stays linkable. Old records with their old keys and
   old backups can still work. Rotate the on-chain signer after compromise.

This prototype has no persistent keystore, rollback protection or assured
memory erasure. The BCH implementation has timing side channels. Keep testing
local and use disposable keys. Never use real funds.

The EEG [experiment](../authentication.py) uses three blocks from one enrollment recording. Each block lasts 20 seconds. These are correlated within-visit observations. It precompiles BCH with an all-zero public test word before verification to keep compiler startup out of the challenge deadline. The [measured recovery study](../../../../ml/RECOVERY.md) includes different-person recoveries. Never treat these bits as independent secrets.

[Cross-day research](../../../../ml/CROSSDAY.md) adds two opt-in profiles. The uncalibrated `drift-v1` profile is only suitable for controlled comparisons with an external matcher. The [day profile](../../../../ml/DRIFT.md#research-matcher-inside-the-helper) checks an authenticated cutoff before BCH decoding, even after ML-KEM restore. Both use correlated evidence and have accepted wrong people. Neither profile is enabled for live or payment signing.

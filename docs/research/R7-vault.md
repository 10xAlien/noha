# R7 · Cancelable projection and fuzzy commitment

## Findings

An error-correcting code tolerates bit errors. It cannot add biometric entropy.
In a linear code-offset scheme, helper data is the XOR of the enrolled bits and
a codeword for a uniformly random message. It reveals the syndrome of the bits,
up to `n - k` bits of information for a single record with fixed bit selection.
Selecting bits from enrollment data can leak further information. Correlations
across recordings and multiple records complicate that bound. An authenticated
wrapped seed can also let someone who obtains plaintext helper data test guesses
offline. Treat the projection, selection and helper as sensitive.

## Sources

- [Dodis et al., Fuzzy Extractors](https://www.cs.bu.edu/~reyzin/fuzzy.html) describes
  secure sketches, entropy loss and requirements for extracting a strong secret.
- [Tams, Decodability Attack](https://arxiv.org/abs/1406.1154) covers linkage across
  related commitments. [Keller et al.](https://arxiv.org/abs/2012.13293) give
  empirical reasons to question entropy in learned biometric features.
- [Gómez-Barrero et al.](https://www.researchgate.net/publication/322142540_General_Framework_to_Evaluate_Unlinkability_in_Biometric_Template_Protection_Systems)
  compare same-person and different-person pairs across transformations.
- The [galois BCH documentation](https://mhostetter.github.io/galois/latest/api/galois.BCH/)
  describes shortening and distance. Its [maintainer warning](https://pypi.org/project/galois/)
  rules out treating this variable-time decoder as production cryptography.
  [python-bchlib](https://github.com/jkent/python-bchlib/blob/main/src/bch.h)
  includes GPL-2.0-only code.
- [PyCA HKDF](https://cryptography.io/en/stable/hazmat/primitives/key-derivation-functions/#hkdf),
  [AES-GCM](https://cryptography.io/en/stable/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM)
  and [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) define the wrapping and backup primitives.

## Decision

The [local gate](../../services/neuro/noha/vault/projection.py) uses
`galois==0.4.13` with a binary primitive narrow-sense BCH code of length 511,
dimension 259 and designed distance 61. Shortening by three bits encodes a
uniform 256-bit secret as 508 bits with up to 30 correctable errors. The
helper can expose up to 252 syndrome bits. [Cross-session results](../../ml/RECOVERY.md)
report genuine and different-person signatures separately.

From multiple normalized enrollment embeddings, use a new secret random
projection per credential. Keep the 508 directions with strongest minimum
absolute margin that also agree in sign across samples. Refuse enrollment if
there are too few. Reconstruct the codeword with a fresh projection reading,
decode, then authenticate the wrapped seed. Never expose distance or decoder
status. Discard the embeddings. Use HKDF-SHA3-256 with info `noha/wrap/v1` and
AES-256-GCM for the random ML-DSA seed. Seal the entire record under a separate
random device key. A backup encrypted for an ML-KEM-768 recovery key must
retain the biometric gate. A new projection and device key permit local
reissue, but old keys and backups can still unlock old records. Strong
revocation after compromise requires rotating the authorized signer on-chain.
Only the [local guarded account](../../contracts/noha-guarded/README.md) supports that rotation.

## Open questions

- Estimate conditional guessing risk using held-out people and sessions,
  accounting for selection masks, leaked helper data and linked records.
  Model correlated features and use subject-level confidence intervals.
  Small samples cannot establish a 256-bit entropy lower bound.
- Report cross-key linkage ROC and the global linkability measure on mated and
  non-mated pairs. A mean Hamming difference near one half proves little by itself.
- Evaluate cold-start JIT time, timing leakage, protected device-key storage,
  recovery-key authentication, rollback protection and strict rate limits before
  using a persistent signer. The [storage tests](../LOCAL_VAULT.md) use a simulated device store.

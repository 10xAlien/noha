# Cross-visit error correction

**The optional profile makes the vault easier to recover for both genuine and unrelated probes.** In one training run, every pair with cosine similarity between 0.35 and 0.65 fell within the BCH correction radius. That included 87 same-person and 50 different-person comparisons. An independent identity decision, signal quality checks, fresh presence and explicit intent must precede signing. The vault alone is unsuitable for authentication or payment authorization.

## Training-only diagnostic

The [diagnostic](eval/drift.py) fits [VisitMetric](../services/neuro/noha/permanence.py) on the same 32 training participants it examines. It uses only the cached eyes-open recordings for participants 01–32 from [OpenNeuro ds004148](https://openneuro.org/datasets/ds004148/versions/1.0.1). Sessions 1 and 3 are [about a month apart](https://www.nature.com/articles/s41597-022-01607-9). All 32 first minutes passed the enrollment quality check. Each enrollment uses three 20-second embeddings from session 1. Each second-visit recording supplies three disjoint 20-second probes and one pooled 60-second probe from the same minute.

Each profile receives a new random secret and projection once per enrollment. Before BCH decoding, count the bit differences between the original 508-bit word and the candidate from the probe. The [shortened BCH decoder](https://mhostetter.github.io/galois/latest/api/galois.BCH.decode/) can correct up to 30 errors. The legacy profile regularly exceeded that limit.

| Pair | Probe | Legacy median errors | Legacy within 30 | Drift median errors | Drift within 30 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Same person | 20 s | 76 | 5/96 | 0 | 93/96 |
| Same person | 60 s | 51 | 8/32 | 0 | 31/32 |
| Different people | 20 s | 257 | 0/2,976 | 253 | 62/2,976 |
| Different people | 60 s | 257 | 0/992 | 253 | 26/992 |

The cosine range above compares full enrollment to each probe. It is a diagnostic grouping only. The aggregate counts include all embeddable probes regardless of match or contact decision. No participant ID, similarity threshold or enrollment embedding enters recovery. The script stops at candidate reconstruction and never attempts a signature. It reports neither authorization rates nor held-out performance. The observations reuse people, probes and helpers. The two probe lengths overlap. We explored the selection pool on these training subjects before recording the table. Reruns vary with fresh randomness.

## Opt-in profile

Call `Credential.enroll(sessions, device_key, profile="drift-v1")` with two or three distinct enrollment embeddings of equal width from 16 through 2,048. Use the same encoder and pooling protocol for fresh probes. The default remains `"legacy"`. Signing, reissue, backup and restore APIs are unchanged. Reissue preserves the profile. The implementation never retries with another profile.

1. Encode the entire independent random 256-bit gate secret with the existing shortened BCH code. Split its 508 bits into 127 four-bit groups. Each group selects one [binary simplex codeword](https://errorcorrectionzoo.org/c/simplex) of length 15 and minimum distance 8. Its columns are all distinct nonzero four-bit linear forms. This avoids copying a BCH bit verbatim into multiple positions.
2. Derive 49,152 candidate planes from a fresh random 32-byte projection seed using SHAKE256 with a dedicated domain, embedding width and plane index. Process 256 planes at a time. Require sign agreement on all enrollment blocks. Keep 1,905 planes with the strongest minimum absolute margin, sorted by index to omit the margin ranking. Mask the simplex words with those signs by XOR.
3. For a fresh probe regenerate only those 1,905 planes. Flip the sign of each real-valued response when the corresponding offset bit is set. For each group correlate the 15 values with all 16 bipolar codewords. Larger responses carry more weight. Reject exact ties. Concatenate the winners for a single BCH decode.
4. Authenticate the wrapped, independently generated ML-DSA seed with AES-GCM using a key derived from the recovered secret and the helper hash. Check the enrolled public commitment before signing. The outer device-key encryption protects the entire helper, including the profile tag and selected indices. The legacy record keeps its original format. The new helper is 4,087 bytes and the sealed record is 4,175 bytes.

**Treat helper exposure as sensitive.** The linear encoding adds redundancy. Given a plaintext offset and fixed selection, the 1,905-bit encoding of 256 bits exposes 1,649 independent parity constraints on the selected signs, compared with 252 for the legacy scheme. Selection can reveal more. The signs can be highly correlated, and neither the number of projections nor the length of the random secret measures biometric entropy. See the [review of biometric cryptosystems](https://link.springer.com/article/10.1186/1687-417X-2011-3), [fuzzy commitment limitations](https://arxiv.org/abs/2012.13293) and [vault research](../docs/research/R7-vault.md). The [decoder library](https://github.com/mhostetter/galois) is variable-time. This implementation has no independent security audit or guaranteed memory erasure.

## Local checks

Use an existing training cache. The diagnostic refuses to download inputs and prints only aggregate statistics.

```sh
export PYTHONPATH=services/neuro:. NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m ml.eval.drift
.venv/bin/pytest -q services/neuro/tests/test_vault*.py
```

[Synthetic controls](../services/neuro/tests/test_vault_drift.py) exercise actual signing and verification, failed unwraps, unrelated probes, record tampering, profile retention, legacy byte compatibility and selected-plane regeneration. In a separate local timing check with two 2,048-dimensional enrollment vectors and a fresh synthetic probe at cosine 0.45, five warmed trials took a median 483 ms to enroll and 18 ms to sign. A separate traced run peaked at 5.7 MB during enrollment and 4.8 MB during signing according to Python `tracemalloc`. These figures exclude compilation, model inference and signal acquisition. Traced allocations do not measure total process memory.

## Research matcher inside the helper

For an offline experiment without retaining the enrollment embeddings, calibrate a cutoff on a separate group and freeze it before evaluation. Enroll with `Credential.enroll(sessions, device_key, profile=drift.DayProfile(cutoff))`. After enrollment only the sealed record, public commitment and separately protected device key are required to process a fresh probe. The helper still contains sensitive biometric information. The caller controls whether other copies of the enrollment data survive.

For each of the 127 symbols, take the largest of the 16 bipolar correlations. Sum the maxima, multiply by the square root of the embedding width and divide by 1,905. This statistic is neither a probability nor independent evidence from the BCH gate. The same projections drive both decisions. The immutable cutoff must be finite, positive and at most the square root of 2,048, the maximum supported width. A cutoff can still be unreachable for a particular encoder. A probe must meet or exceed the stored cutoff before any BCH decoding or signing-seed unwrap. A passing probe still needs a valid decoded secret and authenticated seed.

The private `drift._confidence` function is restricted to unbound `drift-v1` helpers for offline calibration. For a fixed projection and fixed enrollment, a zero word gives the same statistic as a random codeword. By linearity, changing the word only permutes the 16 correlations within each group. Different random projections can change the statistic. A zero-word helper exposes selected signs directly. Keep it transient, exclude it from logs and credentials, and calibrate only on designated development subjects. Credential enrollment always generates fresh random secrets.

The `NHD2` helper carries a big-endian binary64 cutoff under the device seal. Its full 4,095 bytes, including the profile version and cutoff, enter the hash used as the inner wrapping salt. A sealed credential is 4,183 bytes. Reissue preserves the cutoff while rotating the projection. ML-KEM backup and restore retain the same helper. The caller receives a signature or a generic unlock failure. The implementation provides no score endpoint or timing protection.

The [day profile tests](../services/neuro/tests/test_vault_day.py) check masking invariance, the exact cutoff boundary, pre-decoding rejection, tamper detection and recovery with the enrollment vectors removed. The training table above measures the original two profiles only. It supplies no calibrated cutoff or accuracy claim for this research matcher.

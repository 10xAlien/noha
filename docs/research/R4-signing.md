# R4 · In-process ML-DSA signing

## Findings

[CAP-87](https://github.com/stellar/stellar-protocol/blob/master/core/cap-0087.md#verification-semantics)
uses the pure external interface in [FIPS 204, algorithms 2 and 3](https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.204.pdf).
The message for Noha is the raw 32-byte account authorization digest. The library
handles the domain prefix, context length and context bytes. Pass
`b"noha:auth:v1"` separately and leave the digest untouched. Hex encoding, a
second hash, signing a transaction envelope or using HashML-DSA all change the
operation. ML-DSA-44 needs a 32-byte key-generation seed, a 1,312-byte public
key and a 2,420-byte signature. The account stores SHA-256 of the raw public key.

## Sources and options

| Implementation | Implications for the local engine |
| --- | --- |
| [PyCA cryptography](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mldsa/) | Native key generation from seed, raw public bytes, context-aware sign and verify. Backend support is required. Also provides [ML-KEM](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mlkem/). |
| [liboqs-python](https://github.com/open-quantum-safe/liboqs-python#let-liboqs-python-install-liboqs-automatically) | Needs a matching native installation and may automatically download and compile liboqs on import. Avoid runtime installation in the engine. |
| [RustCrypto ml-dsa](https://docs.rs/ml-dsa/) | Viable native alternative. Requires packaging a PyO3 bridge. Authors flag the absence of an independent audit. |
| [dilithium-py](https://github.com/GiacomoPope/dilithium-py#disclaimer) | Educational, variable-time implementation. Exclude it from signing. |

## Decision

Pin `cryptography==51.0.1`. Inside the engine, reconstruct a temporary
`MLDSA44PrivateKey` from the unlocked seed and call `sign(digest, context)`.
Return only the raw public key and signature. Fail closed if the backend lacks
support. Restrict signing to approved intents and policy heartbeats in the engine.
Never expose a generic digest-signing endpoint. Python and native code can
leave temporary copies, so buffer clearing provides only best-effort erasure.

## Interoperability checks

Use [NIST ACVP-Server v1.1.0.44](https://github.com/usnistgov/ACVP-Server/tree/v1.1.0.44/gen-val/json-files)
for public-key byte equality and external, pure ML-DSA-44 verification cases.
FIPS 204 §3.4 permits randomized signatures, so independent runs need not
yield identical signatures. Pass a single unmodified signature to both the
Python verifier and the Soroban host and also check a changed context.

The local Python check matched all 25 public-key derivations byte for byte.
It verified all 30 supplied sigGen signatures and matched the expected
accept/reject result on all 15 sigVer cases. These checks do not confer
NIST validation. Run the following commands from the repository root to
reproduce the results.

```sh
set -eu
vectors="$(mktemp -d)"
for mode in keyGen sigGen sigVer; do
  curl -fsSL "https://raw.githubusercontent.com/usnistgov/ACVP-Server/v1.1.0.44/gen-val/json-files/ML-DSA-${mode}-FIPS204/internalProjection.json" -o "$vectors/$mode.json"
done
uv run python services/neuro/tests/test_vault_acvp.py "$vectors"
```

The script checks each download against a pinned SHA-256. The offline test
uses only public fields of sigGen group 1, case 6. The separate host fixtures
contain a synthetic digest, raw public key and signature, concatenated without
padding. Recreate those with ephemeral keys using
`PYTHONPATH=services/neuro uv run python services/neuro/tests/test_vault_signing.py`.
This intentionally replaces the three local fixtures. They are independent of
the published NIST case.

The native Soroban host accepted the NIST case with its original context
and message. The verifier also accepted both Python-generated fixtures
(ML-DSA-44 and ML-DSA-65) and rejected the signature made under
`noha:auth:v2` when checked with the Noha v1 context. Re-run with
`cargo test --manifest-path contracts/Cargo.toml -p mldsa-verifier`.

## Testnet verification

The [transaction journal](../TRANSACTIONS.md) records deployments and fees.
Run `make verify-archive` to check the [signed wallet envelopes](../INTENT.md)
and `make verify-testnet` for ledger results via Stellar RPC.

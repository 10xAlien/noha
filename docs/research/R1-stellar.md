# R1 · Protocol 30 and CAP-87

## Findings

[CAP-87](https://github.com/stellar/stellar-protocol/blob/master/core/cap-0087.md) adds verification inside Soroban. The [Bell guide](https://stellar.org/blog/developers/bell-protocol-30-upgrade-guide) confirms testnet and mainnet activation. Outer transactions still use Ed25519. All Noha submissions target testnet.

The [Rust SDK](https://docs.rs/soroban-sdk/30.0.0/soroban_sdk/crypto/struct.Crypto.html) exposes these methods on `env.crypto()` with parameter types shown in order.

| Method | Public key | Message | Signature | Context |
| --- | --- | --- | --- | --- |
| `ml_dsa_44_verify` | `&BytesN<1312>` | `&Bytes` | `&BytesN<2420>` | `&Bytes` |
| `ml_dsa_65_verify` | `&BytesN<1952>` | `&Bytes` | `&BytesN<3309>` | `&Bytes` |
| `ml_dsa_87_verify` | `&BytesN<2592>` | `&Bytes` | `&BytesN<4627>` | `&Bytes` |

The API returns unit on success and traps on bad signatures, invalid encoding or contexts longer than 255 bytes. This is pure FIPS 204 external verification. Pass the OpenZeppelin digest as a 32-byte binary message and `b"noha:auth:v1"` separately. The library supplies the context framing internally. Hex, manual prefixing, another message hash and HashML-DSA would all change the signed input.

### Metering and size

The [30.0.1 host defaults](https://github.com/stellar/rs-soroban-env/blob/v30.0.1/soroban-env-host/src/budget.rs) charge ML-DSA key expansion, signature decoding and verification separately. For a 32-byte digest, the verification term uses 44 input bytes with Noha's context. Ed25519 uses the message length alone. The fixed-point linear terms divide by 128 with integer truncation.

| Primitive | CPU model for the crypto operations alone |
| --- | --- |
| ML-DSA-44 | `849110 + 37888 + 685165 + floor(6103 × 44 / 128)` |
| Ed25519 | `44420 + 706689 + floor(4229 × 32 / 128)` |

Run `cd contracts && cargo test --locked -p mldsa-verifier host_metering -- --nocapture`. With SDK testutils and host 30.0.1 the isolated host calls consumed 1,574,740 and 752,576 CPU instructions respectively, including host object access. These local estimates omit the Wasm entry point, public key commitment, authorization, XDR handling, storage and envelope fees. Measure complete transactions separately through simulation and record actual fees only from ledger results.

ML-DSA-44 contributes 3,732 bytes before XDR. With a named Soroban struct, its `ScVal::Map` uses 12 bytes for the container, 20 bytes per symbol and 8 bytes per byte-vector header. The encoded value is 3,800 bytes, plus the outer byte-vector header. ML-DSA-65 needs 5,332 bytes including padding before that outer header. Even the [Core configuration minimum](https://github.com/stellar/stellar-core/blob/master/src/ledger/NetworkConfig.h) for transaction size is 10,000 bytes. This bound only establishes that a single signature field can fit. Compare the **entire signed binary envelope** including all auth entries, footprint, fees and possible fee bump against the current `txMaxSizeBytes` from [network settings](https://developers.stellar.org/docs/networks/resource-limits-fees). Do this after re-simulating with the real signatures. Avoid caching a network limit across resets.

## Decision

Pin SDK 30.0.0 with host 30.0.1. Use ML-DSA-44 by default, additionally accept matched ML-DSA-65 key/signature pairs and reject all other lengths. Keep the verifier stateless and immutable. Bind the SHA-256 commitment in the signer before verification.

For deployment use [Stellar CLI 30.0.1 or newer](https://github.com/stellar/stellar-cli/releases/tag/v30.0.1). Check `stellar --version`, `stellar network settings --network testnet` and RPC `getNetwork` for the expected passphrase and a protocol of at least 30. From `contracts/` run `stellar contract build`. Use a temporary, funded testnet identity with `stellar contract deploy --network testnet --source <alias> --wasm <file>` after checking for an existing matching deployment. Validate instance code hashes on the intended network, keep only public deployment metadata, then exercise the account via the SDK. Local native tests and a Wasm build need no funded account.

## Recorded deployment

The checksum-verified CLI 30.0.1 built the verifier successfully. The RPC later confirmed Protocol 30. The testnet settings query returned 132,096 bytes for `contract_bandwidth_v0.tx_max_size_bytes`. Run `stellar network settings --network testnet --output json-formatted` before relying on this value. The [deployment manifest](../../deployments/testnet.json) lists contract IDs. The [testnet journal](../TRANSACTIONS.md) lists transaction hashes and fees. A rejected simulation alone yields no failed transaction on the ledger.

## Sources

- [Protocol 30 upgrade and supported tools](https://stellar.org/blog/developers/bell-protocol-30-upgrade-guide)
- [Host input encoding and cost types](https://github.com/stellar/stellar-protocol/blob/master/core/cap-0087.md)
- [SDK implementation](https://github.com/stellar/rs-soroban-sdk/blob/v30.0.0/soroban-sdk/src/crypto.rs) and [cost model](https://github.com/stellar/rs-soroban-env/blob/v30.0.1/soroban-env-host/src/budget/model.rs)
- [Querying current limits](https://developers.stellar.org/docs/networks/resource-limits-fees)

## Local proof host

The [SDK test environment](https://docs.rs/soroban-sdk/30.0.0/soroban_sdk/struct.Env.html#method.from_ledger_snapshot) restores ledger information and entries into separate environments. The [source](https://github.com/stellar/rs-soroban-sdk/blob/v30.0.0/soroban-sdk/src/env.rs) defines the test asset and issuer. Compare the identical AddressV2 entry twice after one heartbeat on two copies of the same snapshot. The two independent executions use the same ledger sequence, network ID and balances. Only the timestamp changes. A second attempt on the first copy also exercises actual nonce enforcement. The [recorded local calls](../LOCAL_TRANSACTIONS.md) remain separate from public ledger evidence.

The SDK requires a compatible CLI for Wasm builds. The [proof builder](../../scripts/proof_build.py) pins v30.0.1 archive hashes from the [official release API](https://api.github.com/repos/stellar/stellar-cli/releases/tags/v30.0.1) for macOS arm64 and x64 and Linux aarch64 and x64. It verifies the archive on each use and extracts only the regular executable into a temporary directory. A developer can supply an explicit trusted executable with `STELLAR=/absolute/path/to/stellar`. Neither path replaces a system CLI.

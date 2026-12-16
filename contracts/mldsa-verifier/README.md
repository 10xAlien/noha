# Noha ML-DSA verifier

A stateless OpenZeppelin `Verifier` for Protocol 30. Register a SHA-256 commitment to the raw key. Supply the XDR of `SignatureData { public_key, signature }` as the external signer's bytes. The expected message is the 32-byte OpenZeppelin digest under the fixed context `noha:auth:v1`. A bad format or commitment denies authorization. The native host traps on invalid signatures.

Run from `contracts/` with the workspace Rust toolchain and Stellar CLI ≥30.0.1.

```sh
cargo test --locked -p mldsa-verifier
cargo test --locked -p mldsa-verifier host_metering -- --nocapture
stellar contract build --locked --package mldsa-verifier
```

Tests consume public fixtures from `services/neuro/tests`. The local host meter covers only the cryptographic calls and excludes account and transaction costs. This contract does not establish the origin or liveness of a signature. See [R1](../../docs/research/R1-stellar.md) and [R2](../../docs/research/R2-accounts.md) for dependencies, wire format and assumptions.

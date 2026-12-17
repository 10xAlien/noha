# Stellar testnet contracts

Noha ships optimized Wasm and [SHA-256 checksums](release/SHA256SUMS). Run `make deploy-testnet` from the repository root after installing the locked JavaScript dependencies. Deployment uses Node and the Stellar SDK. Docker runs the same [deployment code](../packages/sdk/src/deploy.mjs) at startup.

| Release | Role |
| --- | --- |
| [ML-DSA verifier](mldsa-verifier/README.md) | Checks the signer commitment, digest and signature with the CAP-87 host functions |
| [Presence policy](presence-policy/README.md) | Permits a transfer through 90 seconds after an authorized heartbeat |
| [Spending policy](noha-account/spend-limit-policy/README.md) | Applies the rolling limit to a token rule |
| [Allowlist policy](allowlist-policy/src/lib.rs) | Enforces exact recipient addresses, including muxed IDs, using the pinned OpenZeppelin recipient guard |
| [Account](noha-account/README.md) | Binds one signer and one asset to the heartbeat and transfer rules |
| [Factory](noha-factory/src/lib.rs) | Creates deterministic accounts with the release verifier, policies and native test XLM |
| [Guarded V2](noha-guarded/README.md) | Runs a separate multisigner account with a single merchant, agent budget, revocation and delayed recovery |

## Deployment and reset recovery

The [manifest](../deployments/testnet.json) contains the first six contracts. Guarded V2 has its own [deployment and receipts](../deployments/guarded.json). The standalone allowlist accepts up to 20 distinct recipients per account and rule. Guarded V2 enforces its single merchant directly. The ordinary account permits a reviewed recipient within the presence and spending limits.

The deployment command checks the network passphrase, protocol version, installed code, executable hashes and factory configuration. It uploads missing code, creates missing instances and writes confirmed IDs after each operation. The CLI updates the release manifest. Docker writes the active manifest to `.noha/testnet.json` and stores independent testnet fee payers for deployment, wallet and Attack Lab in the private volume. A reset changes the active addresses. The [original deployment](../deployments/testnet-archive.json) stays available for verifying signed historical envelopes offline.

The factory derives the address from its own contract ID and a hash of the requested salt and public key commitment. Its `predict` and `create` methods take the same two 32-byte arguments. The resulting account accepts five test XLM per 100 ledgers. The [reference deployment](../deployments/testnet.json) demonstrates this path with the public commitment from an [archived replay](../deployments/console.json). The signer has been discarded. Leave this account unfunded. Interactive enrollment creates a separate account with a fresh signer.

## Reproduce the release

The [Rust toolchain](../rust-toolchain.toml), [Cargo lockfile](Cargo.lock) and [Stellar CLI 30.0.1 checksums](../scripts/proof_build.py) pin the build. Run from the repository root after `make setup`.

```sh
make contracts
(cd contracts && cargo test --locked --workspace -- --include-ignored)
(cd contracts/release && shasum -a 256 -c SHA256SUMS)
(cd contracts/target/wasm32v1-none/release && shasum -a 256 -c ../../../release/SHA256SUMS)
```

The account suites load developer builds when present and otherwise use the shipped Wasm. The [factory integration test](noha-factory/src/test.rs) checks the shipped factory and wallet together. [Deployment tests](../packages/sdk/src/deploy.test.mjs) exercise a simulated reset, an isolated policy replacement, a substituted executable and a second startup with zero submissions.

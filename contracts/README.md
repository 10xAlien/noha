# Stellar testnet contracts

Noha ships seven optimized Wasm files and their [SHA-256 checksums](release/SHA256SUMS). The browser wallet uses two of them.

| Current wallet | Role |
| --- | --- |
| [Guarded V2](noha-guarded/README.md) | One account per wallet, with a single merchant, agent budget, revocation and delayed recovery |
| [ML-DSA verifier](mldsa-verifier/README.md) | One shared contract that checks the signer commitment, digest and signature with the CAP-87 host functions |

The other five belong to the first version. They still build, pass their tests and back the [archived receipts](../docs/TRANSACTIONS.md).

| Archived V1 | Role |
| --- | --- |
| [Presence policy](presence-policy/README.md) | Permits a transfer through 90 seconds after an authorized heartbeat |
| [Spending policy](noha-account/spend-limit-policy/README.md) | Applies the rolling limit to a token rule |
| [Allowlist policy](allowlist-policy/src/lib.rs) | Enforces exact recipient addresses, including muxed IDs, using the pinned OpenZeppelin recipient guard |
| [Account](noha-account/README.md) | Binds one signer and one asset to the heartbeat and transfer rules |
| [Factory](noha-factory/src/lib.rs) | Creates deterministic accounts with the release verifier, policies and native test XLM |

## Who deploys what

`make demo` serves a [static wallet](../scripts/serve-demo.mjs), as Vercel does. Starting it deploys nothing. When you select **Create and fund**, [your browser](../apps/web/src/lib/browser/chain.ts) checks the code of the shared verifier and creates a Guarded account for your signer. A helper that Friendbot funds pays. After a testnet reset the browser first installs the verifier and account code from the Wasm it ships with.

`make deploy-testnet` is for maintainers. It runs the [deployment code](../packages/sdk/src/deploy.mjs) on Node, after the locked JavaScript dependencies are installed, and publishes the V1 contracts and the shared verifier.

## Deployment and reset recovery

The [manifest](../deployments/testnet.json) contains the first six contracts. Guarded V2 has its own [deployment and receipts](../deployments/guarded.json). The standalone allowlist accepts up to 20 distinct recipients per account and rule. Guarded V2 enforces its single merchant directly. The ordinary account permits a reviewed recipient within the presence and spending limits.

The deployment command checks the network passphrase, protocol version, installed code, executable hashes and factory configuration. It uploads missing code, creates missing instances and writes confirmed IDs after each operation. It then updates the release manifest. A reset changes the active addresses. The [original deployment](../deployments/testnet-archive.json) stays available for verifying signed historical envelopes offline.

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

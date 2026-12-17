# Noha account

This testnet prototype uses the [pinned OpenZeppelin 0.8 source](../../docs/research/R2-accounts.md) for rule storage, signer registration, the authorization digest and policy dispatch. It implements Soroban's `CustomAccountInterface` and exposes only the read methods `get_context_rule` and `auth_digest`. The full `SmartAccount` management interface would require a separately protected administration path. This version has no admin route, arbitrary execution, key replacement, passkey, guardian, recovery, agent spending or upgrade mechanism. Losing access to the credential can strand the entire balance. Use disposable test assets only.

## Constructor and signing

Deploy the verifier, presence policy and [spending policy](spend-limit-policy/README.md) first. Verify the network, their Wasm hashes and all constructor arguments before funding. The configured contract addresses are trusted. The constructor does not establish their provenance.

`AccountConfig` contains `verifier`, `presence` and `spending` addresses, a 32-byte `commitment` (SHA-256 of the raw ML-DSA public key), the `token` address of a Stellar Asset Contract, a positive `limit` in its smallest units and a positive `period_ledgers`. All other tokens are inaccessible to this account.

| Signed rule ID | Target | Required authorization |
| --- | --- | --- |
| `0` | Presence policy `heartbeat(account, 1)` | The registered ML-DSA credential, without a prior heartbeat |
| `1` | Configured token `transfer(account, recipient, amount)` | The same credential, a heartbeat no older than 90 ledger seconds, a positive amount and enough remaining allowance |

Authorize each operation separately. The account accepts a single context per authorization payload. Account and rule IDs are bound to the digest by OpenZeppelin. Test signatures use `noha:auth:v1` and address-bound Soroban V2 credentials. Neural liveness is an off-chain requirement. The contracts verify signatures and recency, and cannot distinguish the signing process that obtained the key.

## Reproduce locally

Run from `contracts/`. The native suite generates throwaway ML-DSA-44 keys in memory. It mocks issuance of the local test asset only. The tests sign actual heartbeat and transfer entries, enforce the rolling limit, check balances, reject nonce reuse and prove that expiration blocks a correctly signed payment until a new heartbeat arrives.

```sh
cargo test --locked -p noha-account
stellar contract build --locked
cargo test --locked -p noha-account -- --ignored
```

The last command loads all four optimized Wasm binaries into a local Soroban host. It prefers the default workspace target directory, then uses the [shipped release](../release/SHA256SUMS). Neither suite uses an EEG device, submits a transaction, pays a fee or generates testnet evidence.

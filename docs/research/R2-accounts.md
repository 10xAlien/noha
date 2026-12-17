# R2 · OpenZeppelin smart accounts and presence

## Findings

The [published 0.8.0 workspace](https://github.com/OpenZeppelin/stellar-contracts/blob/v0.8.0/Cargo.toml) uses Soroban SDK 28. Its Rust types cannot directly share a verifier implementation with SDK 30. The [pinned upstream revision](https://github.com/OpenZeppelin/stellar-contracts/blob/a3725b841f2209cb686e7597258b71e852c928f1/Cargo.toml) still declares 0.8.0 and uses SDK 30.0.0. It includes additional work since the release. Treat it as a specific source revision for review, deployment and upgrades.

### Authorization and encoding

- [SmartAccount](https://github.com/OpenZeppelin/stellar-contracts/blob/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts/src/smart_account/mod.rs) extends `CustomAccountInterface`. Its management methods handle rules, signers, policies and expiry. In `__check_auth` validate Noha's operation restrictions and invoke `do_check_auth`. Every mutating management path needs self-authorization and an enforced delay. Protect the last usable admin route.
- The client chooses one rule ID **per host context**, in order. A `CallContract(address)` rule matches a target. It does not restrict function name or arguments. `Default` covers every context. Rules with overlapping targets do not select themselves according to transfer value. Reject out-of-scope methods, assets, sender, amounts and mixed batches independently of which rule the client requests.
- For address credentials, hash the XDR authorization preimage for the simulated credentials variant using the testnet network ID, nonce, final expiration ledger and root invocation. Include the address where the variant requires it. This gives `signature_payload`. Keep these fields unchanged during signing.
- In TypeScript with `@stellar/stellar-sdk` create an `xdr.ScVal.scvMap` of `ScMapEntry` values with **symbol** keys in order `account` (address), `context_rule_ids` (vector of u32), `signature_payload` (32 bytes). SHA-256 of `preimage.toXDR()` is the OpenZeppelin digest. Check against `auth_digest(preimage)`. The v0.7 concatenation scheme is incompatible.
- `AuthPayload` is a sorted map with symbol keys `context_rule_ids` and `signers`. Each external signer key is an ScVec of symbol `External`, verifier address, and raw commitment bytes. Each signer value is ScBytes. Sort signer keys using Soroban value ordering, especially with multiple signers. A delegated signer needs a separate authorization on `__check_auth(preimage)` that simulation can omit. See the [client reference](https://github.com/OpenZeppelin/stellar-contracts/blob/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts/src/smart_account/test/auth_entries.rs).
- The [verifier trait](https://github.com/OpenZeppelin/stellar-contracts/blob/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts/src/verifiers/mod.rs) takes `verify`, `canonicalize_key` and `batch_canonicalize_key`. The [account](https://github.com/OpenZeppelin/stellar-contracts/blob/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts/src/smart_account/storage.rs) passes the two opaque byte strings through `Val`. Use `KeyData = BytesN<32>` and `SigData = Bytes`. Deserialize the latter inside the verifier as XDR of a named struct with byte fields `public_key` and `signature`. A typed map parameter at the ABI boundary would fail. Canonicalization preserves each commitment and its position.

### Policies and heartbeat

A rule without policies requires all listed signers. **With any policy attached, the policies determine the signature requirement.** They receive the verified subset of the rule's signers. All policies must succeed. Enforce the exact required factors, including both signatures on multi-factor paths. The spending policy alone accepts a nonempty subset. The pinned [policy modules](https://github.com/OpenZeppelin/stellar-contracts/tree/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts/src/policies) include simple and weighted thresholds, rolling ledger-bucket spending limits, recipient guard and social recovery. The latter two are absent in the release tag. Attach limits per token and rule, bound eligible transfers explicitly and use recipient guard for agent merchants. A rolling ledger window is approximate in wall-clock time. Confirm threshold consistency on every signer mutation.

The [testnet account](../../contracts/noha-account/README.md) has only the presence and everyday rules. The [local guarded account](../../contracts/noha-guarded/README.md) tests the additional factors and limits separately.

| Rule | Additional constraints |
| --- | --- |
| Presence | Only the designated policy's `heartbeat` call for this account and an installed target rule, with the neural key alone. No recursive freshness check. |
| Everyday | Exact token transfer and neural key, fresh presence, and low spending limit. |
| High value (local V2) | Exact token transfer, fresh heartbeat, neural key, owner passkey and daily cap. |
| Agent (local V2) | Agent signer, one configured merchant, expiry and cumulative allowance. |
| Escalation (local V2) | Agent and neural signers with fresh presence. Add the owner passkey when the transfer crosses the everyday allowance. |
| Recovery (local V2) | Owner passkey and guardian authorize a specific commitment change. Activation waits 86,400 ledger seconds after the proposal. |

Use `heartbeat(account, rule_id)` or an equivalent account-specific fan-out over installed rule IDs. Require `account.require_auth()` and bind both arguments. Check the heartbeat method and argument scope in the account, since the policy also exposes lifecycle methods. Keep `install`, `enforce` and `uninstall` account-authorized. Store per-(account, rule ID) settings and ledger timestamp, extend TTL and remove state on uninstall. Authentication expiry uses ledger sequence. Presence freshness uses ledger timestamp in seconds. Reject missing, future or stale timestamps. Do not let reinstall inherit a prior heartbeat. Emit successful heartbeat events. An expired spend rolls back contract events, so report failure from transaction status and diagnostics, or provide a separate read-only expiry view.

### Passkeys and fee sponsorship

The [WebAuthn verifier](https://github.com/OpenZeppelin/stellar-contracts/blob/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts/src/verifiers/webauthn.rs) checks challenge, flags and P-256 assertions. It omits origin and RP ID hash validation, among other checks. Enforce the intended relying party and origin in a trusted component. [Smart Account Kit](https://github.com/stellar/smart-account-kit) documents Node ≥22.12 and Stellar SDK ^17.4.0, selects its digest by approved wallet Wasm hash, and supports passkeys. Register only reviewed account hashes for `preimage-v1`. Verify custom external-signer integration separately. [OpenZeppelin Relayer](https://docs.openzeppelin.com/relayer/stellar) supports testnet and fee bumps with a configured server, signer and RPC.

## Decision

The verifier uses pinned upstream commit `a3725b841f2209cb686e7597258b71e852c928f1`. The [testnet runner](../INTENT.md) funds a disposable fee payer, separately authorized from the account. Each account rule requires explicit signers and checks the scope of the call.

## Verification

Run `make test-rust` for native checks and `make contracts` for Wasm checks. Use `make verify-archive` to check signed V1 requests and `make proof-passkey` to exercise a [local V2 passkey assertion](../PASSKEY.md). The testnet runner uses its own SDK and payer. Smart Account Kit and managed fee sponsorship are outside these runs.

## Sources

- [OpenZeppelin overview](https://docs.openzeppelin.com/stellar-contracts/accounts/smart-account), [authorization](https://docs.openzeppelin.com/stellar-contracts/accounts/authorization-flow) and [policies](https://docs.openzeppelin.com/stellar-contracts/accounts/policies)
- [Source and migration guide at the reviewed commit](https://github.com/OpenZeppelin/stellar-contracts/tree/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts)
- [Smart Account Kit](https://github.com/stellar/smart-account-kit) and [Relayer testnet integration](https://docs.openzeppelin.com/relayer/stellar)

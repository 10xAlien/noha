# Guarded account v2

Guarded v2 enforces delegated spending, joint approvals, revocation and delayed recovery on Soroban. The [testnet account](https://stellar.expert/explorer/testnet/contract/CAFELZRAXMKS4PEJ46XBTH3B5XE42YBKNOD4JBHWWKVT6YOUIB2H7IUI) has its own keys and balance. It uses the same [ML-DSA verifier](../mldsa-verifier/src/lib.rs) as [v1](../noha-account/README.md). The local integration tests also run optimized Wasm. Only the local issuer’s setup mint uses mocked authorization.

## Stellar testnet run

On 17 December 2026, a disposable agent paid 0.10 test XLM against a 0.20 allowance. The next 0.50 payment brought total spending above the 0.50 everyday limit. The [escalated payment](https://stellar.expert/explorer/testnet/tx/c303ce9f6cd4c1296f157eaabd6e0e0db769769ebb25e9307f0a330f0f87c4c6) supplied three signatures from the agent, a synthetic ML-DSA-44 key and a software ES256 authenticator. The [owner and guardian revoked the agent](https://stellar.expert/explorer/testnet/tx/44018abb14325b7cf41e9b390db5ba9d7d761a2a351fbde20b6a997014696c5d). The owner and ML-DSA signer returned the remaining 0.40 to the fee payer and the account closed the run with a zero balance.

The runner simulated the same signed 0.10 escalation before and after revocation. It passed at ledger 6297619 and failed at 6297621 with unchanged balance and counters. The [receipt](../../deployments/guarded.json) records this observation separately from the eight signed transaction envelopes. The [journal](../../docs/TRANSACTIONS.md#guarded-account-with-delegated-spending-and-revocation) also records the Friendbot transaction. This run used disposable software factors. The [Muse browser payment](../../deployments/muse-console.json) used public EEG with v1.

From the repository root, use Node from `.node-version` to verify the signed envelopes and factors offline. The second command also checks ledger inclusion, fees and deployed code against Stellar RPC while transaction history is available.

```sh
node packages/sdk/src/guarded.mts --verify deployments/guarded.json
node packages/sdk/src/guarded.mts --verify-rpc deployments/guarded.json
```

To run a **new public testnet exercise**, build the contract and explicitly submit nine transactions including Friendbot. This creates fresh keys in memory, publishes only public factors, and records progress in `deployments/transactions.local.md`. The runner writes public receipts to `deployments/guarded-<payer>.local.json`.

```sh
make contracts
node packages/sdk/src/guarded.mts --submit-testnet
```

## Authorization

The constructor takes one `GuardedConfig`. The deployer selects a Stellar Asset Contract, merchant, trusted verifier, SHA-256 commitment to a neural public key, distinct Ed25519 agent and guardian keys, an ES256 owner public key, an exclusive `agent_until` Unix timestamp and three positive integer allowances in ascending order (`agent_limit`, `everyday_limit`, `daily_limit`). Verify the configuration and verifier bytecode before assigning value. A Wasm address alone cannot establish provenance.

The contract accepts one context. The caller supplies `Proof` with a `u32` rule and the fields `agent`, `guardian`, `neural`, `owner`. Include every field, encoding absent factors as `Void`. Extra or missing factors fail. Use [address-bound V2 credentials](https://developers.stellar.org/docs/build/guides/transactions/signing-soroban-invocations) and a fresh nonce. The [Soroban host](https://github.com/stellar/rs-soroban-sdk/blob/v30.0.0/soroban-sdk/src/auth.rs) checks nonce reuse and signature expiration. The account receives the host payload and contexts and cannot inspect which credential variant produced them.

All factors bind the [OpenZeppelin digest](../../docs/research/R2-accounts.md#authorization-and-encoding) over the wallet, host payload and one-element rule vector. `auth_digest` exposes the pinned implementation. Agent and guardian sign the 32 raw digest bytes using Ed25519. The owner uses that digest as a WebAuthn challenge. The neural field contains the XDR bytes of `SignatureData`. The external verifier checks the commitment and the [Protocol 30](../../docs/research/R1-stellar.md) ML-DSA signature under `noha:auth:v1`. This contract cannot verify how a signer obtained its key or establish human liveness.

| Rule | Exact operation | Required factors |
| --- | --- | --- |
| 0 | Account `heartbeat()` | Neural |
| 1 | Direct transfer within the remaining everyday allowance | Neural and recent heartbeat |
| 2 | Direct transfer crossing that allowance | Neural, owner and recent heartbeat |
| 3 | Agent transfer within both agent and everyday allowances | Agent |
| 4 | Agent transfer crossing either allowance | Agent, neural and recent heartbeat. Add owner when crossing the everyday allowance. |
| 5 | Account `propose(next, revision)` | Owner and guardian |
| 6 | Account `cancel(next, revision)` | Owner and guardian |
| 7 | Account `recover(next, revision)` | Owner and guardian after the delay |
| 8 | Account `revoke()` | Owner and guardian |

Transfers must be `transfer(account, recipient, positive_i128)` on the configured asset. Use ordinary addresses. Both agent paths require the configured merchant and a ledger close time strictly before `agent_until`. Neural transfers require a heartbeat aged 0–90 ledger seconds inclusive. A signed heartbeat can be submitted until its authorization expires, so use short expiration ledgers.

## Owner passkey

Whenever the table requires the owner, [the local WebAuthn policy](src/passkey.rs) requires an ES256 assertion. There is no Ed25519 fallback. `GuardedConfig.owner` is the 65-byte uncompressed SEC1 P-256 public key. The constructor checks its prefix and rejects all-zero coordinates. Actual point validation occurs at signature verification. Confirm the key before use.

Encode `Proof.owner` as opaque bytes containing the canonical XDR of [OpenZeppelin's WebAuthnSigData](https://github.com/OpenZeppelin/stellar-contracts/blob/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts/src/verifiers/webauthn.rs). Preserve the original client JSON and authenticator bytes. Convert the browser's DER signature to 64-byte big-endian `r || s`, normalizing to low S.

The local profile pins RP ID `localhost` and origin `http://localhost:3000`. It requires a `webauthn.get` ceremony, the unpadded base64url challenge, `crossOrigin: false` and both user presence and verification. Only 37-byte authenticator data without extensions is supported. The parser is deliberately narrow and may reject other browsers' optional JSON members. See the [WebAuthn verification procedure](https://www.w3.org/TR/webauthn-2/#sctn-verifying-assertion). Registration, attestation and tracking the authenticator counter are outside this contract. The Rust tests use an ephemeral software authenticator, so those checks do not establish possession of a hardware device.

## Shared state and recovery

`state()` returns `spent`, `agent_spent`, `day`, `heartbeat`, `pending`, `ready_at`, `revision` and `revoked`. Every successful transfer consumes the shared daily total. Both agent routes consume the agent total. The contract checks cumulative spending including the proposed amount, which prevents splitting a large purchase within one day to evade a factor. No route can exceed `daily_limit`. Failed transfers roll back the counters. Fixed UTC day buckets use ledger timestamp divided by 86,400. Adjacent buckets permit spending near either side of midnight.

Rule 8 permanently disables both agent routes. It leaves the heartbeat, counters and owner routes in place. A repeated revocation fails. Midnight rollover and neural key recovery preserve revocation.

Recovery replaces only the neural commitment. `next` is a nonzero 32-byte commitment distinct from the current value and `revision` starts at zero. A proposal suspends spending and clears presence. Both signed resolution paths must name the same commitment and revision. Cancellation works immediately. Rotation requires at least 86,400 ledger seconds from proposal inclusion. Resolution advances the revision, preserving any same-day spending and leaving presence cleared. There is no proof of possession of the new key. An invalid replacement or unavailable administrative signer can strand funds. The contract provides no arbitrary execution, upgrade or policy mutation path.

## Local checks

Run from `contracts/` with Stellar CLI 30.0.1.

```sh
cargo test --locked -p noha-guarded
stellar contract build --locked --package mldsa-verifier
stellar contract build --locked --package noha-guarded
cargo test --locked -p noha-guarded -- --ignored
cargo build --locked -p noha-guarded --example agent
```

In agent mode [the example](examples/agent.rs) reads exactly 6,184 public bytes from standard input, in order 32 commitment, 1,312 ML-DSA-44 public key, 2,420 heartbeat signature and 2,420 payment signature. The isolated network is `Noha isolated agent v1`. The host starts at ledger 1000, timestamp 10000. Account and merchant contract IDs use byte `04` and `05` repeated 32 times respectively. Both authorizations expire at ledger 1100. Rule 0 uses nonce 101. Rule 4 uses nonce 102 for a transfer of 15 raw test units.

The local host funds 500 units, permits an agent purchase of 5 against an allowance of 10, rejects an off-list recipient, rejects excess autonomous spending, then tests the signed escalation before and after the heartbeat. It checks the missing neural factor, rejects replay, verifies the 480-unit closing balance and confirms that both spending counters equal 20. Require successful process exit and the final `verified` line. Partial progress output alone is insufficient.

With `--passkey`, append a fresh positive 8-byte big-endian nonce greater than 102, a 65-byte public key, a compact 64-byte signature, 37 bytes of authenticator data, a 2-byte big-endian client data size and that many original bytes. Rule 2 replaces rule 4. The amount is 150, everyday allowance 100 and daily cap 300. The [browser proof](../../docs/PROOF.md) tests missing factors, joint approval and duplicate rejection. Only public proof bytes enter either example.

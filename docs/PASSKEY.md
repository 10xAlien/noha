# Local guarded account passkey

The [V2 account](../contracts/noha-guarded/src/lib.rs) requires an ES256
WebAuthn assertion for the owner. Ed25519 keys have separate agent and guardian
roles. Neither can substitute for the owner. The [Guarded testnet account](../contracts/noha-guarded/README.md)
uses separate credentials from the V1 browser wallet.

| Action | Required approvals |
| --- | --- |
| Transfer taking daily spending above the everyday limit | Fresh heartbeat, neural signature and owner passkey |
| Delegated transfer above that same limit | All three plus the agent signature |
| Propose, cancel or complete a neural signer change | Owner passkey and guardian signature on each call |
| Permanently revoke the agent under rule 8 | Owner passkey and guardian signature on `revoke()` |

The daily cap still applies. Crossing only the agent budget requires a fresh
heartbeat, neural approval and the agent signature. The account rejects
unexpected factors as well as missing ones.

The [testnet exercise](../deployments/guarded.json) used a disposable software ES256 owner,
a synthetic neural key and separate Ed25519 keys for the agent and guardian. The same
agent authorization passed simulation before revocation and failed afterward. The
owner and neural signer could still spend directly. Run `make verify-archive` to check
the eight signed Guarded envelopes and their factors. The two simulation results are
observations from the run and created no ledger entries.

## Run the verifier tests

From the repository root with Rust dependencies cached, run

```sh
cd contracts
cargo test --locked --offline -p noha-guarded --lib passkey::
cargo clippy --locked --offline -p noha-guarded --lib --tests -- -D warnings
```

The [software authenticator](../contracts/noha-guarded/src/passkey/test.rs)
creates disposable P-256 keys and signs assertions independently of the
verifier. It signs incorrect origins, RP hashes, flags and malformed JSON to
exercise the policy even when the signature is valid. Other tests change
the account, rule, payload, signature, key or XDR. These tests require no
browser, OS keychain, ledger submission or real user credential.

Run the separate browser proof with `make proof-passkey` from the
repository root, or `NOHA_BROWSER=chrome make proof-passkey` with installed
Chrome. Each case registers a new virtual CTAP2 authenticator in an isolated browser context. A valid assertion and neural proof authorize a 150-unit transfer. Either alone fails. The duplicate must fail while a second payment would still fit the daily cap. See the [local call log](LOCAL_TRANSACTIONS.md). Simulated UP and UV
cannot establish that a person reviewed or approved a transaction.

## Assertion format

1. Provision `GuardedConfig.owner` with the 65-byte uncompressed SEC1 P-256
   public key (`04 || X || Y`). Credential selection and registration happen
   outside the contract.
2. Build `AuthDigestPreimage` with the guarded account address, the host
   signature payload and `context_rule_ids = [rule]`. Use the 32-byte SHA-256
   digest of its Soroban XDR as the browser challenge. The local AddressV2
   payload binds the network, account, nonce, expiration ledger and invocation.
   Soroban enforces single use. The assertion verifier alone is stateless.
3. Request `webauthn.get` with RP ID `localhost` and user verification required.
   The original `clientDataJSON` must contain that type, the exact origin
   `http://localhost:3000`, boolean `crossOrigin: false` and the challenge as
   43 unpadded base64url characters. The only optional member is a string
   `other_keys_can_be_added_here`. The 1,024-byte limit includes all spaces.
   Duplicate members, escapes, control characters and `topOrigin` are rejected.
4. Keep the original 37 bytes of `authenticatorData`. They hold the SHA-256
   hash of `localhost`, one flags byte and four counter bytes. Allowed flags
   are `0x05`, `0x0d` and `0x1d`. All require UP and UV. Backup state requires
   backup eligibility. Extensions and attested data are excluded.
5. Strictly decode the browser's DER signature and convert it to low-S
   `R || S` (64 bytes). Set `Proof.owner` to the canonical Soroban XDR bytes
   of OpenZeppelin `WebAuthnSigData` with `signature`, `authenticator_data`
   and `client_data`. Preserve both signed inputs byte for byte. A false
   result or host error denies authorization.

See [R12](research/R12-passkeys.md) for the verifier review and the limits
of localhost, key provisioning and counter handling.

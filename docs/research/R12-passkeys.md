# R12 · A WebAuthn owner for the local guarded account

## Findings

The [WebAuthn assertion procedure](https://www.w3.org/TR/webauthn-3/#sctn-verifying-assertion)
checks the credential, ceremony, challenge, origin, frame context, relying party
(RP) ID hash, authenticator flags and signature. A relying party can require
user verification (UV) as well as user presence (UP). The authenticator signs
the original authenticator data followed by the SHA-256 hash of the original
client JSON. Parsing and reserializing that JSON can change the signed bytes.

The [pinned OpenZeppelin verifier](https://github.com/OpenZeppelin/stellar-contracts/blob/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts/src/verifiers/webauthn.rs)
validates the ceremony, the first 32 payload bytes as the challenge, UP, UV,
backup flag consistency and ES256. It explicitly leaves origin, RP ID hash,
counter checks, extensions and registration attestation to other layers.
Its JSON parser reads only the ceremony and challenge.

The [WebAuthn ES256 signature format](https://www.w3.org/TR/webauthn-3/#sctn-signature-attestation-types)
uses ASN.1 DER. The [Soroban P-256 primitive](https://docs.rs/soroban-sdk/latest/soroban_sdk/crypto/struct.Crypto.html#method.secp256r1_verify)
expects a 65-byte uncompressed public key and a 64-byte signature. Clients
must decode the DER integers, normalize S to the lower half of the curve order
and encode each scalar as 32 big-endian bytes. The native host tests exercise
both halves of the same valid signature and require rejection of the high-S form.

## Decision

Use the [OpenZeppelin authorization digest](https://docs.openzeppelin.com/stellar-contracts/accounts/authorization-flow)
as the entire 32-byte challenge. Restrict the local account to a single call
and rule. Bind the current account, host payload and rule before asking for
any factor. Soroban checks nonce reuse and ledger expiration. The signed
authenticator counter is advisory. The local verifier stores no counter history.

The [local policy](../../contracts/noha-guarded/src/passkey.rs) runs before
OpenZeppelin verification. Require the exact origin, explicit same-origin
ceremony, RP hash and a bounded assertion without extensions. Parse unique
JSON members independently of their order. Permit the optional string
[Chromium adds to discourage byte matching](https://chromium.googlesource.com/chromium/src/%2B/master/content/browser/webauth/client_data_json.md).
Reject other additions, escaped strings and control characters. This narrow
profile can reject otherwise valid WebAuthn clients. See the
[accepted wire format](../PASSKEY.md).

## Remaining risks

Localhost is a test origin. Any process serving that origin can influence
what the browser asks the user to approve. The contract trusts the provisioned
public key and cannot establish device provenance, authenticate registration
or prove which transaction details a person saw. Backup-eligible credentials
are accepted. There is no clone detection or passkey replacement flow.
Deployment would require a controlled HTTPS origin, authenticated enrollment,
an owner-key recovery policy, independent transaction review and testing on
the intended browser and authenticator combinations.

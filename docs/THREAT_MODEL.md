# Threat model

Noha aims to protect account authorization, private signing material and
biometric data. The public replay, synthetic mock, local presence machine,
signing gate and Soroban contracts are separate components. No end-to-end
proof of a live human approving a transfer follows from their individual tests.

## Trust boundaries

| Boundary | Current control | Residual risk |
| --- | --- | --- |
| Browser ↔ local services | Loopback binding, host and origin filters, mode labels and validated event producers. Only mock mode emits synthetic sample frames. Replay emits public summaries and selected aggregate metrics. | Local clients can connect without credentials. Mock approvals and Attack Lab outcomes are scripted. Treat UI state and displayed intent text as untrusted. |
| Sensor ↔ [presence machine](PRESENCE.md) | Fresh categorical windows, session reset, single-use intent-bound challenges, simulated/live separation and cooldown. | Inputs come from a trusted caller. No authenticated capture or validated blink detector exists. Impostors, recordings, edited or synthetic signals remain unquantified. Restart loses throttling. |
| Engine ↔ [vault](../services/neuro/noha/vault/README.md) | An encrypted BCH helper gates a separately wrapped random ML-DSA seed. ML-KEM recovery retains that gate. | A compromised process can access plaintext. Helper disclosure can aid offline guessing. BCH timing varies and buffer erasure is best effort. No protected persistent keystore exists. |
| Backup ↔ device | Restore binds the expected account commitment. Unlock checks the recovered signer. | Authenticate the recovery public key separately. Reissue preserves the signer, so old backups or old credentials with their keys and matching input can remain useful. |
| SDK ↔ signer | The [SDK](../packages/sdk/src/index.ts) builds a testnet, address-bound authorization for a single invocation. | The signer callback receives a digest and context. These alone cannot tell the user which transfer they approve. Independently verify the full preimage in the engine. |
| Fee payer ↔ contract | The ML-DSA verifier checks the committed key and domain. [OpenZeppelin](https://docs.openzeppelin.com/stellar-contracts/accounts/authorization-flow) binds the account and rule IDs. [Soroban](https://developers.stellar.org/docs/learn/fundamentals/contract-development/authorization) checks nonce and expiry. | A fee payer cannot substitute its envelope signature for account authorization. A submitter can delay or withhold authorized work. Classic fee payment still uses Ed25519. |
| Account ↔ dependencies | One signer and context per authorization. Only the configured heartbeat and positive transfer routes are exposed. Transfers also require the rolling ledger cap. | Constructor inputs and dependency code are trusted. Any recipient is allowed within the cap. There is no independent passkey, guardian or timelock. |

## Meaning of presence

The [policy](../contracts/presence-policy/src/lib.rs) checks the age of the
most recent authorized heartbeat for the account and spending rule. The
[account](../contracts/noha-account/src/lib.rs) sets an inclusive 90-second
window using ledger time. A delayed, still-valid heartbeat starts its window
when executed. Local lock therefore cannot guarantee an exact cutoff measured
from headset removal. The same signer can refresh and spend. The chain has
no independent evidence of EEG origin, live contact or human intent.

See [security precautions](SECURITY.md) before any integration.

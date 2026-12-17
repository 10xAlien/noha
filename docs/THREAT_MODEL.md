# Threat model

Noha separates account authorization from local signing and biometric checks.
The [public EEG testnet run](INTENT.md) exercises the matcher, local presence,
signing gate and Soroban account together. Its simulated blink response cannot establish live consent.

The [browser test](INTENT.md#browser-approval) uses recordings from two visits. Its local 90-second unlock and on-chain heartbeat are separate clocks. A public recording can be replayed. The transaction proves which key signed the intent. It does not establish live consent.

## Trust boundaries

| Boundary | Current control | Residual risk |
| --- | --- | --- |
| Browser ↔ local services | Loopback binding, host and origin filters, mode labels and validated events. Vault changes require an allowed origin and a custom header. [Attack Lab](CONTROLS.md) separates fresh testnet receipts, local mock checks and archived evidence. | Local programs can supply these headers. Tabs share a vault. Treat the browser and host as trusted for intent review. A failed transfer establishes ledger rejection only. |
| [Recorded visits](RECORDINGS.md) ↔ local wallet | Pinned public inputs or private files with dates and checksums. A return reading unlocks the signer. Each approval uses a separate reading within that window. | Recorded signals can be copied and replayed. Operator-supplied dates cannot prove acquisition time. [Other participants](metrics.md) achieved verified signatures. Signal summaries and receipts can reveal activity. |
| Replay wallet ↔ [browser passkey](../services/neuro/noha/passkey.py) | Optional ES256 enrollment on localhost. Above 100 XLM, a registered credential must verify the same digest as the neural signer with user verification required. | The operator trusts enrollment and the browser display. The threshold applies per payment. Smaller payments remain subject to the shared local spending cap. |
| Replay wallet ↔ [desktop storage](../services/neuro/noha/vault/session_store.py) | Optional encrypted session files with a Keychain-held key and version reference. Unlock state ends on restart. | A compromised process can access decrypted state. The session includes both ML-KEM recovery material and the backup. Loss of the protected state can strand the local credential. |
| Sensor ↔ [presence machine](PRESENCE.md) | Fresh categorical windows, session reset, single-use intent-bound challenges, simulated/live separation and cooldown. | Inputs come from a trusted caller. The [detector](LIVENESS.md) has no live validation. [Other participants](../ml/RECOVERY.md) sometimes pass both checks. The local inlet cannot authenticate a sensor or prevent edited signals. Restart loses throttling. |
| Engine ↔ [vault](../services/neuro/noha/vault/README.md) | An encrypted BCH helper gates a separately wrapped random ML-DSA seed. ML-KEM recovery retains that gate. | A compromised process can access plaintext. Helper disclosure can aid offline guessing. BCH timing varies and buffer erasure is best effort. The [storage experiment](LOCAL_VAULT.md) tests a simulated device store. |
| Backup ↔ device | Restore binds the expected account commitment. Unlock checks the recovered signer. | Authenticate the recovery public key separately. Reissue preserves the signer, so old backups or old credentials with their keys and matching input can remain useful. |
| SDK ↔ signer | The [SDK](../packages/sdk/src/index.ts) builds a testnet, address-bound authorization for a single invocation. | The [EEG child](INTENT.md) reconstructs fixed calls but trusts the parent for payer, wallet and ledger height. No trusted human confirmation surface exists. |
| Fee payer ↔ contract | The ML-DSA verifier checks the committed key and domain. [OpenZeppelin](https://docs.openzeppelin.com/stellar-contracts/accounts/authorization-flow) binds the account and rule IDs. [Soroban](https://developers.stellar.org/docs/learn/fundamentals/contract-development/authorization) checks nonce and expiry. | A fee payer cannot substitute its envelope signature for account authorization. A submitter can delay or withhold authorized work. Classic fee payment still uses Ed25519. |
| Testnet V1 ↔ dependencies | One signer and context per authorization. Only the configured heartbeat and positive transfer routes are exposed. Transfers also require the rolling ledger cap. | Constructor inputs and dependency code are trusted. Any recipient is allowed within the cap. There is no independent passkey, guardian or timelock. |
| Guarded V2 ↔ owner | [ES256 assertion](PASSKEY.md) bound to an account action and nonce. | Registration and localhost are trusted. Virtual device checks establish interoperability only. |
| Guarded V2 ↔ agent | One merchant, expiry, shared spending cap and escalating factors. | Autonomous spending inside the remaining budget needs no heartbeat. An owner assertion plus guardian signature permanently revokes the agent. |
| Guarded V2 ↔ guardian | Owner plus guardian freeze transfers and wait a ledger day before replacing the signer. | No new-key possession check. Compromised administrative keys can install a replacement. Loss of either can disable recovery. |

## Meaning of presence

The replay wallet uses the engine clock and signed local challenges. Its 90-second window describes a recorded-signal session. A valid receipt proves a signature on the specified instruction. It establishes neither current wearer presence nor settlement on Stellar.

The [policy](../contracts/presence-policy/src/lib.rs) checks the age of the
most recent authorized heartbeat for the account and spending rule. The
[account](../contracts/noha-account/src/lib.rs) sets an inclusive 90-second
window using ledger time. A delayed, still-valid heartbeat starts its window
when executed. Local lock therefore cannot guarantee an exact cutoff measured
from headset removal. The same signer can refresh and spend. The chain has
no independent evidence of EEG origin, live contact or human intent.

See [security precautions](SECURITY.md) before any integration.

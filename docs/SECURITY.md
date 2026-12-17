# Security status

**Use disposable test assets only.** The
[account](../contracts/noha-account/README.md) has one immutable signer and no
recovery, upgrade or key replacement route. A lost signer can strand the full
balance. A compromised signer can authorize both heartbeats and transfers
subject to the spending cap. Retire the account after any suspected compromise.

## Safe local use

- Keep web and engine processes on loopback. Tabs share local state. Vault state and change requests require a permitted origin and custom header. Local clients can supply both. The host and browser must be trusted.
- MOCK uses synthetic data, in-memory balances and a practice recovery code. REPLAYED uses the [cross-day vault](RECORDINGS.md) to sign local instructions. Both local wallets simulate transfers. The separate [Stellar screen](INTENT.md#browser-approval) submits one fixed return payment after two explicit reviews. Testnet is disabled by default for imported files and persistent vaults. The opt-in setting is `NOHA_TESTNET=1`. The [receipt verifier](../services/neuro/noha/receipt.py) checks signatures independently. Supply the commitment copied at enrollment to pin the expected signer.
- The optional [browser passkey](../services/neuro/noha/passkey.py) requires an unlocked vault, user verification and `http://localhost:3000`. Once registered, payments over 100 XLM require the passkey and a separate EEG reading. The engine checks both against the same payment digest.
- Keep private recordings, summaries, credentials, receipts and backups out of Git. The [local importer](RECORDINGS.md#privacy-and-file-integrity) creates unencrypted signal files. Use a private directory on a trusted device. Use a separate directory for encrypted wallet state.
- Use only public replay or synthetic inputs for testnet payments. Review
  [recorded error counts](metrics.md) before interpreting a successful unlock.
- Treat any ledger activity as public. A key commitment saves storage. An
  authorization still discloses the public key and signature, and heartbeat
  timing can reveal usage patterns.

## Before a testnet account receives assets

1. Check the testnet passphrase, protocol support, reviewed dependency revision
   and deployed Wasm hashes against local builds. Verify the contract addresses
   independently of the deployment manifest. The constructor trusts its verifier
   and policy addresses. Uploading the account code alone creates no wallet.
2. Confirm both rules, the public-key commitment, the intended Stellar Asset
   Contract, the cap in smallest units and the period in ledgers. The account
   can transfer only that asset. There is no high-value or agent path.
3. Keep the fee payer separate. Confirm transaction results on testnet before
   recording receipts. Local signatures and host tests provide no ledger evidence.

## Local research limitations

- The [local experiment](AUTHENTICATION.md) keeps both factors in one process. A live inlet requires explicit consent. It has no payment capability. Publisher network isolation remains the operator's responsibility.
- The [measured results](../ml/RECOVERY.md) include successful unlocks by other participants. Do not treat repeated scores, BCH and a simulated blink as independent authentication factors.
- The [EEG testnet integration](INTENT.md) binds its two signatures to fixed calls. The SDK supplies the initial wallet, payer and ledger context. Browser review assumes a trusted host and browser. The engine checks the exact digests again.

## Before using a network signer with personal data

- Authenticate the engine caller and isolate sessions. Keep keys and local
  presence decisions inside the engine. Never accept a browser-supplied
  liveness verdict or provide a generic signing endpoint.
- Independently decode the invocation and recompute the authorization digest
  from the confirmed intent, network, account, contract, arguments, rule,
  nonce and short expiration. Confirm the recipient and amount through a
  trusted local surface. Check presence again immediately before signing.
- Never stockpile signed heartbeats. Stop new signatures and discard queued
  work on lock. Previously released signatures may remain usable until expiry.
- Validate device isolation, rollback resistance and throttling independently. Establish consent, retention and deletion procedures for biometric data.

## Experimental cross-day credentials

The [historical drift experiment](../ml/DRIFT.md) runs offline. [Public enrollments](../ml/WEIGHTED.md) use weighted pooling and an encrypted helper. Imported cap recordings have a separate cutoff. The [home headset trial](../ml/INDEPENDENT.md) produced other-person signatures on every run. Electrode labels alone cannot establish a compatible recording setup. With the correct device factor and no matcher, a test produced 52 signatures on 675 other-person probes. Even with the sealed cutoff, the joint model signed for other people in [all three runs](../ml/CROSSDAY.md). Matching and decoding share signal evidence. Recordings can be replayed. Keep these credentials isolated from network spending.

The replay engine pauses signing for 30 seconds after three failed key recoveries. It keeps the wallet in memory unless the operator configures [macOS Keychain storage](../services/neuro/noha/vault/session_store.py). A restart closes the unlock window. The ML-KEM backup and recovery key share the same session. Restore exercises signer continuity on this device. It cannot recover a lost device independently.

## Checks and reporting

Run `make setup`, `make check` and `make test`. Follow the
[account instructions](../contracts/noha-account/README.md#reproduce-locally)
for native and Wasm checks. See the [threat model](THREAT_MODEL.md) for
residual risks. Report suspected issues privately to the project owner with
the affected revision and a redacted description. Exclude keys, recordings
and identifying details.

## Local containment controls

[Guarded V2](../contracts/noha-guarded/README.md) runs in the local host only. Its agent may spend within a fixed budget without a heartbeat. Larger delegated transfers require a fresh heartbeat and neural signature, plus the owner passkey when the everyday allowance is exceeded. A [virtual authenticator](PASSKEY.md) tests the verifier with simulated presence and verification. It supplies no independent evidence of a human decision. Registration remains trusted. A compromised signer can refresh its own heartbeat. A compromised agent can spend its remaining allowance until expiry. The 24-hour recovery delay assumes the owner and guardian keys remain independent and available.

The [storage experiment](LOCAL_VAULT.md) uses private temporary files and a simulated device store. Separate backups of the file and counter, a compromised host, lost administrative keys or an invalid replacement commitment can cause loss of confidentiality or access. The native Keychain adapter remains untested. The [shape and phase model](../ml/PHASE.md) verified two of 1,125 other-person attempts per recorded run. The [sequential proof](../ml/PACED.md) also contains a wrong-person signature on its restored short probe. These results describe recorded data and local verification.

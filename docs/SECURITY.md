# Security status

**Use disposable test assets only.** The
[account](../contracts/noha-account/README.md) has one immutable signer and no
recovery, upgrade or key replacement route. A lost signer can strand the full
balance. A compromised signer can authorize both heartbeats and transfers
subject to the spending cap. Retire the account after any suspected compromise.

## Safe local use

- Keep the web and engine processes on loopback. The mock shares state across
  tabs. Both services accept clients without an Origin header. Their host and
  browser-origin checks provide no caller authentication.
- The [Neural Console](ARCHITECTURE.md) has no signing capability. Its MOCK
  mode uses synthetic data, in-memory balances and a public demo code for
  recovery. Use only mock kit files in the browser. Keep private recordings,
  templates, helper data, device keys and real recovery material out of Git.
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
   recording receipts. Local host tests and mock responses provide no receipts.

## Local research limitations

- The [local experiment](AUTHENTICATION.md) keeps both factors in one process. A live inlet requires explicit consent. It has no payment capability. Publisher network isolation remains the operator's responsibility.
- The [measured results](../ml/RECOVERY.md) include successful unlocks by other participants. Do not treat repeated scores, BCH and a simulated blink as independent authentication factors.
- The [EEG testnet integration](INTENT.md) binds its two signatures to fixed calls. The parent supplies the initial wallet, payer and ledger context. It is a disposable integration test without trusted human review.

## Before using a persistent signer

- Authenticate the engine caller and isolate sessions. Keep keys and local
  presence decisions inside the engine. Never accept a browser-supplied
  liveness verdict or provide a generic signing endpoint.
- Independently decode the invocation and recompute the authorization digest
  from the confirmed intent, network, account, contract, arguments, rule,
  nonce and short expiration. Confirm the recipient and amount through a
  trusted local surface. Check presence again immediately before signing.
- Never stockpile signed heartbeats. Stop new signatures and discard queued
  work on lock. Previously released signatures may remain usable until expiry.
- Implement protected key storage, rollback resistance, persistent throttling
  and a consent and deletion workflow before storing personal data.

## Experimental cross-day credentials

Only use the [drift and day profiles](../ml/DRIFT.md) in isolated offline experiments. A test with the correct device factor and no matcher produced 52 signatures on 675 different-person probes. Even with a cutoff authenticated inside the helper, the joint model signed for other people in [all three runs](../ml/CROSSDAY.md). Shared projection evidence makes matching and decoding correlated. Treat the encrypted helper as sensitive biometric data. This study neither persists device factors nor proves liveness. Keep these profiles out of payment and live approval flows.

## Checks and reporting

Run `make setup`, `make check` and `make test`. Follow the
[account instructions](../contracts/noha-account/README.md#reproduce-locally)
for native and Wasm checks. See the [threat model](THREAT_MODEL.md) for
residual risks. Report suspected issues privately to the project owner with
the affected revision and a redacted description. Exclude keys, recordings
and identifying details.

## Local containment controls

[Guarded V2](../contracts/noha-guarded/README.md) runs in the local host only. Its agent may spend within a fixed budget without a heartbeat. Larger delegated transfers require a fresh heartbeat and neural signature, plus the owner passkey when the everyday allowance is exceeded. A [virtual authenticator](PASSKEY.md) tests the verifier with simulated presence and verification. It supplies no independent evidence of a human decision. Registration remains trusted. A compromised signer can refresh its own heartbeat. A compromised agent can spend its remaining allowance until expiry. The 24-hour recovery delay assumes the owner and guardian keys remain independent and available.

The [storage experiment](LOCAL_VAULT.md) uses private temporary files and a simulated device store. Separate backups of the file and counter, a compromised host, lost administrative keys or an invalid replacement commitment can cause loss of confidentiality or access. The native Keychain adapter remains untested. The [shape and phase model](../ml/PHASE.md) verified two of 1,125 other-person attempts per recorded run. The [sequential proof](../ml/PACED.md) also contains a wrong-person signature on its restored short probe. Keep every cross-day variant isolated from personal identities and network spending.

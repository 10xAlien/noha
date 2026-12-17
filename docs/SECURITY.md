# Security status

**Unaudited testnet prototype. Use disposable test assets only.** The
[account](../contracts/noha-account/README.md) has one immutable signer and no
recovery, upgrade or key replacement route. A lost signer can strand the full
balance. A compromised signer can authorize both heartbeats and transfers
subject to the spending cap. Retire the account after any suspected compromise.

## Safe local use

- Keep the web and engine processes on loopback. The mock shares state across
  tabs. Both services accept clients without an Origin header. Their host and
  browser-origin checks provide no caller authentication.
- For payments use only public replay or synthetic test inputs.
  The [pilot](../ml/MODEL_CARD.md) is unsuitable for authentication. The viewer
  has no signing capability. Keep recordings, templates, helper data, device
  keys, recovery material and logs containing these values out of Git.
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

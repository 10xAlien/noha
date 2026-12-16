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
- Use only the [public replay](../data/README.md) or synthetic mock inputs.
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

## Before connecting a signer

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
  and a consent and deletion workflow before processing personal data.

## Checks and reporting

Run `make setup`, `make check` and `make test`. Follow the
[account instructions](../contracts/noha-account/README.md#reproduce-locally)
for native and Wasm checks. See the [threat model](THREAT_MODEL.md) for
residual risks. Report suspected issues privately to the project owner with
the affected revision and a redacted description. Exclude keys, recordings
and identifying details.

# Testnet signing intent

The Python signer can reconstruct two types of authorization for the disposable demo. It takes a contract wallet, classic payer account, rule ID, signed 64-bit nonce and positive 32-bit expiration ledger. On the browser path the reviewed transfer pins the destination and amount. The engine fixes the network, native asset and method, and constructs the authorization without nested calls.

| Rule | Approved invocation |
| --- | --- |
| 0 | `heartbeat(wallet, 1u32)` on the [pinned presence deployment](../deployments/testnet.json). The argument selects the everyday spending rule. |
| 1 | `transfer(wallet, recipient, stroops)` on the testnet native asset contract. The amount is 0.01–1.00 XLM in increments of 0.01. By default the recipient is the testnet fee payer. |

[The implementation](../services/neuro/noha/intent.py) uses the [Stellar Python SDK](https://stellar-sdk.readthedocs.io/en/latest/api.html) to build one invocation with no children. It hashes the [address-bound authorization XDR](https://github.com/stellar/stellar-xdr/blob/master/Stellar-transaction.x) with SHA-256. That preimage includes the testnet network ID, nonce, expiration ledger, wallet and invocation. The signer then hashes the Soroban struct containing `account`, `context_rule_ids` and `signature_payload` in [OpenZeppelin's field order](research/R2-accounts.md#authorization-and-encoding). Send the resulting 32 bytes to the gate under `noha:auth:v1` only after approval.

## Session responsibilities

The function is deterministic and offline. It cannot verify who paid the fee, authenticate a wallet deployment, check the latest ledger or track prior approvals. The surrounding session must approve and pin the wallet and payer together, allow only [eligible heartbeats](PRESENCE.md#docker-replay), then allow one reviewed payment. The heartbeat does not contain the payer. The payment commits to the reviewed recipient and amount, independent of who submits the outer transaction.

Preserve nonces as signed decimal strings across JSON and parse them into integers without passing through a JavaScript `Number`. Check expiry against a recent trusted ledger. Compare the proposed digest against the independently reconstructed bytes and reject any discrepancy before signing. Historical proof checks use the [archived manifest](../deployments/testnet-archive.json).

## Browser approval

This section covers the native console that `make demo-native` starts. The [wallet in Docker and on Vercel](PRESENCE.md#docker-replay) builds and signs its transactions in the browser.

The [guided setup](RECORDINGS.md) unlocks a signer before either network review. **Create and fund** starts a [disposable SDK process](../packages/sdk/src/console.mts). It checks the testnet passphrase, protocol and shared contracts, creates a wallet for the enrolled public commitment and deposits the reviewed amount. The native payment runner generates a disposable fee payer. The review expires after 30 minutes or when the engine stops.

**Approve with your mind** binds the current vault revision, commitment, session, account, amount and recipient to a single payment. The [engine](../services/neuro/noha/testnet.py) checks order, nonces, expiry and distinct readings. It rebuilds the two digests independently. Minute 4 signed the heartbeat in the [recorded run](TRANSACTIONS.md#browser-payment-with-cross-day-eeg). Minute 5 signed the payment after the heartbeat confirmed. The signer locks after signing. Each prepared submission is journaled before [submission](https://developers.stellar.org/docs/data/apis/rpc/api-reference/methods/sendTransaction). The browser shows confirmation after the ledger result and final balance check.

- `make test-onboarding` exercises the journey without creating a payer. `make test-stellar-ui` repeats the public payment in Chromium. Both require the public recording cache or access to the dataset.
- **Download proof** saves the signed deployment, funding, latest heartbeat and payment envelopes. Proofs from the earlier Docker console, such as [this one](../deployments/demo-payment.json), add earlier heartbeats in `priorHeartbeats`. For `n` earlier heartbeats, the verifier checks `4 + n` signed envelopes and `2 + n` ML-DSA authorizations. It rejects missing renewals and reused nonces. The archived browser examples have four envelopes each.
- Run `make verify-console FILE=proof.json` from the same checkout to verify a download. A download marked `local` uses `.noha/testnet.json` when that file exists. The earlier Docker console wrote it. To pin the signer, set `SIGNER` to the full hash copied at enrollment and run `make verify-console FILE=proof.json COMMITMENT="$SIGNER"`. Run `make verify-console` alone for the [archived example](../deployments/console.json).
- `node packages/sdk/src/verify.mts --receipt-rpc proof.json` also compares the signed envelopes, transaction status, ledger, timestamps and fees with Stellar RPC. The separate Friendbot creation transaction is in the [journal](TRANSACTIONS.md).

The [Muse payment](../deployments/muse-console.json) used Visit 4 A to unlock and authorize the heartbeat, then B to sign 0.25 test XLM. Both readings must come from the same return visit. A changed recipient, amount, signer or stale review is refused.

## Offline verification

Run `.venv/bin/pytest -q services/neuro/tests/test_intent.py` from the repository root. The fixed vectors were captured at the signer callback in [`authorizeTestnet`](../packages/sdk/src/index.ts) using `@stellar/stellar-sdk` 17.5.0. They use a synthetic C address from 32 bytes of `01` and a G address from 32 bytes of `02`. Each V2 entry started with an empty signature, zero expiration and the [demo invocation](../packages/sdk/src/smoke.mts). The callback received the digest after applying the final expiration ledger. Cases include the signed 64-bit nonce endpoints, both rules and a one-stroop increase as a negative control. No credentials, device, RPC or transaction submission are required.

## Check recorded testnet transactions

After `make deps`, run `make verify-testnet` from the repository root. This command uses read-only Stellar RPC calls. It needs no signing key, headset or EEG dataset. [Stellar RPC retains a limited history](https://developers.stellar.org/docs/data/apis/rpc/api-reference/methods/getTransaction). A missing transaction stops verification and leaves the older result unconfirmed.

The four earlier reports contain 22 transactions and 14 wallet authorizations. The [first payment](../deployments/first-payment.json) and [intermediate run](../deployments/intermediate.json) each include a deliberately damaged signature. The intermediate run was reconstructed from public records. Its unlock input remains unknown. Across all four reports there are 18 successful transactions, three invalid-signature controls and one expired-presence control.

[The receipt checker](../packages/sdk/src/verify.mts) verifies each signed transaction envelope, fee payer, ledger order, status and fees. It checks the account Wasm hash, deployment result and wallet configuration against the [archived deployment manifest](../deployments/testnet-archive.json) and the report's public key commitment. It requires the actual invocation and the authorized invocation to match the fixed call, including every argument. For each V2 entry, it checks the signer, rule, expiration and SHA-256 commitment of the revealed ML-DSA public key.

[The offline Python helper](../scripts/verify_receipts.py) rebuilds each digest, compares it with the SDK result and verifies the public ML-DSA-44 signature using `noha:auth:v1`. For each intentionally damaged signature, verification must fail and reversing the one-bit change must restore validity. The [expired-presence example](../deployments/expiry.json) has a valid signature. Its transaction failed 100 seconds after the prior heartbeat, outside the 90-second presence window.

In the [EEG replay](../deployments/eeg.json), the fee payer funded the wallet with one test XLM. The [heartbeat at ledger 6288254](https://stellar.expert/explorer/testnet/tx/14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac) refreshed rule 1. Five seconds later, the [payment at ledger 6288255](https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12) returned exactly one test XLM to that payer. These records establish which authorizations reached the ledger. They cannot establish how the signing key was unlocked, who wore a headset or whether anyone was live.

## Verify the public envelope archive without RPC

Run `make verify-archive` after installing the project dependencies. It checks the browser proof and transaction journal alongside the original archive. Use `node packages/sdk/src/verify.mts --offline` for the original archive alone. This works when historical testnet transactions have aged out of RPC. The [public archive](../deployments/wallet-envelopes.json) contains the testnet label and 22 signed transaction envelopes in base64 XDR, indexed by transaction hash. It excludes Friendbot funding, shared infrastructure deployment, RPC logs, signing secrets and sensor data.

The verifier checks the archive's SHA-256 pin (`21d74d413ffebdc4e6e1070bb2fc726aebfaf05c2550a5b1fab10d9cc98d1937`) and a separate pin over the deployment manifest and four receipt files. It rejects symbolic links, oversized files, missing transactions and noncanonical envelope encodings. It recomputes all testnet transaction hashes, checks the payer signatures and derives each wallet address from the signed creation arguments. The invocation, constructor, commitment and 14 independent ML-DSA checks use the same code as online verification. All 11 expected valid proofs must verify, including the stale-presence control. The remaining three must match the expected invalid-signature controls.

**Offline verification authenticates the signed requests.** Ledger inclusion, execution outcomes, return values, charged fees, ledger numbers and close times require independent ledger evidence. The recorded metadata supports consistency checks only. In particular, the 100-second gap comes from the saved receipts. Use `make verify-testnet` to check the records against read-only RPC while available. The online check always requires RPC.

To reproduce the capture while the RPC still has those transactions, run `node packages/sdk/src/verify.mts --capture`. Only the 22 pinned transaction hashes are queried. The command completes online and cryptographic checks before writing `deployments/wallet-envelopes.local.json`. An identical existing capture is accepted, and a differing file stops the command. Neither mode creates signatures or submits transactions.

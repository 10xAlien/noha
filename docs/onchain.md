# Stellar testnet evidence

The [release manifest](../deployments/testnet.json) records the public contract addresses, deployer accounts, Wasm hashes and transaction hashes. Docker and Vercel serve the same static wallet and deploy nothing when they start. Your browser creates the account when you select **Create and fund**, so each wallet has its own signer commitment and account.

## Current wallet

On 28 December 2026 a build of this release created [`CATVCCGTLBVWPKU354ANH3BCKLKXNZZQSK7SAF7TKMVYK3L3VUVEC5IY`](https://stellar.expert/explorer/testnet/contract/CATVCCGTLBVWPKU354ANH3BCKLKXNZZQSK7SAF7TKMVYK3L3VUVEC5IY). It runs [Guarded V2](../contracts/noha-guarded/README.md) and calls the shared [ML-DSA verifier](../contracts/mldsa-verifier/README.md). Stellar RPC returned the code of both, and it matches the [release checksums](../contracts/release/SHA256SUMS). [Compare its payments, its refused payment and its balances](BROWSER_RECEIPTS.md#release-account).

| Contract | Address | Code SHA-256 |
| --- | --- | --- |
| Guarded account | `CATVCCGTLBVWPKU354ANH3BCKLKXNZZQSK7SAF7TKMVYK3L3VUVEC5IY` | `f6bf2d77386b6cf0e4a67e5c1868a21342e6923a56f30b2367ee9abebab1415b` |
| ML-DSA verifier | `CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y` | `ae3b621725a8ea128333eaf72d0c7b6c0fb605ad889ef36beabd6992a4d77293` |

Check your own account the same way with the [Stellar CLI](https://developers.stellar.org/docs/tools/cli). **Receive** shows its address.

```sh
stellar contract fetch --network testnet --id C… | shasum -a 256
```

## Archived deployment

The [original manifest](../deployments/testnet-archive.json) identifies the contracts used in the historical transactions below.

| Component | Address or code hash |
| --- | --- |
| ML-DSA verifier | [CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y](https://stellar.expert/explorer/testnet/contract/CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y) |
| Presence policy | [CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4](https://stellar.expert/explorer/testnet/contract/CC6HYYVOZCDN3JKNJODUJ5Y4GHEFRXVER3VMVC7BQ2LUC2JF5YPZG2J4) |
| Spending policy | [CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54](https://stellar.expert/explorer/testnet/contract/CBLMNTCQCM5DTGZAC5RSQ5CFDXAR5F5RV4YWKVUUP6FJGNPGJ5AZ7O54) |
| Noha account Wasm SHA-256 | `ebf11c0c034c4de5d46dc6b4b9ec071acc49f2efcc302a83b38ef42c42221d88` |

The [archived test transaction log](TRANSACTIONS.md) covers 16–17 December 2026. It lists 58 transactions from nine test payers: nine Friendbot payments, seven shared uploads and deployments, and 42 transactions from eight wallet runs. 54 succeeded and four failed as intended. The [intermediate run](../deployments/intermediate.json) was recovered from ledger history. Its original signing input cannot be confirmed. Each new network test records public progress in `deployments/transactions.local.md`.

## Browser payment

The [browser wallet](https://stellar.expert/explorer/testnet/contract/CDTJUCF7TBCRWH7QHHCMRYZEDLXQWGGCEH5UBMGKWC6OKZ245UP26NMV) received one test XLM after cross-day enrollment and backup recovery. The [heartbeat `b8864e08…1291a2`](https://stellar.expert/explorer/testnet/tx/b8864e08fae43dc5af5733591d035586a3e73d5e6f4973d0be946cd62e1291a2) and [return payment `a738906f…ececf4`](https://stellar.expert/explorer/testnet/tx/a738906fff939f8465bda63bbeeacb6e4bf7519bdc837ec8e4fba970d3ececf4) closed five seconds apart. Both used the same ML-DSA commitment shown at enrollment. [Inspect all five receipts](TRANSACTIONS.md#browser-payment-with-cross-day-eeg) or run `make verify-console` against the [browser download](../deployments/console.json).

## EEG replay

The [replay wallet](https://stellar.expert/explorer/testnet/contract/CBDWRHIU6SJ663Q6AZWZZE4NHRQLSI4JAE2S4C4Q33NTFEIC6FSOZKEY) received one test XLM. The Python engine reconstructed the authorized calls and verified a new EEG probe for each. The [heartbeat](https://stellar.expert/explorer/testnet/tx/14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac) and [payment](https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12) both succeeded, returning the balance to zero. Blink responses were simulated. Public receipts can verify the [authorization details](INTENT.md). They cannot establish a particular biometric or live human.

## Earlier tests

The [initial payment](../deployments/first-payment.json) used a disposable ML-DSA-44 seed without a biometric gate. The [full expiry run](../deployments/expiry.json) used an encrypted credential unlocked by **synthetic vectors** in a Python process. Neither used human recordings or a live liveness check. An ephemeral Ed25519 account acquired free test XLM from Friendbot, funded the wallet, submitted transactions and received the payments. The asset was the testnet native XLM Stellar Asset Contract.

[Expiry run wallet](https://stellar.expert/explorer/testnet/contract/CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3)

| Operation | Ledger result | Transaction |
| --- | --- | --- |
| Record heartbeat | Success | [052c30b1…](https://stellar.expert/explorer/testnet/tx/052c30b1619017f92ec1aa265956e51d5b27d5f7a9f43d70b92f7a1d5985931b) |
| Pay one test XLM | Success | [2c0cc878…](https://stellar.expert/explorer/testnet/tx/2c0cc878fb8a33847b231fb90fb9c5db712658d318d47261c9b370c0457e881c) |
| Invalid signature | Failed | [fc96252e…](https://stellar.expert/explorer/testnet/tx/fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8) |
| Signed payment after heartbeat expiry | Failed | [15b982b2…](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910) |
| Refresh heartbeat | Success | [378d3465…](https://stellar.expert/explorer/testnet/tx/378d346547dddeca1fcf9ba14036118534509dba0c1da358d96f520131882dca) |
| Pay remaining test XLM | Success | [8a8f235b…](https://stellar.expert/explorer/testnet/tx/8a8f235bd8dd772a403e187c4731302daf08e41a3c438768f4e36418c8c717ee) |

For the invalid-signature test, the script budgets a valid call, then supplies an invalid signature of the same length. For expiry it signs and successfully simulates a payment while fresh. It waits for ledger time to pass the inclusive 90-second policy window, confirms that the same authorization fails simulation, then submits it with the original budget and a still-valid authorization lifetime. The two failed submissions leave the wallet's balance unchanged. The fee payer incurs network fees. The observed simulation failure was a generic authorization error. The local policy tests isolate the exact expiry condition.

## Reproduce

- `make verify-testnet` queries [Stellar RPC](https://developers.stellar.org/docs/data/rpc/api-reference/methods/getTransaction) for the archived wallet runs and deployment records. It recomputes transaction hashes and checks the payer, ledger, outcome, charged fee, envelope length and recorded timestamps. The simulation instruction budget describes the requested resources. It does not measure the CPU consumed on the ledger.
- `make auth-testnet` runs a fresh disposable replay experiment and writes `deployments/eeg.local.json`. Never fund the disposable wallet.
- `make smoke-testnet` runs a new test with fresh keys and writes `deployments/smoke.local.json`. Allow a few minutes. This command creates public testnet records. It needs no owner keys. Never fund a demo address. The keys are discarded when the process exits.
- For a manual redeployment, run `make deploy-testnet` after `make setup`, inspect manifest changes and run a fresh test. The command verifies the [Wasm release](../contracts/release/SHA256SUMS) and reuses matching code and instances. After a reset the browser wallet installs what it needs by itself. Testnet history and explorer indexing have finite retention. An unavailable historical receipt must be reported as unavailable.

## Muse 2 and Guarded V2

The [Muse browser wallet](../deployments/muse-console.json) used public HEROIC participant 5, enrolled on Visit 2 and restored before Visit 4. Reading A authorized the [heartbeat](https://stellar.expert/explorer/testnet/tx/59fbdbc4681c95b15fba3600100223c01507d30ebdbe2d879236235682fbd1c7) and B authorized the [0.25 test XLM transfer](https://stellar.expert/explorer/testnet/tx/0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc). This captured run used the v3 model.

The separate [Guarded V2 wallet](../deployments/guarded.json) used software factors. A [0.10 test XLM purchase](https://stellar.expert/explorer/testnet/tx/61a55877a52e87d65021a96b657cc05aef17dafaf42786c80aa18f8046105913) preceded a [0.50 test XLM escalation](https://stellar.expert/explorer/testnet/tx/c303ce9f6cd4c1296f157eaabd6e0e0db769769ebb25e9307f0a330f0f87c4c6). Owner and guardian then [revoked the agent](https://stellar.expert/explorer/testnet/tx/44018abb14325b7cf41e9b390db5ba9d7d761a2a351fbde20b6a997014696c5d). The same agent approval passed simulation before revocation and failed afterward. That comparison generated no extra transaction. The [final transfer](https://stellar.expert/explorer/testnet/tx/706fa1a7aa20929d72aae24f09fff7baa9fad35bd26b83b2440f69a640975080) returned 0.40 test XLM to the payer. The closing contract balance was zero.

Run `make verify-archive` offline or `make verify-testnet` with read-only network access. See [the journal](TRANSACTIONS.md) for every fee, ledger number and hash. The [Guarded command](../contracts/noha-guarded/README.md) creates a separate disposable account.

### Single-date Muse v4

The [v4 account](../deployments/muse-v4-console.json) used Visit 2 to fit the model and enroll public participant 5. Visit 4 supplied separate recordings for the [heartbeat](https://stellar.expert/explorer/testnet/tx/e9bf089563ce79d39f5dab9f330b8cb99f9789effa6f0d1e8a3355d5018adf4a) and [0.10 test XLM return](https://stellar.expert/explorer/testnet/tx/61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f). Check the downloaded proof with `make verify-console FILE=deployments/muse-v4-console.json`.

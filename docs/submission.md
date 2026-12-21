# Noha · Approve a payment with your mind

## What it does

Noha uses a brain recording to unlock a signing key on your device. A Stellar smart account verifies the ML-DSA-44 signature, applies its spending limit and requires a heartbeat no older than 90 ledger seconds. The fee payer covers the network cost. It cannot authorize a transfer by itself.

## Try the demo

Open the [browser wallet](https://noha.network/?view=onboarding) or run `make demo` with Docker and open [localhost](http://localhost:3000). **Judge Mode** provides a guided tour without submitting transactions.

1. Enroll participant 5 with Visit 2 of the [public Muse recordings](datasets.md#docker-replay). Unlock with Visit 4.
2. Select **Create and fund**. The helper deposits 10 test XLM. **Receive** shows the smart account address. Send 1 XLM there from a second testnet wallet.
3. Select **Send**, enter the sender's address and 0.25 XLM, review both fields and choose **Approve with EEG**. Verify the [heartbeat](PRESENCE.md#docker-replay) and payment in **History**.
4. Export a backup in **Security**, save the code separately, sign out and unlock with Visit 5.
5. In [Attack Lab](CONTROLS.md), select a scenario and **Run attack**. Open the transaction hash in Stellar Expert to inspect the result. The quantum key break is **simulated**.

Use `NOHA_MOCK=1 make demo` for synthetic signals and local checks without testnet receipts. A separate [paired wallet](UNIFIED_WALLET.md) runs offline with prepared caches. Its [journal](UNIFIED_TRANSACTIONS.md) records simulated payments and refusals.

## What ran

- [Vercel and Docker receipts](BROWSER_RECEIPTS.md) show independent deposits, owner and agent payments, revocation and all ten failed attempts for each wallet.
- [Muse v4 authorized 0.10 test XLM](https://stellar.expert/explorer/testnet/tx/61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f) using one date for calibration and enrollment. [Verify both signatures](../deployments/muse-v4-console.json).
- [Two recordings authorized a 0.25 test XLM transfer](https://stellar.expert/explorer/testnet/tx/0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc). The [archive](../deployments/muse-console.json) contains the four signed wallet envelopes.
- The account [rejected a damaged signature](https://stellar.expert/explorer/testnet/tx/fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8) and [refused a late payment](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910).
- A separate [Guarded account](../contracts/noha-guarded/README.md) checked a merchant allowance, required three factors on escalation and permanently revoked the agent with owner and guardian approval. This run used disposable software credentials.
- The [metrics](metrics.md) report owner failures and wrong-person results for each population. Public EEG demonstrates repeatability. Live mode requires consent, continuous signal, a wake estimate, fresh identity evidence, randomized blinks and final confirmation. The headset flow signs a local test instruction.

Noha runs on Stellar testnet. It is unaudited. The [transaction log](TRANSACTIONS.md) includes the fees, results and hashes of every archived run.

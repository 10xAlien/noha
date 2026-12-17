# Noha · Approve a payment with your mind

## What it does

Noha uses a brain recording to unlock a signing key on your device. A Stellar smart account verifies the ML-DSA-44 signature, applies its spending limit and requires a heartbeat no older than 90 ledger seconds. The fee payer covers the network cost. It cannot authorize a transfer by itself.

## Try the demo

With Docker running, use `make demo` or `docker compose up`. Open [the console](http://localhost:3000) and select **Judge mode** for a guided tour. The tour submits no transactions.

In **REPLAYED** mode, try a payment with [public Muse recordings](datasets.md#docker-replay).

1. Open **Authentication** and keep participant 5. Check the signal, enroll with Visit 2, test the backup and unlock with Visit 4 A.
2. Open the console and choose **Open Stellar testnet**. Review the amount and recipient, then select **Create and fund**. A funded account receives a [heartbeat](PRESENCE.md#docker-replay) every 30 seconds while the signer stays unlocked and awake.
3. Review the transfer and select **Approve with your mind** using Visit 4 B. Choose **Download proof** to [verify the signed envelopes](INTENT.md#browser-approval).
4. In [Attack Lab](CONTROLS.md), select a scenario and **Run attack**. Open the transaction hash in Stellar Expert to inspect the result. The quantum key break is **simulated**.

If a required service or dataset is unavailable at startup, **MOCK** keeps the tour and local checks available without new testnet receipts. A separate [paired wallet](UNIFIED_WALLET.md) runs offline with prepared caches. Its [journal](UNIFIED_TRANSACTIONS.md) records simulated payments and refusals.

## What ran

- [Muse v4 authorized 0.10 test XLM](https://stellar.expert/explorer/testnet/tx/61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f) using one date for calibration and enrollment. [Verify both signatures](../deployments/muse-v4-console.json).
- [Two recordings authorized a 0.25 test XLM transfer](https://stellar.expert/explorer/testnet/tx/0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc). The [archive](../deployments/muse-console.json) contains the four signed wallet envelopes.
- The account [rejected a damaged signature](https://stellar.expert/explorer/testnet/tx/fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8) and [refused a late payment](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910).
- A separate [Guarded account](../contracts/noha-guarded/README.md) checked a merchant allowance, required three factors on escalation and permanently revoked the agent with owner and guardian approval. This run used disposable software credentials.
- The [metrics](metrics.md) report owner failures and wrong-person results for each population. Public EEG demonstrates repeatability. Live mode requires consent, continuous signal, a wake estimate, fresh identity evidence, randomized blinks and final confirmation. The headset flow signs a local test instruction.

Noha runs on Stellar testnet. It is unaudited. The [transaction log](TRANSACTIONS.md) includes the fees, results and hashes of every archived run.

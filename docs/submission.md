# Noha · Approve a payment with your mind

## What it does

Noha uses a brain recording to unlock a signing key on your device. A Stellar smart account verifies the ML-DSA-44 signature, applies its spending limit and requires a heartbeat no older than 90 ledger seconds. The fee payer covers the network cost. It cannot authorize a transfer by itself.

## Try the demo

Run `NOHA_MUSE=1 NOHA_MUSE_V4=1 NOHA_TESTNET=1 make demo` from the repository. Open **Get started** and choose public Muse 2 participant 5. Enroll on Visit 2. Test the backup, then try a different participant for the return reading. The vault stays locked. Return to participant 5, unlock on Visit 4 A and open Stellar testnet. Review a 0.10 test XLM deposit, create the account and approve the payment with Visit 4 B. Download the proof. Run `make verify-console FILE=proof.json` with the downloaded path.

Judge mode walks through the product. Attack Lab pairs local checks with actual failed authorizations. Transparency separates signal matching from end-to-end key recovery. The two-minute story is available on the landing page.

## What ran

- [Muse v4 authorized 0.10 test XLM](https://stellar.expert/explorer/testnet/tx/61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f) using one date for calibration and enrollment. [Verify both signatures](../deployments/muse-v4-console.json).
- [Two recordings authorized a 0.25 test XLM transfer](https://stellar.expert/explorer/testnet/tx/0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc). The [archive](../deployments/muse-console.json) contains the four signed wallet envelopes.
- The account [rejected a damaged signature](https://stellar.expert/explorer/testnet/tx/fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8) and [refused a late payment](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910).
- A separate [Guarded account](../contracts/noha-guarded/README.md) checked a merchant allowance, required three factors on escalation and permanently revoked the agent with owner and guardian approval. This run used disposable software credentials.
- The [metrics](metrics.md) report owner failures and wrong-person results for each population. Public EEG demonstrates repeatability. Live mode requires consent, continuous signal, a wake estimate, fresh identity evidence, randomized blinks and final confirmation. The headset flow signs a local test instruction.

Noha runs on Stellar testnet. It is unaudited. The [transaction log](TRANSACTIONS.md) includes the fees, results and hashes of every archived run.

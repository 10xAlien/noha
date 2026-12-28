# Unlock a wallet with your brain waves

Brain-computer interfaces will change how we use computers. When they become everyday devices, your brain waves could be the most natural way to unlock a wallet and confirm a payment. Noha is that wallet. You can try it today on Stellar testnet.

This release is for people who evaluate wallets. It replays real brain-wave recordings from public studies, so you only need a browser. A recording can't show that you are present or that you agree. Anyone who uses your browser profile can replay it too. Use free test XLM only. Noha is unaudited.

[Open the wallet](https://noha.network/?view=onboarding) · [Watch the video](https://youtu.be/xZwcbyHzh7s) · [Pitch deck](https://www.figma.com/deck/bDO2iofSGTORwdUjRqRVZ6/Noha?node-id=5-1345&t=31hxxnA2l7opsPxr-1) · [Code](https://github.com/10xAlien/noha)

## Who it's for

The first people to wear a brain-computer interface every day. Their face and voice can already be copied. In 2024, one deepfake video call cost the engineering firm Arup [$25 million](https://edition.cnn.com/2024/05/16/tech/arup-deepfake-scam-loss-hong-kong-intl-hnk). Their brain waves don't show up in a photo or a call.

## How it works

1. **Enroll.** Your browser saves a brain-wave pattern, makes a random signing key and locks it in an encrypted vault.
2. **Unlock.** A later recording has to match the pattern. Your browser compares them. Then the vault opens.
3. **Approve.** You check the amount and the address. Noha compares a second reading, then signs a heartbeat and the payment.
4. **Settle.** A Soroban smart account checks both signatures. It refuses your payment when the last heartbeat is more than 90 ledger seconds old. The signatures are ML-DSA, the post-quantum kind that Stellar can verify since Protocol 30. The helper that pays the network fee still uses Ed25519.

## Try it

**Judge Mode** is a tour of every screen. It sends nothing. To move test XLM:

1. Open the [wallet](https://noha.network/?view=onboarding). Choose participant **5** and select **Enroll**.
2. Choose visit **4** and select **Unlock**, then **Create and fund**. Your new smart account gets 10 test XLM.
3. In **Agent guardrails**, copy the **Allowed merchant**. It's your own helper, the account that funded you.
4. In **Send**, paste that address and enter **0.25**. Select **Review payment**, then **Approve with EEG**. EEG is the technical word for a brain-wave recording. Your balance is now 9.75 XLM.
5. In **History**, open the heartbeat and the payment. Each shows its full hash, ledger and result.

To pay between two wallets, open Noha in a second browser profile. Send 1 XLM from there to a new first wallet, then return 0.25. The first balance goes from 10 to 11 to 10.75 XLM.

To run Noha yourself, start Docker and run these commands. It needs no keys or environment variables.

```sh
git clone https://github.com/10xAlien/noha
cd noha
make demo
```

Then open `localhost:3000`.

## What you can test

- **Your agent.** It has its own key, one merchant and a daily budget. It needs no heartbeat, so it can pay while you're away. You can revoke it for good.
- **Attacks.** Attack Lab makes ten attempts on your own account. Your browser refuses the first six itself, and one more is a simulation. All ten leave a failed testnet transaction that anyone can open.
- **Recovery.** An encrypted backup opens the same account in another browser. It hasn't been tried on a second device yet.

## On Stellar testnet

A build of this release left these receipts on 28 December 2026.

- [Smart account](https://stellar.expert/explorer/testnet/contract/CATVCCGTLBVWPKU354ANH3BCKLKXNZZQSK7SAF7TKMVYK3L3VUVEC5IY) and the [signature verifier](https://stellar.expert/explorer/testnet/contract/CD6XSRTUXFU7W7PH4GMKJEDTQTGC3Q6H3V3M3SQPSTKMOKKAXIIITO7Y) that all wallets share
- [Heartbeat](https://stellar.expert/explorer/testnet/tx/e12e3370984f85a9d95aeb29dd8752580fae1c23f6e520bada56d489c5fe7c56), then [0.25 XLM from the owner](https://stellar.expert/explorer/testnet/tx/d57c3d77c73a61e5cb0ec27182128f5ea8e773ac726fe8dc6dd126f4936b7691). The balance went from 10.00 to 9.75 XLM
- [Another payment by the owner](https://stellar.expert/explorer/testnet/tx/126ef4420e90514b6a1311f862b8dac92799ff48759c9a4cc5a0f271dcb6f21d), 100 seconds after the last heartbeat. Refused
- [0.10 XLM from the agent](https://stellar.expert/explorer/testnet/tx/168e4e185f3fbe9db9e67b7a1e9bd4cb268d0cf25b4fa355ab96144a79e09aee), ten seconds later and without a new heartbeat. Paid
- [A forged signature](https://stellar.expert/explorer/testnet/tx/f6959dfa4211e330643f38c81fea922db731a28b908b968b13c98935cdc7faff), from the hosted wallet on 18 December. Refused

Every new wallet gets its own account. Testnet erases old history from time to time, so a link can stop working. The repo has [every receipt](https://github.com/10xAlien/noha/blob/main/docs/BROWSER_RECEIPTS.md) and shows [how to check your own](https://github.com/10xAlien/noha/blob/main/docs/BROWSER_RECEIPTS.md#check-a-transaction-without-the-explorer).

## What is real and what is replayed

| Part | Today |
| --- | --- |
| Keys, signatures, smart accounts, payments and refusals | Real, on Stellar testnet |
| Brain waves | Public recordings from the [HEROIC study](https://doi.org/10.5281/zenodo.11493897), replayed. The wallet offers only visits that matched |
| Wake check | Another public recording, from a [sleep study](https://doi.org/10.18112/openneuro.ds005555.v1.1.3) with other people. It says nothing about you |
| Headset mode | Runs on your computer with a simulated balance. It was tested with made-up device data, never with a physical headset |
| The 90-second limit | Seen in real testnet payments. The exact second was checked on a simulated clock |
| Agent revocation | Real on testnet, with software keys that stand in for the other approvals |
| The video | 45 seconds of the interface with sample data. It is both the trailer and the demo. Where it says **Four checks on every payment**, it means payments you approve |

## What the studies show

- With one headband, 8 of 12 people passed both checks on at least one later visit. With another, 3 of 21 did so on both dates.
- With a lab cap, 65 to 67 of 75 tries by the owner passed, and 0 of 1,125 tries by others. The same 16 people supplied all of them.
- These are small studies of repeated recordings. They can't predict how often it would work for you. [Methods, failures and limits](https://github.com/10xAlien/noha/blob/main/docs/metrics.md)

## Why now

Brain-wave sensors are moving from the headband to the ear. [NextSense](https://nextsense.io/) already sells earbuds with six of them, and Apple has [applied for a patent](https://patents.google.com/patent/US20230225659A1/en) on earbuds that can measure brain activity. The wallets, keys and spending rules have to be ready before the earbuds are everywhere. Noha is building them now, in the open, on Stellar.

## What's next

- Run the live flow on a Muse S Athena headset with people who agree to take part, then on brain-sensing earbuds.
- Offer another way to approve for people who can't use a blink prompt.
- Repeat the studies with new groups of people.
- Get an independent review of the vault and the contracts.

## Built with

Soroban contracts in Rust with OpenZeppelin smart accounts, the Stellar JavaScript SDK, Next.js and TypeScript, Python for the brain-wave studies, Docker and Playwright. [Every push is built and tested](https://github.com/10xAlien/noha/actions/workflows/check.yml?query=branch%3Amain), and a daily job checks that the shared contracts are still live.

## Archive

The first version ran on 16 and 17 December 2026 with other account contracts, which the wallet no longer uses. The [journal](https://github.com/10xAlien/noha/blob/main/docs/TRANSACTIONS.md) lists 58 transactions from those two days with their results and fees. They include a [payment approved with one day of calibration](https://stellar.expert/explorer/testnet/tx/61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f), a [damaged signature that was refused](https://stellar.expert/explorer/testnet/tx/fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8) and a [late payment that was refused](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910).

Two more modes send nothing to testnet. `NOHA_MOCK=1 make demo` uses made-up signals. An offline [paired wallet](https://github.com/10xAlien/noha/blob/main/docs/UNIFIED_WALLET.md) keeps a [journal of simulated payments](https://github.com/10xAlien/noha/blob/main/docs/UNIFIED_TRANSACTIONS.md).

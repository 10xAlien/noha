# Noha · Private BUIDL draft

## Short description

Noha is an experimental Stellar smart account that checks the age of a signed heartbeat before it lets a payment through. A local EEG experiment unlocks a randomly generated ML-DSA signing key. The contract verifies the authorization and applies spending limits. The prototype uses public recordings, simulated responses and disposable test assets.

## What works

An owner may walk away while wallet software still has an open session. Noha puts the time limit in the account. A [recorded EEG trial](INTENT.md) produced two signatures from distinct readings, one for a [testnet heartbeat](https://stellar.expert/explorer/testnet/tx/14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac) and one for a [one-test-XLM transfer](https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12). Separate synthetic controls produced a [rejected expired payment](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910) and a [successful payment after renewal](https://stellar.expert/explorer/testnet/tx/8a8f235bd8dd772a403e187c4731302daf08e41a3c438768f4e36418c8c717ee).

The [local proof](PROOF.md) takes one signed payment and tests it on identical copies of a Soroban ledger. The payment works 90 seconds after the heartbeat. One second later it fails. The account, recipient, amount, authorization and starting balance are the same in both cases. A second local account version lets an agent spend within a merchant budget. Higher-value approvals can require a neural signature and a WebAuthn passkey together.

## What remains experimental

The [cross-day study](../ml/PHASE.md) verified 56 of 75 genuine readings after a month. Two of 1,125 different-person comparisons also produced a valid signature. All comparisons included the correct device factor. The [four-visit validation](../ml/HOLDOUT.md) verified 16 of 26 genuine attempts with the site-adjusted model. Neither result establishes reliable authentication. The device, consent flow, liveness check and trusted display still need testing with consenting wearers.

The chain establishes that the key authorized a recent heartbeat. It has no independent proof that a person is wearing a headset. The passkey tests use a virtual authenticator. Only V1 has public testnet receipts. The experimental system is unaudited and unsuitable for real funds.

## Reproduction

Follow the [README](../README.md) for the loopback monitor, [local account checks](PROOF.md) and [transaction ledger](TRANSACTIONS.md). The monitor displays a public EEG replay and a separate offline signing result with simulated blink cues. It sends no payment.

## Owner review before submission

This draft is private. Confirm the [organizer requirements](research/R11-compliance.md), disclosures, repository visibility, final interface, hosted URL and available hardware evidence before publication. No entry has been submitted.

# R3 · Prior art and differentiation

## Findings and sources

| Project | What the source describes | Noha's intended difference |
| --- | --- | --- |
| [Starseal](https://github.com/Starseal-soroban/Starseal) | MIT-licensed ML-DSA verification for OpenZeppelin accounts, with application or OpenBao signing | Add a separate on-chain freshness rule and a locally gated signer. Native ML-DSA alone is established prior art. |
| [Nebula](https://communityfund.stellar.org/submissions/recuRA0YWV9ZKYey7) | XMSS signed off-chain, validity proved via zkVM and a Groth16 proof verified on Soroban | Direct CAP-87 verification avoids that proving step. It exposes the public key and signature during authorization. |
| [Falcon proposal](https://communityfund.stellar.org/submissions/receJ5whfzBRWXFdW) | A plan for Falcon verification in a Soroban contract | Different signature scheme and native host support. The proposal alone does not establish a deployment. |
| [Yneuro Neuro ID](https://www.yneuro.com/) | Vendor describes continuous neural recognition | Evaluate error rates and use policy timeouts for spending. Vendor claims do not establish spoof resistance. |
| [World ID AMPC](https://whitepaper.world.org/Whitepaper.pdf#page=28) | Private comparisons for biometric uniqueness using secret shares | A local one-to-one gate. No global identity registry, deduplication or iris matching. |
| [Stellar passkey wallets](https://developers.stellar.org/docs/build/guides/contract-accounts/smart-wallets) | Programmable account authorization, often using WebAuthn | Use a neural key with expiring presence, retaining a separate passkey factor in the planned high-value route. |

## Decision

Implement an independent external verifier. Compare the same payment with and without a recent signed heartbeat. Demonstrate which parts can fail separately. The intended contribution is the composition of local gating, domain-separated authorization and expiring permissions. A signature attests control of a key. A contract cannot independently establish who wore a headset.

## Open questions

Can a gate calibrated across days reduce risk without excessive false locks? Can users recover safely after drift? Measure both before comparing the user experience with passkeys. No first-to-market claim.

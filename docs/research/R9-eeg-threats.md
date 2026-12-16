# R9 · Defensive EEG evaluation

## Findings

Maiorana et al. evaluated the risk of repeated feedback from an EEG matcher. Even coarse responses can carry information about whether a sample matched. Tapal and Bagley report in a preprint that the effects of changes to a previously recorded EEG depend on both the recognition method and recording task. Wu et al. distinguish risks to training data from those to inference. A replay test alone cannot measure either general adversarial robustness or the integrity of a live sensor.

Reaction spoofing is a threat model here. A timely response can originate outside the intended headset, especially when stream identity is based on a name. A valid signature proves the key authorized a digest. It does not attest to the signal acquisition path.

## Sources

- [Maiorana et al., IEEE BTAS 2013](https://doi.org/10.1109/BTAS.2013.6712726), [authors' publication list](https://biomedia4n6.uniroma3.it/research/publications.html).
- [Tapal and Bagley, 2026 preprint](https://arxiv.org/abs/2609.01856), [Wu et al., physiological computing review](https://arxiv.org/abs/2102.02729).
- [NIST SP 800-63B, biometric controls](https://pages.nist.gov/800-63-4/sp800-63b/authenticators/).

## Decision

Use isolated, deterministic fixtures in the local lab. No personal recordings, external targets, adaptive search or credential collection. Report observed outcomes, including unexpected successes. A mocked outcome must stay separate from empirical measurements.

| Risk | Reproducible defensive test | Limit of the evidence |
| --- | --- | --- |
| Impostor | Switch between two public subjects, log accept, reject or inconclusive | A pair cannot estimate population FAR |
| Old response | Supply an expired challenge ID or unrelated replay to the local state machine | Exercises expiry and source binding |
| Synthetic input and hill-climbing risk | Feed fixed invalid fixtures, verify throttling survives reconnect, inspect REST and event responses for score disclosure | Tests controls only, no adaptive attack result |
| Edited recording | Use a fixed corruption fixture and check that gaps invalidate presence | Measures fail-closed behavior for that fixture |
| Reaction spoofing | Check that switching source or simulation mode cancels pending approval | A compromised capture path remains outside the trust boundary |

Expose decisions and progress only. Avoid continuously varying confidence derived from secret similarities in protocol messages, logs and error details. Rate-limit attempts at the engine across transports. A lock should clear pending approvals and stop heartbeats immediately. Keep on-chain expiry as a separate measurement.

## Open questions

Can the sensor channel be authenticated independently? Which fixed tests remain informative after model changes? How much information leaks through timing, retries or retained state? These are outstanding validation tasks.

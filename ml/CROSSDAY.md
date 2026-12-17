# Can a later EEG recording unlock the same vault?

**Sometimes.** In the four-position experiment, 15 of 16 participants enrolled. A month later the joint encoder recovered the enrolled signer on both final readings for 10 of those 15 in each of three runs. The second reading followed a backup restore. Across all five readings, 6 or 7 enrolled people per run succeeded every time, and **1 to 3 other-person comparisons in 1,125 also produced valid signatures**. This replay experiment is unsuitable for authorizing payments.

## Try it locally

Run `make setup` once. From the repository root, use the following commands.

| Command | Scope |
| --- | --- |
| `make auth-crossday` | One new joint-encoder enrollment per evaluation participant with the original calibration frozen, then two later readings and ML-KEM restore. Prints a short summary. |
| `make eval-crossday` | Rebuild models and run the four-position, cap and longer comparisons. Each experiment uses three independent sets of disposable credentials. Prints JSON and writes ignored `ml/metrics/*.local.json` files. |
| `make test` | Offline tests, including a recording-based check when the optional data are present. |

Allow downloads on first use. The full [research cache](../data/README.md#additional-minutes-for-cross-day-authentication) takes about 3.3 GB. Only aggregate snapshots belong in Git. Helpers, device factors, private keys, individual scores and templates stay out of reports. Input is public, replayable EEG. No challenge, payment, external signing request or account creation runs here.

## What counts as an unlock

For each comparison the verifier creates a fresh, disposable digest. The return embedding must recover the BCH secret and authenticate the seed wrap. The verifier checks the ML-DSA-44 public key against the original SHA-256 commitment and verifies the signature in the engine's signing context. A similarity pass alone never counts. Every wrong-person attempt supplies the correct device factor to isolate the biometric decision.

The [OpenNeuro study](https://www.nature.com/articles/s41597-022-01607-9) places two sessions on the first day and one session about a month later. We use the first minute of eyes-open rest and the first minute of eyes-closed rest from **each** initial session. That takes four minutes of recorded EEG across two sessions. A standard return reading takes two minutes, one from each condition. Return minute 4 means the fourth minute in each of two separate files.

- **Development** used participants 01–32. Evaluation participants contributed no data to fitting the model or setting the numerical threshold.
- **Calibration** used participants 33–44. Freeze the cutoff targeting at most 1% empirical false accepts before evaluating participants 45–60. This small sample cannot certify a safety threshold.
- **Evaluation** used participants 45–60, also studied in earlier work. We reserved the last two minute pairs until the experiment with the in-memory matcher was complete. All five probes share a single return visit. These are correlated readings on two dates. A new cohort and additional return dates are needed.
- **Quality** uses the [signal checks](../services/neuro/noha/matching.py) at AF7, AF8, TP9 and TP10. If either condition fails, drop the aligned four-second interval in both. Require 10 of 15 intervals. No interpolation, replacement reading or retry. For the cap, omit taper frames that cross a rejected interval. The check cannot exclude repeatable non-neural artifacts.
- **Counting** retains rejected probes as failures. One person failed enrollment quality. Their later probes still count against each other credential. The 15 enrolled owners give 15 genuine and 225 different-person comparisons per reading. Across all five readings there were one genuine and 14 other-person comparisons with unusable signal. Failed enrollment adds five more missed opportunities when counting from the original 16 people.
- **Randomness** changes signers, device factors and projections. Three runs reuse EEG and share one calibration per model. Read each row separately. Adding replicates would overstate the amount of independent evidence.

## Reopen with no enrollment embedding

The [sealed experiment](eval/sealed.py) finishes enrollment before loading the return recordings. Only the commitment, device-encrypted helper plus wrapped seed, and the separate disposable device key survive that phase. The original enrollment vectors are out of scope. Python cannot guarantee physical erasure. Each attempt reopens the record. On the fifth reading, the engine backs up through ML-KEM-768, restores under a fresh device key and verifies against the original commitment. No threshold adjustment or signer rotation is allowed.

The [joint encoder](JOINT.md) combines the paired, open and closed views. Its comparison arm uses the earlier [paired encoder](LONGITUDINAL.md). Each receives its own [encrypted cutoff](DRIFT.md#research-matcher-inside-the-helper) derived from 132 calibration pairs over five random projection draws. Six of 660 comparisons passed the cutoff in each arm. The measured response and the BCH bits share evidence. The helper retains sensitive biometric information.

| Encoder and run | Genuine signatures / 75 | Other signatures / 1,125 | Owners passing all five / 15 | Minute 4 / 15 | Restored minute 5 / 15 | Owners passing both final readings / 15 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Joint 1 | 50 | 3 | 7 | 10 | 10 | 10 |
| Joint 2 | 49 | 1 | 6 | 10 | 10 | 10 |
| Joint 3 | 52 | 1 | 7 | 11 | 10 | 10 |
| Paired 1 | 46 | 0 | 5 | 8 | 8 | 6 |
| Paired 2 | 46 | 0 | 5 | 8 | 8 | 6 |
| Paired 3 | 47 | 0 | 4 | 8 | 8 | 5 |

On the final two readings, no wrong-person comparison produced a signature in 450 attempts per run for either model. The earlier readings reveal real errors. Whole-cohort joint recovery including enrollment failure was 49–52 of 80 possible readings. See [all per-minute aggregate counts](metrics/sealed.json).

## Isolating matcher and vault failures

On the original eyes-open 20-second task, the [controlled comparison](LONGITUDINAL.md#controlled-signature-recovery-with-20-second-eyes-open-probes) kept enrollment, signal quality and sequential matching fixed. The original BCH profile signed zero of 45 genuine readings for either encoder. With the new four-channel encoder the more tolerant profile recovered 35 of 45 genuine and **52 of 675 other-person probes** in the independent gate diagnostic. Requiring the sequential matcher reduced those to 8 and 0. This gate must never stand alone.

The [longer comparison](eval/crossday.py) keeps an in-memory mean for a separate cosine decision before signing and passes only the new reading to the decoder. It uses two enrollment sessions and return minutes 1–3. Calibration admitted one of 132 other-person comparisons per model. All three runs for each montage gave the same counts.

| Montage | Genuine matched and signed | Other matched and signed | Signed on minutes 2–3 | Owners with 0, 1, 2, 3 successes |
| --- | ---: | ---: | ---: | --- |
| Four positions | 31/45 | 0/675 | 20/30 | 3, 1, 3, 8 |
| [Full 61-channel cap](CAP.md) | 33/45 | 1/675 | 23/30 | 2, 2, 2, 9 |

Every reading passing this matcher recovered a key, including the incorrect cap match. See the [aggregate record](metrics/crossday.json). Longer acquisition, two eye conditions, more enrollment evidence and a new decision rule all changed together. This comparison cannot attribute the gain to any one component. All inputs came from laboratory caps. The four-position subset provides no validation on wearable hardware.

## Does a four-minute unlock help?

The [pooled comparison](eval/pooled.py) averages two unit joint embeddings and normalizes once. It rejects pairs with a missing reading. It makes a single decision on minutes 1–2, then restores the signer and makes one on minutes 4–5. Minute 3 is unused. Calibration repeats the same pooling on minutes 1–2 of separate participants. One calibration probe failed quality. Six of 605 other-person calibration comparisons passed across five draws.

In [each of three runs](metrics/pooled.json), 10 of 15 enrolled owners succeeded on each attempt, eight succeeded twice, and zero of 450 other-person comparisons passed. One genuine and 14 other-person comparisons failed quality. Doubling the acquisition time gave no clear gain in repeatability. This exploratory check reused samples after earlier results were known. It cannot establish a lower rate of false acceptance on future users.

## Independent projection draws on the same recordings

A second complete invocation of `make eval-crossday` recalibrated with new projection draws and generated fresh credentials. The in-memory and four-minute experiments reproduced their counts. The sealed model counts shifted. Each cell lists three runs in order.

| Encoder | New cutoff | Genuine / 75 | Other / 1,125 | Owners passing all five / 15 | Owners passing both final readings / 15 |
| --- | ---: | --- | --- | --- | --- |
| Joint | 1.129743 | 50, 51, 51 | 0, 0, 0 | 7, 7, 6 | 10, 10, 10 |
| Paired | 1.489026 | 48, 45, 46 | 0, 1, 1 | 5, 4, 5 | 6, 5, 6 |

The paired model's two wrong-person signatures occurred on reading 4. Neither encoder consistently excluded other people across the two experiments. The rerun changed calibration and credential randomness together and reused the same subjects. These are sensitivity checks. The [historical API](../docs/CROSSDAY_METRICS.md) always describes the original three draws. The short replay pins the first joint cutoff, 1.1175067165850199, while issuing fresh credentials. No local result can replace that cutoff.

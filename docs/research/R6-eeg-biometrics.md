# R6 · EEG verification and evaluation

## Findings

These are literature results. No Noha accuracy estimate follows from them.

- Fallahi et al. analyzed 345 participants and 6,007 sessions. Equal error rate (EER) rose from 6.7% after one day to 14.3% after one year. With medical recordings restricted to consumer sensor positions, baseline EER was 13.37% for Emotiv, 16.61% for DSI-VR300 and 18.18% for Muse 2. Those subsets do not capture consumer hardware noise.
- NeuroShield's FRC-EEG evaluation used 30 people and an Emotiv headset. In Table V, one enrollment session and a single one-second sample yielded 23.7% EER across later sessions. Two enrollment sessions and sixteen four-second samples yielded 2.0% EER with a 3.4 percentage point standard deviation. At a fixed 0.1% false accept rate, that row still reports 12.6% false rejects. More samples cost time, and results depend on the operating point.
- Arias-Cabarcos et al. reported 14.5% EER with image responses on inexpensive equipment. Participants valued short interactions, simple devices and privacy. These tasks differ from resting-state verification.
- NeuroIDBench evaluates known and unseen impostors and orders enrollment before verification. Simple classifiers can remain competitive across sessions. Avola et al. report 82% average **identification** accuracy on ear EEG. Identification among known users and verification of a claimed identity answer different questions.
- Meta's Universal Brain Model has CC BY-NC 4.0 weights. The model card excludes decisions about individuals. Exclude its weights from all builds and omit the optional benchmark.

## Sources

- [Fallahi et al., permanence and Table VIII](https://arxiv.org/html/2501.17866v3), [NeuroShield, Tables I and V](https://arxiv.org/html/2606.20673v2).
- [USENIX Security 2021](https://www.usenix.org/conference/usenixsecurity21/presentation/arias-cabarcos), [NeuroIDBench](https://arxiv.org/html/2402.08656v5), [ear EEG](https://arxiv.org/abs/2507.12873).
- [Braindecode model catalog](https://braindecode.org/stable/models/models_table.html), [supervised contrastive learning](https://arxiv.org/abs/2004.11362), [ArcFace](https://arxiv.org/abs/1801.07698), [Universal Brain Model card](https://huggingface.co/facebook/universal-brain-base).

## Decision

1. Start with band power and regularized covariance. Compare against a compact Braindecode EEGNet encoder trained with supervised contrastive loss, pairing windows from the same person across sessions where available. Test ArcFace as an angular-margin alternative. Consider ShallowFBCSPNet, Deep4Net and EEGConformer only after matching the evaluation split and CPU budget.
2. Partition identities before windowing into training, calibration and final evaluation. Fit transforms on training data only. Enroll evaluation subjects on their earliest sessions, freeze their templates, and test later visits against both the owner and other subjects. Preserve entire recordings within splits. Report EEGMMIDB separately as a cross-condition or within-recording benchmark.
3. Compare one window with sequential scoring at matched operating points. Accumulate bounded evidence from good-quality windows, allow a pending region, reset on source changes, gaps or removal and stop heartbeats outside PRESENT. Calibrate on complete sessions. Overlapping windows cannot be counted as independent trials.
4. Report per-subject and pooled EER, FAR, FRR, ROC/DET, FRR at a calibration target of 1% FAR and, where sample counts support it, 0.1%. Report the actual test FAR, attempt counts, rejection for poor quality, time to accept, time to lock and uncertainty resampled by subject. Never extrapolate a zero observed error count to zero risk.

## Open questions

Which candidate beats the baseline on unseen subjects at matched latency? How much accuracy survives repeat wear, especially after replacing electrodes? What operating point is tolerable under continuous rechecking?

## Implementation follow-up

The [linear experiment](../../ml/MODEL_CARD.md) fits on 32 identities with cross-condition covariance and drift regularization. [EEGNet](https://braindecode.org/stable/generated/braindecode.models.EEGNet.html) with [supervised contrastive learning](https://arxiv.org/abs/2004.11362) was also [trained and evaluated](../../ml/deep/README.md) on the same identities with an isolated [PyTorch CPU stack](https://pytorch.org/get-started/previous-versions/). Its higher equal error rate and high false rejection rate led us to retain the linear model for the disposable trial. The [separate longitudinal experiment](../../ml/PERMANENCE.md) uses finer spectral features and robust within-person whitening. This is exploratory because development followed the initial visit study.

## Phase information and spectral shape

[A study of EEG distinctiveness](https://pubmed.ncbi.nlm.nih.gov/24759981/) examined inter-electrode spectral coherence in eyes-open and eyes-closed rest. A separate [monthly recording study](https://pubmed.ncbi.nlm.nih.gov/17055781/) examined the stability of power and coherence. These findings motivated testing the imaginary component of coherency alongside spectral shape. Neither establishes the effectiveness of our [four-position model](../../ml/PHASE.md). We test actual signed challenges and report different-person signatures separately from descriptive development accuracy.

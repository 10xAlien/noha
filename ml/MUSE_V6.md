# Muse S v6

The local replay enrolls a signer from Lab 1, unlocks with the first half of a later field visit and signs a local instruction with the second half. Select participant **117** in Authentication for a working example. Participants **101, 102, 108, 112, 117 and 124** completed both checks in all five credential sets. The [browser journal](../docs/MUSE_V6_TRANSACTIONS.md) records the UI checks.

## What changed

The [encoder](../services/neuro/noha/muse_v6.py) estimates a cross-spectrum in each clean four-second interval. It tracks how the four electrodes relate to one another, including phase lag after separating forehead and ear differences. It removes the broad covariance of each interval before comparing fine spectral detail. The second score uses the distribution of power and connectivity over time. Features that vary between the two enrollment halves carry less weight.

Both scores must support the same leading enrollment. Weak and ambiguous leads are refused. The accepted vector combines continuous responses across all reference directions and retains part of the probe itself. The vault requires the original device factor and a sealed cutoff of 1.97. Neither the feature extractor nor its classifier receives a participant number, file path, timestamps or a list of successful examples. The UI uses past results to suggest recordings.

The [frozen comparison](metrics/muse-v6.json) kept identifiers above 111 out of v6 development. Earlier research had evaluated these recordings. The test fitted cohort statistics on the first visit of each eligible member, including each new wearer. The [manifest](models/muse-v6.json) fixes the code and data for that comparison. No return EEG enters the fit.

## Cross-day results

| Result per credential set | Later lab | Field |
| --- | ---: | ---: |
| Calendar gap | 3–16 days | 1–64 days |
| Enrolled | 20/22 | 21/22 |
| Enrolled and two usable readings | 20/22 | 17/22 |
| Both steps with v5 | 2/22 | 4/22 |
| Both steps with v6 | **4/22** | **6/22** |
| Reserved from initial v6 development, both steps | 2/11 | 3/12 |
| Unlock A with final check | 10/22 | 8/22 |
| Sign B with final check | 6/22 | 6/22 |
| Other-person signatures | 0/840 | 0/882 |
| Other-person comparisons with enough EEG | 840 | 722 |
| Other-person comparisons reaching key recovery | 304 | 280 |

The two rosters share 21 people. The first lab visit is the only source for calibration and credential issuance. A and B are disjoint chronological halves of the remaining clean epochs from a later session, each requiring at least 24 epochs. The study tests B even after A fails. The signer is restored on a fresh device factor before B. Each accepted reading must produce a valid ML-DSA-44 signature over a new random challenge against the original commitment. Repeated credentials on the same signal measure stability. They do not multiply the number of independent wearers.

## Missing and unfamiliar wearers

The original v6 classifier produced one wrong match per roster when a return wearer's enrollment was removed. It also matched three HEROIC readings per roster. These presigning controls identified an error outside the fixed group. The [additional check](../services/neuro/noha/muse_v6_guard.py) requires a strong spectral response or a clear spectral lead on top of every frozen v6 requirement. It only rejects decisions. It cannot admit a previously refused reading. This rule was chosen after inspecting the results.

The [replay verification](metrics/muse-v6-guard.json) repeated enrollment and signing from scratch. The added check removed one genuine field B reading while retaining all completed pairs. The missing-wearer checks observed 0 matches across 760 lab and 680 field comparisons. Both guarded roster fits rejected all 94 usable HEROIC and 95 usable Ahn readings in the final replay check. The other 18 HEROIC and 7 Ahn readings failed the quality floor. These external controls test rejection only. A fresh cohort is needed to estimate performance outside these recordings.

## A single new enrollment

The first fixed-reference experiment appended one new enrollment to nine Lab 1 references. The screening stage recorded two wrong matches in 462 usable lab comparisons and none in 412 field comparisons. This approach stays disabled.

The [follow-up](metrics/muse-v6-personal.json) fits two independent reference groups to the **same one new wearer**. One uses the nine earlier Lab 1 references. The other uses 12 HEROIC Visit 2 references. No other new enrollment enters either model. Both panels must agree on the same form of evidence. One path requires stable phase lag relative to enrollment. The other requires a stronger spectral lead with independent lag support. Each accepted signal contributes a new projection from both panels.

| Exploratory result | Lab | Field |
| --- | ---: | ---: |
| New enrollments | 11/11 | 12/12 |
| Usable pairs | 11 | 10 |
| A verified | 8 | 5 |
| B verified | 3 | 3 |
| Both steps in five runs | 3/11 | 3/12 |
| Wrong matches before signing | 0/462 | 0/412 |

The experiment also rejected 840 usable comparisons from other visits by the HEROIC references and 1,140 from Ahn. No wrong comparison reached the signer. These results follow inspection of the original trials. The experiment runs only in the evaluator. Live headset enrollment uses a separate model. The [hardware checklist](../docs/LIVE.md) distinguishes synthetic checks from physical sessions.

## Reproduce locally

Use the [UNIVERSE](https://zenodo.org/records/10371068) Lab 1, Lab 2 and Wild prefixes from Anders et al. under CC BY 4.0. [Recording details](WEARABLE_DATES.md) cover channels and timing. The UI reads only the field roster's Lab 1 and Wild caches. Research also requires [HEROIC](../data/HEROIC.md) and Ahn data in the local cache. All commands below use local files.

```sh
make muse-v6-local
NOHA_BROWSER=chrome make test-muse-v6
make eval-muse-v6
```

The evaluation target prints the [original results](metrics/muse-v6.json), [replay checks](metrics/muse-v6-guard.json) and [individual experiment](metrics/muse-v6-personal.json) in sequence. The replay rejects missing data, altered hashes, mixed sources and testnet settings. Zero observed wrong signatures describes these trials only.

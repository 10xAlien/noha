# Local payment fixtures

17 December 2026 · [Public EEG payment journal](UNIFIED_TRANSACTIONS.md). Browser mocks, temporary software keys and simulated clocks. No network submissions or fees.

## Browser activity

| UTC | ID | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T21:15:05.036Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T21:15:38.339Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |
| 2026-12-17T21:15:48.224Z | mock-agent-32 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T21:15:50.893Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |
| 2026-12-17T21:19:55.763Z | mock-agent-5 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T21:19:57.590Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |

## Headset browser fixtures

[Live interface tests](../tests/live.spec.ts) intercept the headset API. Each row represents a separate local Chrome run. These display fixtures use fixed responses and create no cryptographic signatures. The saved-enrollment check initially expected a payment field on an unlock request. The corrected fixture checked the two actions separately.

| Run | Ada · 1.00 XLM | Second Ada review | Leo · 25.25 XLM |
| --- | --- | --- | --- |
| Headset tests | Confirmed once | Cancelled on leave | Mismatch blocked, corrected review confirmed |
| All screens | Confirmed once | Cancelled on leave | Mismatch blocked, corrected review confirmed |
| Wallet and headset retest | Confirmed once | Cancelled on leave | Wrong address blocked, correct address confirmed |

## Synthetic API payments

The following tables extract individual payment attempts and agent actions from retained test journals. Synthetic clocks include 2023 timestamps. Each test creates a new wallet. Fixture names and journal prefixes distinguish repeated tests. A missing digest means no payment was verified. Balances are independent. Earlier temporary pytest directories rotate automatically, so this appendix covers retained files. The original host journal persists outside pytest and records each actual contract invocation.

### First checks

| File | Clock | Action | XLM | Result | Digest |
| --- | --- | --- | --- | --- | --- |
| 765ba655e | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| 765ba655e | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| 765ba655e | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| 765ba655e | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| 765ba655e | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| b8bdf3418 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| b8bdf3418 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| b90f5bace | 2023-11-14T22:13:20.000+00:00 | freeze | 86.00 | Completed | — |
| b90f5bace | 2023-11-14T22:13:20.000+00:00 | resume | — | Refused (403) | — |
| b90f5bace | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| b90f5bace | 2023-11-14T22:13:20.000+00:00 | resume | — | Completed | — |
| a81bf81b7 | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| a81bf81b7 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | 30e34b6d88173fe060fece944026c6b3c42d6757b3a9ed74032a69e99c2a793c |
| a81bf81b7 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 958573992 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 958573992 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 1f232c0736407692bbffda46c2ee5fb51a93108e2ff374875c8f47141473c453 |
| b76a17b9a | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 889749f86cdb60e3ce94474fb9555f96225bc21a9ca010647b108c1bdbde5b62 |
| da90e8d2d | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | dc0222ce81e19e1f838e8d7f1ad873c39646401d46b7889e2dd18cde2c346431 |
| da90e8d2d | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| da90e8d2d | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| da90e8d2d | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | f46f1605c3d8f28a0e0618d9a808b7c44e9870801ebf09fb061adeb56d33451d |
| 23ab2285e | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| 23ab2285e | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | 0fb2003ba17ea0b877a5b32b1e744255b0ff8e66425abc3545c8185bbb1441c7 |
| 23ab2285e | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| 23ab2285e | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 3fb162e28 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 115a83844b83c01eb4be762cdab013d63bbe0bc398ead37c89e96ef26c145d59 |

### Restore checks

| File | Clock | Action | XLM | Result | Digest |
| --- | --- | --- | --- | --- | --- |
| 0e2f3c561 | 2026-12-17T21:15:25.999+00:00 | freeze | 86.00 | Completed | — |
| 41354e6ed | 2026-12-17T21:15:26.040+00:00 | resume | — | Refused (403) | — |
| 41354e6ed | 2026-12-17T21:15:26.067+00:00 | resume | — | Completed | — |
| 8618229ae | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| d969771f4 | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| fab4df769 | 2023-11-14T22:13:20.000+00:00 | freeze | 86.00 | Completed | — |
| fab4df769 | 2023-11-14T22:13:20.000+00:00 | resume | — | Refused (403) | — |
| fab4df769 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| fab4df769 | 2023-11-14T22:13:20.000+00:00 | resume | — | Completed | — |

### Import path checks

| File | Clock | Action | XLM | Result | Digest |
| --- | --- | --- | --- | --- | --- |
| 46195b02c | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| 46195b02c | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| 46195b02c | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| 46195b02c | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| 46195b02c | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| 49ad1cbb1 | 2026-12-17T21:16:42.524+00:00 | freeze | 86.00 | Completed | — |
| d153259d8 | 2026-12-17T21:16:42.531+00:00 | resume | — | Refused (403) | — |
| d153259d8 | 2026-12-17T21:16:42.534+00:00 | resume | — | Completed | — |
| d987a9d76 | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| 33836c5c7 | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| a4ca08009 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| a4ca08009 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| c7f6625a4 | 2026-12-17T21:16:37.358+00:00 | sign | 1.50 | Refused (409) | — |
| c7f6625a4 | 2026-12-17T21:16:37.361+00:00 | sign | 1.50 | Refused (422) | — |
| c7f6625a4 | 2026-12-17T21:16:37.368+00:00 | sign | 1.50 | Verified | 49ba10a279e14c29ee26a212ead3b0260022fe5a00634d8599bdda5354cf11cc |
| c7f6625a4 | 2026-12-17T21:16:37.431+00:00 | sign | 1.50 | Verified | d68ca6192e4b6aceb97c36fc476260e1e78d4a5a305249dc60ed966540c01316 |
| c7f6625a4 | 2026-12-17T21:16:37.434+00:00 | sign | 1.50 | Refused (409) | — |
| c7f6625a4 | 2026-12-17T21:16:37.467+00:00 | sign | 1.50 | Refused (403) | — |
| 5b55e78e4 | 2023-11-14T22:13:20.000+00:00 | freeze | 86.00 | Completed | — |
| 5b55e78e4 | 2023-11-14T22:13:20.000+00:00 | resume | — | Refused (403) | — |
| 5b55e78e4 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 5b55e78e4 | 2023-11-14T22:13:20.000+00:00 | resume | — | Completed | — |
| 175722a6d | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| 175722a6d | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | 3ff56b0e5db721686b88f75749adf360d1d8b527348296979233c38511984a46 |
| 175722a6d | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 7f2e3dc9c | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 7f2e3dc9c | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | b6911c3b9e819eee1d1981d6a5d7a011640bdacdf46da56c0d88658bd1e9788f |
| 4a7b9e822 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 3990dc842a10a5bdaa26737b784ea2f1e87f60c01d3a04fd56147c8e4ea5d059 |
| 10eecb6df | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 084144402c59fa1a0aac953dc3fdaa29ae54ff250c4d9557d3ebab456be9360c |
| 10eecb6df | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 10eecb6df | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 10eecb6df | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 7f76e538c380eb413497ec4517e5691129d7364e12c6fe30e994f8cededa1a1e |
| a2f36c396 | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| a2f36c396 | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | f170b5e0477a0569acbd60a9c24b179eefad48e4ba5d38b84ec7a44e5b276605 |
| a2f36c396 | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| a2f36c396 | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 291c482b9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 5406ba574ad9c7de93dfc794576fefaaec63471206e568c46460bd5864ed82cb |

### Host controls

| File | Clock | Action | XLM | Result | Digest |
| --- | --- | --- | --- | --- | --- |
| 02d48d362 | 2026-12-17T21:18:34.977+00:00 | sign | 101 | Refused (403) | — |
| 063d18584 | 2026-12-17T20:57:32.654+00:00 | sign | 7.2500001 | Refused (409) | — |
| 07303b75d | 2026-12-17T21:24:59.797+00:00 | sign | 101 | Refused (403) | — |
| 0c578432e | 2026-12-17T21:18:34.968+00:00 | sign | 15 | Refused (403) | — |
| 12dda2feb | 2026-12-17T20:54:25.873+00:00 | sign | 50.00 | Verified | 91d93bb757027ef7f38aa868028f5c7424931687f7d8426ccfa6317fc5dc2a75 |
| 12dda2feb | 2026-12-17T20:54:25.957+00:00 | agent | 86.00 | Verified | f9d3fca3be237372e450eb4d65822a04ae516bf2946517a5034204700d1c90fb |
| 12dda2feb | 2026-12-17T20:54:25.957+00:00 | sign | 64.0000001 | Refused (409) | — |
| 17f069937 | 2026-12-17T21:18:34.921+00:00 | sign | 7.2500001 | Refused (409) | — |
| 18bbb54c3 | 2026-12-17T21:21:56.431+00:00 | sign | 101 | Refused (403) | — |
| 23827a0cf | 2026-12-17T20:57:32.701+00:00 | sign | 101 | Refused (409) | — |
| 3221afd22 | 2026-12-17T21:21:56.425+00:00 | sign | 15 | Refused (403) | — |
| 35172294b | 2026-12-17T21:24:59.752+00:00 | sign | 7.2500001 | Refused (409) | — |
| 396e6fe59 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 6ac1442879efa76e7c36bffcfdfc89f818475639d5fbac1b27b1be75fbe6d177 |
| 3ca7e3a1e | 2026-12-17T21:16:33.614+00:00 | sign | 7.2500001 | Refused (409) | — |
| 425c71df0 | 2026-12-17T21:21:58.416+00:00 | sign | 50.00 | Verified | 97c01b6e47ad1dd7a824a91afbe0d14f9b7e3cbea55712fbb2ab00fdd95c9e21 |
| 425c71df0 | 2026-12-17T21:21:58.526+00:00 | sign | 86.00 | Verified | 3b373bcfce3e98f32c77c5e0639a54ab291b708e070ae0f76f0875ea839e17f1 |
| 425c71df0 | 2026-12-17T21:21:58.527+00:00 | sign | 64.0000001 | Refused (409) | — |
| 4b5485da5 | 2026-12-17T21:21:58.638+00:00 | sign | 50.00 | Verified | b505a621ebbed937e5f5feb344e27971069d7921aba5a9e343314ec4d4a4d63b |
| 4b5485da5 | 2026-12-17T21:21:58.742+00:00 | agent | 86.00 | Verified | 5887802eb3f332c55e144994a6cacda3c53d0ae6087e628e841ffc2cceb879eb |
| 4b5485da5 | 2026-12-17T21:21:58.743+00:00 | sign | 64.0000001 | Refused (409) | — |
| 4b7471216 | 2026-12-17T21:21:56.396+00:00 | sign | 7.2500001 | Refused (409) | — |
| 5225703ba | 2026-12-17T21:15:22.079+00:00 | sign | 7.2500001 | Refused (409) | — |
| 626d8a470 | 2026-12-17T21:15:23.714+00:00 | sign | 15 | Refused (403) | — |
| 8266044e7 | 2026-12-17T20:54:25.465+00:00 | sign | 1E-7 | Verified | fd7f7d3d56b51ba1daebcaf4daf7ef1034f63b3865cf3e841d0af583693e0525 |
| 8266044e7 | 2026-12-17T20:54:25.614+00:00 | agent | 86.00 | Verified | 88ec5bff8b7c42727af672569d86dd1d11a08c0f2e8abd3d5c1386589edb96fc |
| 8266044e7 | 2026-12-17T20:54:25.615+00:00 | sign | 14 | Refused (403) | — |
| 87dca601c | 2026-12-17T21:16:33.639+00:00 | sign | 15 | Refused (403) | — |
| 91b8a2be8 | 2026-12-17T21:25:00.656+00:00 | sign | 50.00 | Verified | 7ff939adde28ba50abd5fee3d2f90592a29f3ff3659d005d0a49cbb205710c97 |
| 91b8a2be8 | 2026-12-17T21:25:00.803+00:00 | agent | 86.00 | Verified | 16f447beec97702b291bfcb484cdd2f080138e30e129243d8bf66cf640baa43e |
| 91b8a2be8 | 2026-12-17T21:25:00.804+00:00 | sign | 64.0000001 | Refused (409) | — |
| 98958d2a1 | 2026-12-17T20:54:25.335+00:00 | sign | 7 | Refused (409) | — |
| 98958d2a1 | 2026-12-17T20:54:25.335+00:00 | sign | 100.0000001 | Refused (403) | — |
| 9d7587be1 | 2026-12-17T20:57:32.686+00:00 | sign | 15 | Refused (403) | — |
| 9e468d396 | 2026-12-17T20:54:25.700+00:00 | sign | 50.00 | Verified | b6cc2e0554352ae80e21482d469ab64f318fafe2668755288de218e75d18b93a |
| 9e468d396 | 2026-12-17T20:54:25.788+00:00 | sign | 86.00 | Verified | 2853942018eb7caa05b0eda61dfc6bb03c4d69a436c730ee3c1794156cc0ac9d |
| 9e468d396 | 2026-12-17T20:54:25.789+00:00 | sign | 64.0000001 | Refused (409) | — |
| a2a68b510 | 2026-12-17T21:24:59.786+00:00 | sign | 15 | Refused (403) | — |
| a463dc756 | 2026-12-17T21:16:33.621+00:00 | sign | 7 | Refused (409) | — |
| a463dc756 | 2026-12-17T21:16:33.621+00:00 | sign | 100.0000001 | Refused (403) | — |
| b6cb0d629 | 2026-12-17T21:16:33.645+00:00 | sign | 101 | Refused (403) | — |
| b8ae1a453 | 2026-12-17T20:57:34.209+00:00 | sign | 50.00 | Verified | 2183b6a91278522bcce611bf3d0541722215917e46dd480215e0896dcc5402fa |
| b8ae1a453 | 2026-12-17T20:57:34.329+00:00 | agent | 86.00 | Verified | 0f0d97cb0483a32167eb4092dd0b1a14f81157691e2b509869ccf3e0013c2cdf |
| b8ae1a453 | 2026-12-17T20:57:34.330+00:00 | sign | 64.0000001 | Refused (409) | — |
| c5b5b9fc4 | 2026-12-17T21:15:22.546+00:00 | sign | 7 | Refused (409) | — |
| c5b5b9fc4 | 2026-12-17T21:15:22.686+00:00 | sign | 100.0000001 | Refused (403) | — |
| d27e12a7d | 2026-12-17T21:15:23.763+00:00 | sign | 101 | Refused (403) | — |
| d4d149283 | 2026-12-17T20:54:25.326+00:00 | sign | 7.2500001 | Refused (409) | — |
| d53a1fa5c | 2026-12-17T21:25:00.353+00:00 | sign | 50.00 | Verified | 00efb0d1b1e5dee2218f5c12fa190a3bfbe9526136744cc63f0f42d998e65e10 |
| d53a1fa5c | 2026-12-17T21:25:00.482+00:00 | sign | 86.00 | Verified | fc0e0786745d7b653372d7c8e6e082881d7457f099f1119a8460a3eecdbe5413 |
| d53a1fa5c | 2026-12-17T21:25:00.485+00:00 | sign | 64.0000001 | Refused (409) | — |
| d57a13489 | 2026-12-17T20:57:33.954+00:00 | sign | 50.00 | Verified | ec10566072cf1c2d899948d7804f2cef49b624ec82c717f1b3b88ebce8c69687 |
| d57a13489 | 2026-12-17T20:57:34.077+00:00 | sign | 86.00 | Verified | 94054b2ebc0b9587d659515b9ea4b15e2b839f5f9243d28acef55b55fd6e252b |
| d57a13489 | 2026-12-17T20:57:34.078+00:00 | sign | 64.0000001 | Refused (409) | — |
| e911f9940 | 2026-12-17T21:21:58.039+00:00 | sign | 1E-7 | Verified | 8bfedf1a80a13f170fe150bf8e833f9ea93edd013f305f98b24ca8d71586f607 |
| e911f9940 | 2026-12-17T21:21:58.285+00:00 | agent | 86.00 | Verified | 58f2df331f4fc3f7c8651b1d6d5dd70eb4712a755f01a33332ffd2f6b4c1ce83 |
| e911f9940 | 2026-12-17T21:21:58.287+00:00 | sign | 14 | Refused (403) | — |
| f03e97073 | 2026-12-17T21:24:59.974+00:00 | sign | 1E-7 | Verified | a72312b754937061bb56eb8d8e6155ba3a6d3cf84dce3f408ad37f616b0b7bbb |
| f03e97073 | 2026-12-17T21:25:00.229+00:00 | agent | 86.00 | Verified | f27a5d546a6ba6fb33c589165bc1305c6b7de1fcc628d6a627eb92e15ab3152e |
| f03e97073 | 2026-12-17T21:25:00.230+00:00 | sign | 14 | Refused (403) | — |
| f14e1d86a | 2026-12-17T20:57:32.663+00:00 | sign | 7 | Refused (409) | — |
| f14e1d86a | 2026-12-17T20:57:32.663+00:00 | sign | 100.0000001 | Refused (403) | — |
| f3406f290 | 2026-12-17T21:24:59.763+00:00 | sign | 7 | Refused (409) | — |
| f3406f290 | 2026-12-17T21:24:59.764+00:00 | sign | 100.0000001 | Refused (403) | — |
| f8b475dc2 | 2026-12-17T21:21:56.404+00:00 | sign | 7 | Refused (409) | — |
| f8b475dc2 | 2026-12-17T21:21:56.405+00:00 | sign | 100.0000001 | Refused (403) | — |
| fa79af0d4 | 2026-12-17T20:57:33.614+00:00 | sign | 1E-7 | Verified | fe2cf46d543d2c631a69d844e92fd80f9d2902f21ec36d8e77e874d7caa98556 |
| fa79af0d4 | 2026-12-17T20:57:33.830+00:00 | agent | 86.00 | Verified | 6ff4a0b9633c4780416fe79357776484d828e81fff7374d0b93896f94a55a77b |
| fa79af0d4 | 2026-12-17T20:57:33.831+00:00 | sign | 14 | Refused (403) | — |
| fe743d45d | 2026-12-17T21:18:34.937+00:00 | sign | 7 | Refused (409) | — |
| fe743d45d | 2026-12-17T21:18:34.938+00:00 | sign | 100.0000001 | Refused (403) | — |

### Suite 4

| File | Clock | Action | XLM | Result | Digest |
| --- | --- | --- | --- | --- | --- |
| e89497e54 | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| e89497e54 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| e89497e54 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| e89497e54 | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| e89497e54 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| 87c159ec0 | 2026-12-17T21:18:44.784+00:00 | resume | — | Refused (403) | — |
| 87c159ec0 | 2026-12-17T21:18:44.808+00:00 | resume | — | Completed | — |
| fe60d9146 | 2026-12-17T21:18:44.737+00:00 | freeze | 86.00 | Completed | — |
| e6bcff9b3 | 2026-12-17T21:18:49.499+00:00 | sign | 7.25 | Refused (409) | — |
| e6bcff9b3 | 2026-12-17T21:18:49.639+00:00 | sign | 7.25 | Verified | 101ea0424d2561015fe8b68bb7471378c62fa37310d37e428dbf73efca9d9a13 |
| 88faad07c | 2026-12-17T21:19:15.680+00:00 | sign | 7.25 | Refused (409) | — |
| 88faad07c | 2026-12-17T21:19:15.788+00:00 | sign | 7.25 | Verified | 26109b90bb7c81e0d7df0be64689d6133a936d48bc125a7f35aefbfaa058257a |
| 2c83d58b9 | 2026-12-17T21:19:17.192+00:00 | sign | 7.25 | Refused (409) | — |
| 2c83d58b9 | 2026-12-17T21:19:17.296+00:00 | sign | 7.25 | Verified | a95648308ff7af07922fd74d1fb2c9fc4f2a05a05151c74cedd39de7e497162b |
| 7302ded9f | 2026-12-17T21:19:18.804+00:00 | sign | 7.25 | Refused (409) | — |
| 7302ded9f | 2026-12-17T21:19:18.915+00:00 | sign | 7.25 | Verified | db0702391e1972627ab2dec04b60017977f68c7c488b764a4e3ff5779234b6d0 |
| 18d98fae3 | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| 0dec6b3c6 | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| 90073b12c | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 90073b12c | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 1cd380818 | 2026-12-17T21:18:39.788+00:00 | sign | 1.50 | Refused (409) | — |
| 1cd380818 | 2026-12-17T21:18:39.791+00:00 | sign | 1.50 | Refused (422) | — |
| 1cd380818 | 2026-12-17T21:18:39.796+00:00 | sign | 1.50 | Verified | 2ff6cc414baca6a3984caac93bee50f7b0983f39cb5a73f634149adee0c3f003 |
| 1cd380818 | 2026-12-17T21:18:39.848+00:00 | sign | 1.50 | Verified | 71bf34b188397ab4a9e9f4ee2c9174a10a272a752a8c3f2f953dd84087ab2e66 |
| 1cd380818 | 2026-12-17T21:18:39.852+00:00 | sign | 1.50 | Refused (409) | — |
| 1cd380818 | 2026-12-17T21:18:39.884+00:00 | sign | 1.50 | Refused (403) | — |
| 0e05c1341 | 2023-11-14T22:13:20.000+00:00 | freeze | 86.00 | Completed | — |
| 0e05c1341 | 2023-11-14T22:13:20.000+00:00 | resume | — | Refused (403) | — |
| 0e05c1341 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 0e05c1341 | 2023-11-14T22:13:20.000+00:00 | resume | — | Completed | — |
| df2c9cb0c | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| df2c9cb0c | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | 282e46dee72d19dc8947e3af889b6b4be4662ce494bab8d7891bbbf00f3f1e0f |
| df2c9cb0c | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 0128be0cf | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 0128be0cf | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | c1f47d2f4c5ee9cea44f5b77cd8ccc820d240519f5eeec4a2f272c9315fa6f7a |
| 69e57371b | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 6d779dac0f07a15dec7a74e703af51af925a77ee2be0deba3f8d855c64477d25 |
| 34ebbd1cf | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 344547a1bfb8fe9c4ecfd0a4f2fc8beccf8f0bcfe72883aa14cb9a86e1292dec |
| 34ebbd1cf | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 34ebbd1cf | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 34ebbd1cf | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | ac7d56eb2807fda8def57810ec591d9959d34c518fc0da834b1d15df46933924 |
| 25fac834c | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| 25fac834c | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | 62890038ed9c8c319075344890a27d202e290edafbcd8779395235e7add9f3fe |
| 25fac834c | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| 25fac834c | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 5f1f73aa9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 2fb3e32554dba336f75d9803371a99fc76e7f272f549a4e1374d0518c0bb720b |

### Suite 6

| File | Clock | Action | XLM | Result | Digest |
| --- | --- | --- | --- | --- | --- |
| e78d1de32 | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| e78d1de32 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| e78d1de32 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| e78d1de32 | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| e78d1de32 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| 34f84bf63 | 2026-12-17T21:22:06.137+00:00 | resume | — | Refused (403) | — |
| 34f84bf63 | 2026-12-17T21:22:06.140+00:00 | resume | — | Completed | — |
| 93971908e | 2026-12-17T21:22:06.130+00:00 | freeze | 86.00 | Completed | — |
| 37a6ea283 | 2026-12-17T21:22:07.875+00:00 | sign | 7.25 | Refused (409) | — |
| 37a6ea283 | 2026-12-17T21:22:07.947+00:00 | sign | 7.25 | Verified | accf87a04e82b57588181d2255cc437382ffaa0f7857c4c384e5742703131f99 |
| 5060445b9 | 2026-12-17T21:22:09.137+00:00 | sign | 7.25 | Refused (409) | — |
| 5060445b9 | 2026-12-17T21:22:09.317+00:00 | sign | 7.25 | Verified | 46ac2af2d3bcc7ef1466b37826f970a8ae598bcccbcf6a5a83c43a6ce4250932 |
| 3f07e1f52 | 2026-12-17T21:22:10.397+00:00 | sign | 7.25 | Refused (409) | — |
| 3f07e1f52 | 2026-12-17T21:22:10.474+00:00 | sign | 7.25 | Verified | 33834f3a866bb4570115b5b4b89aa7c8fb9aa822f2fbcbc57f5aef27f3126315 |
| 302e631c2 | 2026-12-17T21:22:12.400+00:00 | sign | 7.25 | Refused (409) | — |
| 302e631c2 | 2026-12-17T21:22:12.525+00:00 | sign | 7.25 | Verified | c0c7e9cb19c985bb847c9ad7ccec8b2e6abf71e93e2e855afd551596918187e5 |
| 9a24842bf | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| 1774cb7c5 | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| 5a27cd24a | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 5a27cd24a | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 72c641a13 | 2026-12-17T21:22:01.924+00:00 | sign | 1.50 | Refused (409) | — |
| 72c641a13 | 2026-12-17T21:22:01.927+00:00 | sign | 1.50 | Refused (422) | — |
| 72c641a13 | 2026-12-17T21:22:01.932+00:00 | sign | 1.50 | Verified | e515565f627f200fc7d12e3e711dba3f6cf29c9af0455e14068fa8bd12cdc071 |
| 72c641a13 | 2026-12-17T21:22:01.984+00:00 | sign | 1.50 | Verified | 89be9d42bf226681bb521ceac2fc7a4ee6082e6e9547afd741a24e4d1347784e |
| 72c641a13 | 2026-12-17T21:22:01.988+00:00 | sign | 1.50 | Refused (409) | — |
| 72c641a13 | 2026-12-17T21:22:02.021+00:00 | sign | 1.50 | Refused (403) | — |
| 376e22a52 | 2023-11-14T22:13:20.000+00:00 | freeze | 86.00 | Completed | — |
| 376e22a52 | 2023-11-14T22:13:20.000+00:00 | resume | — | Refused (403) | — |
| 376e22a52 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 376e22a52 | 2023-11-14T22:13:20.000+00:00 | resume | — | Completed | — |
| c2cd115c2 | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| c2cd115c2 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | 14085db0c247ec56fddb77d10c9044ee8e55f84ebb4154f50e4269ec309d80ca |
| c2cd115c2 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 6806323d9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 6806323d9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | d1dc144f7d63e522ea07ecb4347c7800db846496ae284d5998f5d676656ce8fe |
| 857080164 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 33c02fadae3561d80287571c0678aa4363e97325e58ab399c9411210dfb029d5 |
| dedf8d452 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 88741d68bd12117cd086cff9b74e4e5b0047c1f704d2ff9f418743bad13f3309 |
| dedf8d452 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| dedf8d452 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| dedf8d452 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 52e92a630c8c148fcad28f77cd61fcbc66e0003ecf67b35873d77d0c3f489386 |
| ad13748b0 | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| ad13748b0 | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | 1c52a34231a44e669b90f0c9e75fdd0ece7a769bb1d3eed069d67887d0bcf319 |
| ad13748b0 | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| ad13748b0 | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 13a993579 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | ddf06736241232a81553b9de836ab5a253f3b4cccc029f673575fe257fee2f1b |

### Suite 7

| File | Clock | Action | XLM | Result | Digest |
| --- | --- | --- | --- | --- | --- |
| dbd5d7540 | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| dbd5d7540 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| dbd5d7540 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| dbd5d7540 | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| dbd5d7540 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| 1e801e953 | 2026-12-17T21:25:11.817+00:00 | resume | — | Refused (403) | — |
| 1e801e953 | 2026-12-17T21:25:11.824+00:00 | resume | — | Completed | — |
| ea091b13a | 2026-12-17T21:25:11.807+00:00 | freeze | 86.00 | Completed | — |
| 6c0c8785d | 2026-12-17T21:25:13.761+00:00 | sign | 7.25 | Refused (409) | — |
| 6c0c8785d | 2026-12-17T21:25:13.849+00:00 | sign | 7.25 | Verified | 218c9facb35c86889a9b03a30eadfd974a759a0e525517227a3f03b5c2213f5c |
| c8bd53706 | 2026-12-17T21:25:15.145+00:00 | sign | 7.25 | Refused (409) | — |
| c8bd53706 | 2026-12-17T21:25:15.224+00:00 | sign | 7.25 | Verified | 8b8e36a8c43a8d2ba549a44610bb19ec2bcd8f516fb0b344ee73c2c6a93e9e4c |
| ee5c8add7 | 2026-12-17T21:25:16.101+00:00 | sign | 7.25 | Refused (409) | — |
| ee5c8add7 | 2026-12-17T21:25:16.176+00:00 | sign | 7.25 | Verified | 23188da0dcc59749fa7fc41dbeced8cd219e51988aef723a484206d83bfe2ab1 |
| d3d8e38a7 | 2026-12-17T21:25:17.327+00:00 | sign | 7.25 | Refused (409) | — |
| d3d8e38a7 | 2026-12-17T21:25:17.409+00:00 | sign | 7.25 | Verified | b348009a971c5999ac2aa762659e3f92de9a5010756c31a742842a00eff34c5f |
| 544841ee7 | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| ab60d8561 | 2023-11-14T22:13:20.000+00:00 | revoke | 86.00 | Completed | — |
| b9b4ccd85 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| b9b4ccd85 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 800fb9a1a | 2026-12-17T21:25:04.911+00:00 | sign | 1.50 | Refused (409) | — |
| 800fb9a1a | 2026-12-17T21:25:04.914+00:00 | sign | 1.50 | Refused (422) | — |
| 800fb9a1a | 2026-12-17T21:25:04.919+00:00 | sign | 1.50 | Verified | fbb840336b95de07801f2865a264c5b6603c08f0878b493ed2433f32b95bff3c |
| 800fb9a1a | 2026-12-17T21:25:04.972+00:00 | sign | 1.50 | Verified | 68636414a008166d956e99c4d754425053a62ec4035d3804a477cc21c30d5f9d |
| 800fb9a1a | 2026-12-17T21:25:04.975+00:00 | sign | 1.50 | Refused (409) | — |
| 800fb9a1a | 2026-12-17T21:25:05.007+00:00 | sign | 1.50 | Refused (403) | — |
| 411116897 | 2023-11-14T22:13:20.000+00:00 | freeze | 86.00 | Completed | — |
| 411116897 | 2023-11-14T22:13:20.000+00:00 | resume | — | Refused (403) | — |
| 411116897 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 411116897 | 2023-11-14T22:13:20.000+00:00 | resume | — | Completed | — |
| 63a578052 | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| 63a578052 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | 36966d6c428bed668cffbf3f4e7660b9e5391b72bc0409d2a266b3f322c96c44 |
| 63a578052 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 6183ac4f2 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 6183ac4f2 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | d8622afe27c7cd87bcd2d6c62176bd20aa700967290636a6ef0c629a364c2c65 |
| 2c5939bf1 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | fe828e59870a3c422f95c8013da28cf69894abac356dd856494a9c57d3d23805 |
| c7e7b60b0 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 3f16057d5cfc1a5225765ec113e249db0b95a157872aca1519d298d4f64b1043 |
| c7e7b60b0 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| c7e7b60b0 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| c7e7b60b0 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | df2fac1aeac8095d392605098827c434623b1f5414b329e892800d2753580fc8 |
| 9f7fc2987 | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| 9f7fc2987 | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | 9f66513b91c6d7dc000f9801069bcd97c1b431861a74ad4718797fdac6d9a89c |
| 9f7fc2987 | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| 9f7fc2987 | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 9804e8f5e | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 168044aa42999175f5ba7c09188bd24b022782ef306bbb9f01f16645d010566f |

## Headset API journals

| Run | UTC | Party | Amount | Status | Digest |
| --- | --- | --- | --- | --- | --- |
| First checks | 2026-12-17T21:06:14.210+00:00 | Ada | 1.00 local XLM | requested | `7ceb0997ca1bb0877f1355c7099f27126c1274a2d726948533e956cea9ae2075` |
| First checks | 2026-12-17T21:06:14.212+00:00 | Ada | 1.00 local XLM | refused | `7ceb0997ca1bb0877f1355c7099f27126c1274a2d726948533e956cea9ae2075` |
| First checks | 2026-12-17T21:06:14.214+00:00 | Ada | 1.00 local XLM | requested | `fb718fce8a50f148994aab2798a2d01730e7a5226f98640972862260e98e2c78` |
| First checks | 2026-12-17T21:06:14.216+00:00 | Ada | 1.00 local XLM | cancelled | `fb718fce8a50f148994aab2798a2d01730e7a5226f98640972862260e98e2c78` |
| First checks | 2026-12-17T21:06:14.246+00:00 | Orbit Books | 12.75 local XLM | requested | `850bb2c314cd4c358d845eae6d5713cc4162acce4830d40c74286798c0181bce` |
| First checks | 2026-12-17T21:06:14.250+00:00 | Orbit Books | 12.75 local XLM | verified | `850bb2c314cd4c358d845eae6d5713cc4162acce4830d40c74286798c0181bce` |
| First checks | 2026-12-17T21:06:14.255+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | requested | `ae53105bb24729632ae02f777c5df91887c7f25c8da6893e1fa1f9a37aa92c4b` |
| First checks | 2026-12-17T21:06:14.256+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | cancelled | `ae53105bb24729632ae02f777c5df91887c7f25c8da6893e1fa1f9a37aa92c4b` |
| First checks | 2026-12-17T21:06:14.184+00:00 | Ada | 1.00 local XLM | requested | `aa64800656ddd5a6393742b6fa09fa5d9e0b1b2a48ea0121223906daec2f231d` |
| First checks | 2026-12-17T21:06:14.190+00:00 | Ada | 1.00 local XLM | verified | `aa64800656ddd5a6393742b6fa09fa5d9e0b1b2a48ea0121223906daec2f231d` |
| First checks | 2026-12-17T21:06:14.193+00:00 | Ada | 1.00 local XLM | requested | `81855186160e91d3edce626dc80b3170a8750a2475a171dd4882b8a15c445aff` |
| First checks | 2026-12-17T21:06:14.197+00:00 | Ada | 1.00 local XLM | refused | `81855186160e91d3edce626dc80b3170a8750a2475a171dd4882b8a15c445aff` |
| First checks | 2026-12-17T21:06:14.198+00:00 | Ada | 1.00 local XLM | requested | `3fd461ee591e66e7281cac92d42ece38aa7cd3ae9cb4c5ef4267c71d9b642131` |
| First checks | 2026-12-17T21:06:14.200+00:00 | Ada | 1.00 local XLM | cancelled | `3fd461ee591e66e7281cac92d42ece38aa7cd3ae9cb4c5ef4267c71d9b642131` |
| First checks | 2026-12-17T21:06:20.600+00:00 | Ada | 1.00 local XLM | requested | `89426b248072b188d3fffceb019fdf92cc1c22397ba1e44232a82190d947c0c5` |
| First checks | 2026-12-17T21:06:20.618+00:00 | Ada | 1.00 local XLM | verified | `89426b248072b188d3fffceb019fdf92cc1c22397ba1e44232a82190d947c0c5` |
| First checks | 2026-12-17T21:06:20.636+00:00 | Ada | 1.00 local XLM | requested | `35ceb3e2cf4a2323174ee77fd945ae94e2701c75819836169f4568356b9070a6` |
| First checks | 2026-12-17T21:06:20.654+00:00 | Ada | 1.00 local XLM | refused | `35ceb3e2cf4a2323174ee77fd945ae94e2701c75819836169f4568356b9070a6` |
| Import path checks | 2026-12-17T21:16:33.787+00:00 | Ada | 1.00 local XLM | requested | `875306ff112349cd4587554018e8ddadf78dd50313a68538e268bd6c3017e37b` |
| Import path checks | 2026-12-17T21:16:33.788+00:00 | Ada | 1.00 local XLM | refused | `875306ff112349cd4587554018e8ddadf78dd50313a68538e268bd6c3017e37b` |
| Import path checks | 2026-12-17T21:16:33.790+00:00 | Ada | 1.00 local XLM | requested | `aa670a311e96636a20a9a1d0d0856d616e6aa897299da13a71e0cfcc802d4c9e` |
| Import path checks | 2026-12-17T21:16:33.791+00:00 | Ada | 1.00 local XLM | cancelled | `aa670a311e96636a20a9a1d0d0856d616e6aa897299da13a71e0cfcc802d4c9e` |
| Import path checks | 2026-12-17T21:16:33.816+00:00 | Orbit Books | 12.75 local XLM | requested | `891f3c8e98196f2074c7200db13a9bd73ff3b2f7e6fbe4e5405702f68c5d5a1f` |
| Import path checks | 2026-12-17T21:16:33.820+00:00 | Orbit Books | 12.75 local XLM | verified | `891f3c8e98196f2074c7200db13a9bd73ff3b2f7e6fbe4e5405702f68c5d5a1f` |
| Import path checks | 2026-12-17T21:16:33.824+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | requested | `2cdaeaf4f47e9bf7cb36d19067e754a4cd07cc62188e14cd8d56e33787198959` |
| Import path checks | 2026-12-17T21:16:33.825+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | cancelled | `2cdaeaf4f47e9bf7cb36d19067e754a4cd07cc62188e14cd8d56e33787198959` |
| Import path checks | 2026-12-17T21:16:33.765+00:00 | Ada | 1.00 local XLM | requested | `15935f5d6f370a1454facfcc0dc3e66821f93cd5ad1d4e79a42a1ba79de531f7` |
| Import path checks | 2026-12-17T21:16:33.771+00:00 | Ada | 1.00 local XLM | verified | `15935f5d6f370a1454facfcc0dc3e66821f93cd5ad1d4e79a42a1ba79de531f7` |
| Import path checks | 2026-12-17T21:16:33.774+00:00 | Ada | 1.00 local XLM | requested | `830e69cd5568ee3633ec30387902f5cffaef96794aa6bd8996ce905633a5d459` |
| Import path checks | 2026-12-17T21:16:33.777+00:00 | Ada | 1.00 local XLM | refused | `830e69cd5568ee3633ec30387902f5cffaef96794aa6bd8996ce905633a5d459` |
| Import path checks | 2026-12-17T21:16:33.778+00:00 | Ada | 1.00 local XLM | requested | `3ec46df0482dc5bcc0c83f9abce17973cd30a86cc840887b3f7fe8fb55c55c5b` |
| Import path checks | 2026-12-17T21:16:33.779+00:00 | Ada | 1.00 local XLM | cancelled | `3ec46df0482dc5bcc0c83f9abce17973cd30a86cc840887b3f7fe8fb55c55c5b` |
| Suite 4 | 2026-12-17T21:18:35.507+00:00 | Ada | 1.00 local XLM | requested | `9c2143f731648f2515e11a26f4a1f0adc7b02d7b08877501d1b3114f26d97dd5` |
| Suite 4 | 2026-12-17T21:18:35.512+00:00 | Ada | 1.00 local XLM | refused | `9c2143f731648f2515e11a26f4a1f0adc7b02d7b08877501d1b3114f26d97dd5` |
| Suite 4 | 2026-12-17T21:18:35.521+00:00 | Ada | 1.00 local XLM | requested | `9666f8699c1d76b3cc08b8ae01c71e4e685401433b975901eed0e641dfa53f3c` |
| Suite 4 | 2026-12-17T21:18:35.527+00:00 | Ada | 1.00 local XLM | cancelled | `9666f8699c1d76b3cc08b8ae01c71e4e685401433b975901eed0e641dfa53f3c` |
| Suite 4 | 2026-12-17T21:18:35.652+00:00 | Orbit Books | 12.75 local XLM | requested | `aa4936e2088cd367641d3037e2c28ecff9708a75129ed831c5a02925255a8e0c` |
| Suite 4 | 2026-12-17T21:18:35.664+00:00 | Orbit Books | 12.75 local XLM | verified | `aa4936e2088cd367641d3037e2c28ecff9708a75129ed831c5a02925255a8e0c` |
| Suite 4 | 2026-12-17T21:18:35.679+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | requested | `5e2d95fa8c0d664a8386d6ee1621e47c6cafc23ec121078c26285b0de40e0d92` |
| Suite 4 | 2026-12-17T21:18:35.681+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | cancelled | `5e2d95fa8c0d664a8386d6ee1621e47c6cafc23ec121078c26285b0de40e0d92` |
| Suite 4 | 2026-12-17T21:18:35.398+00:00 | Ada | 1.00 local XLM | requested | `a389294051e358f264269c570591a253cfa9775ed1f54084c24fb720cca096ba` |
| Suite 4 | 2026-12-17T21:18:35.429+00:00 | Ada | 1.00 local XLM | verified | `a389294051e358f264269c570591a253cfa9775ed1f54084c24fb720cca096ba` |
| Suite 4 | 2026-12-17T21:18:35.443+00:00 | Ada | 1.00 local XLM | requested | `9ef931d4ca1a53addb0d2024114f25dc16ef3b718010b95bd00d22b6ccee8ece` |
| Suite 4 | 2026-12-17T21:18:35.453+00:00 | Ada | 1.00 local XLM | refused | `9ef931d4ca1a53addb0d2024114f25dc16ef3b718010b95bd00d22b6ccee8ece` |
| Suite 4 | 2026-12-17T21:18:35.466+00:00 | Ada | 1.00 local XLM | requested | `ebf34e85e5bfe1bff21521f11fcecb69cac32887fb0eff60b2d82695ab4c9910` |
| Suite 4 | 2026-12-17T21:18:35.476+00:00 | Ada | 1.00 local XLM | cancelled | `ebf34e85e5bfe1bff21521f11fcecb69cac32887fb0eff60b2d82695ab4c9910` |
| Suite 6 | 2026-12-17T21:21:58.883+00:00 | Ada | 1.00 local XLM | requested | `225cab403c89ffc47390799ca515849b6b9fbcc9a9a6cebf12164f1ab21346c4` |
| Suite 6 | 2026-12-17T21:21:58.884+00:00 | Ada | 1.00 local XLM | refused | `225cab403c89ffc47390799ca515849b6b9fbcc9a9a6cebf12164f1ab21346c4` |
| Suite 6 | 2026-12-17T21:21:58.886+00:00 | Ada | 1.00 local XLM | requested | `b647c10de280a7447dd28d64940d4f9113f98c616779eea640531f77343ead99` |
| Suite 6 | 2026-12-17T21:21:58.887+00:00 | Ada | 1.00 local XLM | cancelled | `b647c10de280a7447dd28d64940d4f9113f98c616779eea640531f77343ead99` |
| Suite 6 | 2026-12-17T21:21:58.913+00:00 | Orbit Books | 12.75 local XLM | requested | `99592ae8f9ecfa90840c49657c29f3f7430975edecf8d7792a37a05e8c4f1212` |
| Suite 6 | 2026-12-17T21:21:58.917+00:00 | Orbit Books | 12.75 local XLM | verified | `99592ae8f9ecfa90840c49657c29f3f7430975edecf8d7792a37a05e8c4f1212` |
| Suite 6 | 2026-12-17T21:21:58.921+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | requested | `1d6e2e4e4147ff14246d1a4d306c68f2e69b485ef8eb3f447c9430e565e91110` |
| Suite 6 | 2026-12-17T21:21:58.922+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | cancelled | `1d6e2e4e4147ff14246d1a4d306c68f2e69b485ef8eb3f447c9430e565e91110` |
| Suite 6 | 2026-12-17T21:21:58.862+00:00 | Ada | 1.00 local XLM | requested | `85c037113d6b49e8b65ffcea93bdc0d4c893183cf54f1a44204df5004f86e863` |
| Suite 6 | 2026-12-17T21:21:58.867+00:00 | Ada | 1.00 local XLM | verified | `85c037113d6b49e8b65ffcea93bdc0d4c893183cf54f1a44204df5004f86e863` |
| Suite 6 | 2026-12-17T21:21:58.870+00:00 | Ada | 1.00 local XLM | requested | `ece05397c326e7e1160236b4f1e14d91abb7b372c76408762558c18e02036476` |
| Suite 6 | 2026-12-17T21:21:58.873+00:00 | Ada | 1.00 local XLM | refused | `ece05397c326e7e1160236b4f1e14d91abb7b372c76408762558c18e02036476` |
| Suite 6 | 2026-12-17T21:21:58.874+00:00 | Ada | 1.00 local XLM | requested | `7b6f7511db07dd8c2a5e20fce171c939053a6185d39abd47c31138e4963b8926` |
| Suite 6 | 2026-12-17T21:21:58.876+00:00 | Ada | 1.00 local XLM | cancelled | `7b6f7511db07dd8c2a5e20fce171c939053a6185d39abd47c31138e4963b8926` |
| Suite 7 | 2026-12-17T21:25:01.039+00:00 | Ada | 1.00 local XLM | requested | `cce665659fed4fccbfcb2b16341d1966ac51eb406da17b5ac85909343fae17fc` |
| Suite 7 | 2026-12-17T21:25:01.041+00:00 | Ada | 1.00 local XLM | refused | `cce665659fed4fccbfcb2b16341d1966ac51eb406da17b5ac85909343fae17fc` |
| Suite 7 | 2026-12-17T21:25:01.044+00:00 | Ada | 1.00 local XLM | requested | `f76bc88794ddf6bee0870ef3aa02a8c98cb30ef3c83bb38c75e18fb155ed52ed` |
| Suite 7 | 2026-12-17T21:25:01.045+00:00 | Ada | 1.00 local XLM | cancelled | `f76bc88794ddf6bee0870ef3aa02a8c98cb30ef3c83bb38c75e18fb155ed52ed` |
| Suite 7 | 2026-12-17T21:25:01.085+00:00 | Orbit Books | 12.75 local XLM | requested | `dfba1ff3021740463ba2972f8a25172cc46abbc134f233590a84e5ddfb186f6a` |
| Suite 7 | 2026-12-17T21:25:01.091+00:00 | Orbit Books | 12.75 local XLM | verified | `dfba1ff3021740463ba2972f8a25172cc46abbc134f233590a84e5ddfb186f6a` |
| Suite 7 | 2026-12-17T21:25:01.099+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | requested | `e45db84247832c82ca1703280a68af711a2329368b43f73ea8355eb9fc5d14c6` |
| Suite 7 | 2026-12-17T21:25:01.100+00:00 | GAVK3MFHAHREBQF7MV43ZULSHWO7RJRV3CRX7Q4FOAMIO3GFCRY2CFFA | 87.25 local XLM | cancelled | `e45db84247832c82ca1703280a68af711a2329368b43f73ea8355eb9fc5d14c6` |
| Suite 7 | 2026-12-17T21:25:00.992+00:00 | Ada | 1.00 local XLM | requested | `cedc1b7661d2287454b24dfa4f20c8f65c87c02bb30b30aa5512f63d2357abaa` |
| Suite 7 | 2026-12-17T21:25:01.000+00:00 | Ada | 1.00 local XLM | verified | `cedc1b7661d2287454b24dfa4f20c8f65c87c02bb30b30aa5512f63d2357abaa` |
| Suite 7 | 2026-12-17T21:25:01.011+00:00 | Ada | 1.00 local XLM | requested | `06ffb8508291296adc2110dc7cdb7c4669b2a7673450f0659e7233942214a2a6` |
| Suite 7 | 2026-12-17T21:25:01.019+00:00 | Ada | 1.00 local XLM | refused | `06ffb8508291296adc2110dc7cdb7c4669b2a7673450f0659e7233942214a2a6` |
| Suite 7 | 2026-12-17T21:25:01.023+00:00 | Ada | 1.00 local XLM | requested | `20297a0acc98384ca18cc9ae03cd2e7f7fefdd0bc40284827e40680b2903b3cd` |
| Suite 7 | 2026-12-17T21:25:01.026+00:00 | Ada | 1.00 local XLM | cancelled | `20297a0acc98384ca18cc9ae03cd2e7f7fefdd0bc40284827e40680b2903b3cd` |

## Synthetic host journal fixtures

These tests check the journal format with fixed inputs. Identical tables are printed once with each file listed. The separate Guarded host journal records the executed Wasm tests.

### Local presence boundary · Synthetic control · 2e1e38e28

Import path checks · 2e1e38e28, Suite 4 · 7ef603a77, Suite 6 · a814b0d8a, Suite 7 · 0290c2cdf

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |

### Agent escalation · Synthetic control · abdc7a9d7

Import path checks · abdc7a9d7, Suite 4 · 74a8c06cf, Suite 6 · b7d1f6f10, Suite 7 · a880f3b7b

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Agent | Approved merchant, 5 | Accepted | 495 | 5 |
| 1 | Agent | Unlisted merchant, 1 | Rejected | 495 | 5 |
| 1 | Agent | Over budget, 15 | Rejected | 495 | 5 |
| 1 | Joint | Missing heartbeat, 15 | Rejected | 495 | 5 |
| 1 | Neural | Heartbeat | Accepted | 495 | 5 |
| 1 | Agent | Missing neural proof, 15 | Rejected | 495 | 5 |
| 1 | Joint | Escalation, 15 | Accepted | 480 | 20 |
| 1 | Joint | Repeat transfer nonce | Rejected | 480 | 20 |

### High-value authorization · Synthetic control · 1640ff791

Import path checks · 1640ff791, Suite 4 · 2aa7913c6, Suite 6 · 9712a2aad, Suite 7 · 1046b826a

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Neural | Heartbeat | Accepted | 500 | 0 |
| 1 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 1 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 1 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 1 | Joint | Duplicate transfer | Rejected | 350 | 150 |

### High-value authorization · Synthetic control · b07dce37e

Import path checks · b07dce37e, Suite 4 · 142fa6e97, Suite 6 · 84d807a43, Suite 7 · acb813dad

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |

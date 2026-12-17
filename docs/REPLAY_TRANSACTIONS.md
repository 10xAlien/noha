# Cross-day wallet activity

These [browser runs](../tests/replay.spec.ts) used public OpenNeuro EEG and disposable signing keys on 17 December 2026. The table covers local activity. See [the browser payment](TRANSACTIONS.md#browser-payment-with-cross-day-eeg) for the linked testnet run. The digests identify signed local instructions. [Stellar transaction hashes](TRANSACTIONS.md), [local Wasm calls](LOCAL_TRANSACTIONS.md) and [mock activity](UI_TESTS.md) have separate journals.

Each enrollment starts at 500 simulated XLM. Participant 46 supplied the two day-one enrollment sessions and return readings 4 and 5. The refusal on unlock used participant 45. Direct transfers went to Ada. The 120 XLM refusal tested an absent passkey, followed by a verified assertion from an isolated virtual authenticator. Reissue and restore preserved the signer. Replacement started a different account for the 86 XLM Northwind Air order.

The engine writes a new Markdown file in `.cache/replay-transactions/` for each active session. It omits private inputs, personal recording dates, account keys and file paths. [Receipt verification](RECORDINGS.md#verify-a-receipt) recomputes each instruction digest and checks its signatures.

## Browser run 1

| UTC | Operation | XLM | Outcome | Authorization digest | Balance |
| --- | --- | --- | --- | --- | ---: |
| 07:22:14.213 | enroll | — | Completed | — | 500.00 |
| 07:22:17.670 | unlock | — | Verified | `e381d78e61950ded14a17a46a7671dce77fee46f8522e4a08930964d4e60f0bf` | 500.00 |
| 07:22:19.680 | sign | 25.00 | Verified | `243f8dddf95d9a826fbe196439d7d2acc76f15eb63994abe2d0d8515d52a9976` | 475.00 |

## Browser run 2

| UTC | Operation | XLM | Outcome | Authorization digest | Balance |
| --- | --- | --- | --- | --- | ---: |
| 07:30:03.969 | enroll | — | Completed | — | 500.00 |
| 07:30:04.517 | unlock | — | Refused (403) | — | 500.00 |
| 07:30:07.024 | unlock | — | Verified | `26921a0a3f3902c9d466a2ab334ca9632cdaa64d88f57e8557f09d8143769e90` | 500.00 |
| 07:30:07.959 | sign | 25.00 | Verified | `51b3dca8737d8dedb6244bf3cf0650732b71779fd88d2ff49376524f86830c8a` | 475.00 |
| 07:30:09.034 | restore | — | Completed | — | 475.00 |
| 07:30:09.174 | unlock | — | Verified | `94d0f0f66af637cdf3a1017798b22df5d7d027fa06ad0ec5bad122e8fe6072e2` | 475.00 |
| 07:30:09.908 | register | — | Completed | — | 475.00 |
| 07:30:09.996 | sign | 120.00 | Refused (403) | — | 475.00 |
| 07:30:11.062 | sign | 120.00 | Verified | `fcca188ad5892f2c1560051dc9959f3e3fdf2de55d9f6b35f663e2b702dd8536` | 355.00 |
| 07:30:14.926 | reissue | — | Verified | `9144e4a2a69635b195c55f400324dabea7bd4ca3a2abfffefc4f1c165c2a1266` | 355.00 |

## Browser run 3

| UTC | Operation | XLM | Outcome | Authorization digest | Balance |
| --- | --- | --- | --- | --- | ---: |
| 07:33:40.470 | enroll | — | Completed | — | 500.00 |
| 07:33:40.920 | unlock | — | Refused (403) | — | 500.00 |
| 07:33:43.497 | unlock | — | Verified | `65d46227723a02e5a3766d2cf75e19345aaeb4cdee6260138c71e8d8cafef12c` | 500.00 |
| 07:33:44.415 | sign | 25.00 | Verified | `fb24799253990ed6a81b1c49d895ff8376a23ef128f090b19dc6ced02f40c909` | 475.00 |
| 07:33:45.505 | restore | — | Completed | — | 475.00 |
| 07:33:45.648 | unlock | — | Verified | `5ba739d0754644810b3a6d3030951ce68c23537db0f920e3e7515ab361c1be41` | 475.00 |
| 07:33:46.237 | register | — | Completed | — | 475.00 |
| 07:33:46.335 | sign | 120.00 | Refused (403) | — | 475.00 |
| 07:33:47.097 | sign | 120.00 | Verified | `a447daf591bcf2681cd98de8ca9fa7910088c838982246bfe9547804ab2897b0` | 355.00 |
| 07:33:48.227 | reissue | — | Verified | `9ba084c18366b7d9ecd3647868bcd61007e37359c87ecaea349541d2ff7d1127` | 355.00 |
| 07:33:49.305 | enroll | — | Completed | — | 500.00 |
| 07:33:49.700 | unlock | — | Verified | `fc357a96841a9bb9ec2fe4c009967b71b547e06eff1c6efd7b4eb84aa8ff1437` | 500.00 |
| 07:33:50.067 | agent | 86.00 | Verified | `a2a50e28faaff7b65ee0a357bbea446e1ad2e8cf9443db6a5e92d5366e9c7c4b` | 414.00 |

## Browser run 4

| UTC | Operation | XLM | Outcome | Authorization digest | Balance |
| --- | --- | --- | --- | --- | ---: |
| 07:39:20.967 | enroll | — | Completed | — | 500.00 |
| 07:39:21.210 | unlock | — | Refused (403) | — | 500.00 |
| 07:39:23.660 | unlock | — | Verified | `362759e1051a3ee9d451fb8e83bf52f337657b947aaafb0481cf9ae1e6e603a5` | 500.00 |
| 07:39:24.612 | sign | 25.00 | Verified | `ada35c38bfb6ca542cfbdc02a0f2736f17d7210b1639a6c9570f701b9bb52f59` | 475.00 |
| 07:39:25.608 | restore | — | Completed | — | 475.00 |
| 07:39:25.752 | unlock | — | Verified | `9bdbf4f41b16a65e34587e8b295053c1f2ca28ce07330780aaa272eefe787d4d` | 475.00 |
| 07:39:26.348 | register | — | Completed | — | 475.00 |
| 07:39:26.461 | sign | 120.00 | Refused (403) | — | 475.00 |
| 07:39:27.197 | sign | 120.00 | Verified | `db69196efa63285501dbb9c90210096e034522fc4c1914176365f2bf1f61ec38` | 355.00 |
| 07:39:28.205 | reissue | — | Verified | `4200a195b67b8a0a4e14ceb336ec6e50df1d9534db32cad4b18e51727b01d7d8` | 355.00 |
| 07:39:28.975 | enroll | — | Completed | — | 500.00 |
| 07:39:29.335 | unlock | — | Verified | `d4a55f832075750275cbdac20833edc704806a06bd44cf50bf566e63995cd620` | 500.00 |
| 07:39:29.699 | agent | 86.00 | Verified | `a79453c03703e9af79160200a549f4af52ef5bb71e435e7b5994cb60aa09d7e4` | 414.00 |

## Browser run 5

| UTC | Operation | XLM | Outcome | Authorization digest | Balance |
| --- | --- | --- | --- | --- | ---: |
| 07:41:11.507 | enroll | — | Completed | — | 500.00 |
| 07:41:11.728 | unlock | — | Refused (403) | — | 500.00 |
| 07:41:14.251 | unlock | — | Verified | `7ee23762ab2ef7f0568e58d875ea568fc93f56f549fa2f35aa027c206816d78d` | 500.00 |
| 07:41:15.112 | sign | 25.00 | Verified | `31e6a518fef8ca39cc13a47a66427ac5171b2cd2772bf9931c7765e462055066` | 475.00 |
| 07:41:16.174 | restore | — | Completed | — | 475.00 |
| 07:41:16.320 | unlock | — | Verified | `9731275a21c08c17b98388002e9e1055f65a931f65237be705b68bc48fefc5ea` | 475.00 |
| 07:41:16.905 | register | — | Completed | — | 475.00 |
| 07:41:16.999 | sign | 120.00 | Refused (403) | — | 475.00 |
| 07:41:17.663 | sign | 120.00 | Verified | `550982a0cf7ae06442f2faff4d1e712fb8d2eb7e594b3bc2d461dd4b69821041` | 355.00 |
| 07:41:18.717 | reissue | — | Verified | `3944eb170b2db29e53f9fe1c379630c3769cbf868e4150623f031ce95280c202` | 355.00 |
| 07:41:19.787 | enroll | — | Completed | — | 500.00 |
| 07:41:20.166 | unlock | — | Verified | `8111fbc0ef2a757f4f02263c7d511d1583155b7cb084b6d59f499a8e20845b4e` | 500.00 |
| 07:41:20.548 | agent | 86.00 | Verified | `d170740cd4c089a0911ee8e90437b023e6c803d7ec18d8fec39884621b76469d` | 414.00 |
| 07:41:21.025 | lock | — | Completed | — | 414.00 |

## Browser run 6 · Four-file import

The [importer](RECORDINGS.md#use-two-of-your-own-visits) read four 160 Hz CSVs built from the same public EEG as run 5. Each file contained 120 seconds of eyes-open or eyes-closed data. Two example dates identified the visits. Chrome enrolled the first day, unlocked with **Reading 1** and signed 7.25 XLM to Ada with **Reading 2**. The engine closed the signing window. After reload, the Console showed **3/3 Signed** and **Vault locked**. Activity listed one debit. The downloaded receipt verified against the signer saved at enrollment and referenced the unlock digest below.

| UTC | Operation | XLM | Outcome | Authorization digest | Balance |
| --- | --- | --- | --- | --- | ---: |
| 07:44:08.410 | enroll | — | Completed | — | 500.00 |
| 07:44:10.503 | unlock | — | Verified | `4b435ff959ed1f5de8ddca3eac5d39510e4ed95a62231dabf40aaf0e9ad7619f` | 500.00 |
| 07:44:11.354 | sign | 7.25 | Verified | `f04bee0333d2d52456759ce6f6afb8a5289e888da131da3c45fe101041329544` | 492.75 |

## API and concurrency tests

The [private recording import](RECORDINGS.md#private-route-test-journal) exercises one 7.25 XLM authorization. [Local authorization tests](../services/neuro/tests/test_replay_vault.py) repeat the following isolated transfers per suite run with synthetic embeddings. Each case has a temporary Markdown journal.

| Case | Local XLM activity |
| --- | --- |
| Digest, revision and reading reuse | Ada 25 verified. Duplicate revision and repeated minute refused. A new instruction for 25 verified on a different minute. |
| Recording mismatch | Ada 25 refused. A second 25 request while locked also failed. |
| Expiry and allowance | Ada 25 expired during signing. Ada 200 verified at 90 seconds. Another 0.0000001 exceeded the daily cap. |
| Agent | A changed 85 order failed. Northwind Air 86 verified once. Duplicate order refused. |
| Restart | Ada 25 verified. Restart preserved the receipt and 475 balance. |
| Concurrent tabs | Two submissions for the same 25 instruction. Only one signature and debit. |

## Guided setup and wallet regression

These 17 December 2026 sessions exercised public recordings in Chrome. Repeated unlocks have separate challenges. Only the third setup proceeded to the testnet reviews. Its [five ledger transactions](TRANSACTIONS.md#browser-payment-with-cross-day-eeg) used the same signer as the restored vault. All other rows below were local.

| Time (UTC) | Run | Operation | XLM | Outcome | Authorization digest | Balance |
| --- | --- | --- | --- | --- | --- | ---: |
| 08:14:15.073 | Setup · first review | enroll | — | Completed | — | 500.00 |
| 08:14:15.411 | Setup · first review | restore | — | Completed | — | 500.00 |
| 08:14:16.663 | Setup · first review | unlock | — | Verified | `4cc3d48e96e01e9a854f530c1fcec97715fe54a5854f30946fea09e0e648b42d` | 500.00 |
| 08:15:32.050 | Setup · dry run | enroll | — | Completed | — | 500.00 |
| 08:15:32.623 | Setup · dry run | restore | — | Completed | — | 500.00 |
| 08:15:33.928 | Setup · dry run | unlock | — | Verified | `db9294ca8f510f221852d1e15ea4d0a9584924ffa1169830d8dc12c32e6ee958` | 500.00 |
| 08:21:09.697 | Setup · testnet | enroll | — | Completed | — | 500.00 |
| 08:21:09.997 | Setup · testnet | restore | — | Completed | — | 500.00 |
| 08:21:14.631 | Setup · testnet | unlock | — | Verified | `9a0fb8097a0fb86574237409244351e6fabf5b623229123e5da3eb67f5bb8a99` | 500.00 |
| 08:24:33.917 | Local wallet | enroll | — | Completed | — | 500.00 |
| 08:24:34.239 | Local wallet | unlock | — | Refused (403) | — | 500.00 |
| 08:24:35.542 | Local wallet | unlock | — | Verified | `40a8b080cf0084ed8cdc5d20fb4aae4d85f014a605a790db6e4775e3c78f1144` | 500.00 |
| 08:24:36.112 | Local wallet | sign | 25.00 | Verified | `d4fa68be19e2cd8f596aabbc51be53ff2d4406f974363c57d6f7b1a95a3a41fc` | 475.00 |
| 08:24:36.652 | Local wallet | restore | — | Completed | — | 475.00 |
| 08:24:36.754 | Local wallet | unlock | — | Verified | `6596210439f75ce53c51e4ae42b43db4bee62d181aaf5945ba58bf7a9f8f05d9` | 475.00 |
| 08:24:37.114 | Local wallet | register | — | Completed | — | 475.00 |
| 08:24:37.162 | Local wallet | sign | 120.00 | Refused (403) | — | 475.00 |
| 08:24:37.530 | Local wallet | sign | 120.00 | Verified | `8bb5e51d68f7dfdf5fe64f2485e7a4b925f6e16db3478f94a530cc88d037e603` | 355.00 |
| 08:24:38.220 | Local wallet | reissue | — | Verified | `f62800c75ae8b0454229233845a7ba5401258a80bb2c1a5898160d88cb4e25e6` | 355.00 |
| 08:24:39.115 | Local wallet | enroll | — | Completed | — | 500.00 |
| 08:24:39.354 | Local wallet | unlock | — | Verified | `b5364bda70a0d33bb39c7d83c6f697cc7dbebbad3dc6d102611ea59665c49fcc` | 500.00 |
| 08:24:39.587 | Local wallet | agent | 86.00 | Verified | `6830ea90edac4bccf4fd2db13cb9de23c53bcdba5725a9324d9dd0a4940b901f` | 414.00 |
| 08:24:39.854 | Local wallet | lock | — | Completed | — | 414.00 |
| 08:28:09.750 | Setup · relock | enroll | — | Completed | — | 500.00 |
| 08:28:10.355 | Setup · relock | restore | — | Completed | — | 500.00 |
| 08:28:15.332 | Setup · relock | unlock | — | Verified | `6ee0ef78f28bbe31d2017a84d3b6ab1d10c037e2387de747209b7e36c970f532` | 500.00 |
| 08:28:18.494 | Setup · relock | lock | — | Completed | — | 500.00 |
| 08:28:20.098 | Setup · relock | unlock | — | Verified | `32c77c7493891788318d321956f589a86c06e3beae4e26633c5b9a5c0be3c440` | 500.00 |

The [offline review tests](../services/neuro/tests/test_replay_vault.py) reconstruct the heartbeat and a one-XLM return locally. A changed digest, wrong account, stale revision, reused reading, duplicate review, expired unlock or changed amount stops the corresponding check. These tests issue no RPC requests or ledger submissions.

## Weighted replay and cap imports

These browser runs used the updated public profile on 17 December 2026. The wrong-person unlock and the missing passkey left balances unchanged. All amounts are local simulations. The [import journal](IMPORTED_TRIAL.md) records 24 additional public lab-cap sessions including every refusal.

| Time (UTC) | Run | Operation | XLM | Outcome | Authorization digest | Balance |
| --- | --- | --- | --- | --- | --- | ---: |
| 09:24:18.950 | Weighted · wallet | enroll | — | Completed | — | 500.00 |
| 09:24:19.441 | Weighted · wallet | unlock | — | Refused (403) | — | 500.00 |
| 09:24:30.675 | Weighted · wallet | unlock | — | Verified | `2dfa91f853e24a4ee22415299882699a92f1d0e609ddb2cd9eeac9a1b9ae288e` | 500.00 |
| 09:24:32.025 | Weighted · wallet | sign | 25.00 | Verified | `5b0f626de07dcb624a19edc847467eefc4710a1becb7631de9f616564ce7a1f9` | 475.00 |
| 09:24:33.528 | Weighted · wallet | restore | — | Completed | — | 475.00 |
| 09:24:33.870 | Weighted · wallet | unlock | — | Verified | `6b52258bbb3ea90018a9481f5deec42c3c3db3a1377159a4664f61db2b649862` | 475.00 |
| 09:24:34.711 | Weighted · wallet | register | — | Completed | — | 475.00 |
| 09:24:34.776 | Weighted · wallet | sign | 120.00 | Refused (403) | — | 475.00 |
| 09:24:35.742 | Weighted · wallet | sign | 120.00 | Verified | `aa5972e926fcffccde6371efbcdf69c8e775e0ed5d1249a3b5dd758e334e163d` | 355.00 |
| 09:24:39.635 | Weighted · wallet | reissue | — | Verified | `898d28c135cf48b174ced42e7c8d23c6fa28f6669a67d5b8e2f522e0ea74646d` | 355.00 |
| 09:24:43.213 | Weighted · wallet | enroll | — | Completed | — | 500.00 |
| 09:24:43.748 | Weighted · wallet | unlock | — | Verified | `074ed0a5a069367d4d3fa295ed1cac388a3c7bfdc948d7520cc20c95a3df7040` | 500.00 |
| 09:24:44.267 | Weighted · wallet | agent | 86.00 | Verified | `c64a0256eae4d2e031ca9274094834170ec02e2604a9bcbbe1c3a18ba551c935` | 414.00 |
| 09:24:45.256 | Weighted · wallet | lock | — | Completed | — | 414.00 |
| 09:25:20.093 | Weighted · setup | enroll | — | Completed | — | 500.00 |
| 09:25:20.701 | Weighted · setup | restore | — | Completed | — | 500.00 |
| 09:25:23.664 | Weighted · setup | unlock | — | Verified | `98d254e36a9f1000482c1ed1e4913f71a77a3f4e1449bec9a55ab057852f0c4f` | 500.00 |
| 09:25:25.826 | Weighted · setup | lock | — | Completed | — | 500.00 |
| 09:25:27.299 | Weighted · setup | unlock | — | Verified | `91a438d2927e95688d7a5b32cad6ace1bcb445ecfa70c9ce78dd9d5a47fb2d2b` | 500.00 |

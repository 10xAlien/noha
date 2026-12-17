# Muse v4.2 · Local authorizations on 17 December 2026

The [browser tests](../tests/muse.spec.ts) used eight isolated Chrome sessions on loopback. Each started with a simulated 500 XLM. The engine used a fresh local signer for each enrollment. Testnet was disabled throughout. No account was funded, no fee was paid and no Stellar transaction was submitted. The digest column records the local authorization challenge. Times are UTC.

Each session enrolled on Visit 2, rejected an unlock attempt by a different wearer, then used recording A to unlock and recording B to approve 25 simulated XLM to Ada. In the three sessions covering both return dates, Noha restored the encrypted vault before Visit 5 and verified a second payment of 2 simulated XLM to Ada. Those sessions also denied an 86 XLM agent payment, created and revoked a 72.50 XLM request, and exported, erased and imported the disposable test vault before a fresh unlock. Denials and requests did not move funds.

The 11 verified local payment instructions total **206 simulated XLM** across independent balances. The browser downloaded and verified every payment receipt. The [model trials](../ml/MUSE_V4_2.md) use random signature challenges without payment instructions. Unit tests use disposable in-memory fixtures. Earlier [testnet records](TRANSACTIONS.md) are separate.

To reproduce a two-date session, run `NOHA_MUSE_V4=1 NOHA_TEST_WEARER=5 make test-muse`. For a single date use `NOHA_MUSE_V4=1 NOHA_TEST_WEARER=12 NOHA_TEST_VISIT=5 make test-muse`. Use an available `NOHA_INSTANCE` when other previews are running.

## Participant 2 · Visits 4 and 5

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:23:38.374+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:23:39.153+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:23:41.557+00:00 | unlock | — | Verified | f15c05a7a99bafac3d15ff825327a017c1db239362bb3b65364c90b5201bca88 |
| 2026-12-17T16:23:43.464+00:00 | sign | 25.00 | Verified | d6e56905513b47dceed4d3b0e4490b1729f3685567cee289761d90984cf3e8ac |
| 2026-12-17T16:23:44.206+00:00 | restore | — | Completed | — |
| 2026-12-17T16:23:44.927+00:00 | unlock | — | Verified | 4ac62aae2ad9d2b55a0f35f5ae67c8f1a93aa918b8864a2c1deb7efa42bc9f25 |
| 2026-12-17T16:23:45.991+00:00 | sign | 2.00 | Verified | 2d469aac8455a8bb5a899192be982bc0d5923e2a1cac1de41011081f4ed71686 |
| 2026-12-17T16:23:47.076+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T16:23:47.191+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T16:23:47.291+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T16:23:47.524+00:00 | export | — | Completed | — |
| 2026-12-17T16:23:47.723+00:00 | erase | — | Completed | — |
| 2026-12-17T16:23:48.246+00:00 | import | — | Completed | — |
| 2026-12-17T16:23:49.175+00:00 | unlock | — | Verified | 8e540c6d5030b8af8a3f0eb5a62a7ef7bb3b3ee764842b3b0aec67a3992b2cb7 |
| 2026-12-17T16:23:49.656+00:00 | lock | — | Completed | — |

## Participant 3 · Visit 4

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:22:10.204+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:22:11.323+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:22:16.913+00:00 | unlock | — | Verified | 7fe0c2668041be04fb9ef5d065e0fe73769fc9ee834cbfba988578f747e69538 |
| 2026-12-17T16:22:24.710+00:00 | sign | 25.00 | Verified | 305b18ccf6d8be3432a4c0b18fe66d109c6898010b6fbb8a5c6f9a72dc821b96 |

## Participant 4 · Visit 5

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:22:36.998+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:22:37.916+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:22:42.328+00:00 | unlock | — | Verified | 6ba6e477bdede4c4b4cf91eb319bb91e7ef77f3617772de3b76ff9b27c4a8234 |
| 2026-12-17T16:22:44.387+00:00 | sign | 25.00 | Verified | 65ea255cf62a4796aa7f885ff96e6846274f91840bbaab982b8e171406662a95 |

## Participant 5 · Visits 4 and 5

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:19:52.846+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:19:55.587+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:20:04.229+00:00 | unlock | — | Verified | 90b94ca25953e133bff6a853639d2e51d2540f8be8dd4619546beeee65e607a7 |
| 2026-12-17T16:20:40.804+00:00 | sign | 25.00 | Verified | e8b5bbedcd7c2fcfca2bcf4e2c2e0a82a475ecbd19242ae3ca174b9a03a38687 |
| 2026-12-17T16:20:58.035+00:00 | restore | — | Completed | — |
| 2026-12-17T16:21:00.405+00:00 | unlock | — | Verified | b302b863516bc1097a6091cfdc89e034e1d44ce06c2ae4690de75ccf4a886f41 |
| 2026-12-17T16:21:05.832+00:00 | sign | 2.00 | Verified | bd37a66eca9373f9e64326d638593d397bb0f947ab57db07be3c29c8eb5187f4 |
| 2026-12-17T16:21:13.453+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T16:21:13.911+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T16:21:14.430+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T16:21:15.464+00:00 | export | — | Completed | — |
| 2026-12-17T16:21:16.498+00:00 | erase | — | Completed | — |
| 2026-12-17T16:21:18.197+00:00 | import | — | Completed | — |
| 2026-12-17T16:21:19.226+00:00 | unlock | — | Verified | 3bc187149de341eccd13f86134ce2739307cf64fa7b70a666015482b036807ed |
| 2026-12-17T16:21:20.184+00:00 | lock | — | Completed | — |

## Participant 6 · Visit 4

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:25:39.593+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:25:40.192+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:25:43.272+00:00 | unlock | — | Verified | d50124e75231d5ce13885d46b9760e44ae5929073fc93abe1a7c2b94bd518e76 |
| 2026-12-17T16:25:45.858+00:00 | sign | 25.00 | Verified | a8570e9a2a4efb82fb46ca966fe75736972cc54e11aab56ef503097faba2d740 |

## Participant 7 · Visit 4

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:23:08.882+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:23:09.978+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:23:13.465+00:00 | unlock | — | Verified | d877ddf14d75f0a83957d9a811c4cbe0b9c472b723a9a15c0ce2459a2f2adcac |
| 2026-12-17T16:23:14.911+00:00 | sign | 25.00 | Verified | 9a384751bec5676dd8b4d5eefbb97ea00ca70451e8caa31304d5f96ec97e75a4 |

## Participant 11 · Visits 4 and 5

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:24:19.957+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:24:21.352+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:24:32.554+00:00 | unlock | — | Verified | dd0cd602916f6395cf9ff90413c63839e9e0dcffc724fe8c28da5f10e43f0e83 |
| 2026-12-17T16:25:18.665+00:00 | sign | 25.00 | Verified | f512e6487f5a4534ec75c03c8d30c7718ce8b700f7d3c5f6e00d2915ae20bc63 |
| 2026-12-17T16:25:26.273+00:00 | restore | — | Completed | — |
| 2026-12-17T16:25:27.675+00:00 | unlock | — | Verified | e9a7381da48d3af186621e26788a32528e268cd190f999030f9f479ff3bb8695 |
| 2026-12-17T16:25:29.679+00:00 | sign | 2.00 | Verified | 2d2efa458d263402b9cb2f2fdb304ab3fd1075747fcd3739c8d58603d8ceefd8 |
| 2026-12-17T16:25:31.700+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T16:25:31.897+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T16:25:32.046+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T16:25:32.424+00:00 | export | — | Completed | — |
| 2026-12-17T16:25:32.755+00:00 | erase | — | Completed | — |
| 2026-12-17T16:25:33.790+00:00 | import | — | Completed | — |
| 2026-12-17T16:25:34.746+00:00 | unlock | — | Verified | b5a3c968cfd5d9bc41fe3204dc8c00c93fd278c55c8bb6495bf7ab6da297ed02 |
| 2026-12-17T16:25:34.887+00:00 | lock | — | Completed | — |

## Participant 12 · Visit 5

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:21:23.147+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:21:24.193+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:21:28.745+00:00 | unlock | — | Verified | 3d94bf2aa09a83952eb382b2454bed012f4a7553775738bc969866ce9a37ac1c |
| 2026-12-17T16:21:30.874+00:00 | sign | 25.00 | Verified | bd2d92949a68aac7740c772f7f0b8fac8ca4da8b7c54ecd3a40679fac59e8f7d |

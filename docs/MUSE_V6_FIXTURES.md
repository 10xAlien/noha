# Local fixture journal · 17 December 2026

These automated tests use disposable credentials and simulated ledgers. Two routing tests failed in the first integration run because a launcher test left the offline flag set. The full rerun isolates the environment. The logs preserve refused and interrupted operations as well as verified ones. Times come from each fixture clock. The [browser journal](MUSE_V6_TRANSACTIONS.md) contains the local replay receipts and headset HTTP checks.

## First integration run

| Case | UTC | Operation | XLM | Outcome | Authorization digest |
| ---: | --- | --- | ---: | --- | --- |
| 1 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | c1160d89cfb7c3e7e02ad1342d4653199ab7b2f9861c4aec9d3617bbee2ece09 |
| 1 | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | e42837b0f374375229b75f0fdde2d3d501302ef60a18a944ccbc0c68d17c853e |
| 2 | 2023-11-14T22:13:20.000+00:00 | lock | — | Completed | — |
| 5 | 2026-12-17T17:44:39.608+00:00 | enroll | — | Completed | — |
| 5 | 2026-12-17T17:44:39.616+00:00 | restore | — | Completed | — |
| 5 | 2026-12-17T17:44:39.690+00:00 | unlock | — | Verified | 66ca4856462b8f14bbb6385b06ef07fbd263202080eaeae64b7488468870fc42 |
| 5 | 2026-12-17T17:44:39.693+00:00 | sign | 7.25 | Refused (409) | — |
| 5 | 2026-12-17T17:44:39.766+00:00 | sign | 7.25 | Verified | 6651e3f753cc11bdb7724f9475d9c522f722126184bc001f074826b268784185 |
| 6 | 2026-12-17T17:44:40.940+00:00 | enroll | — | Completed | — |
| 6 | 2026-12-17T17:44:40.949+00:00 | restore | — | Completed | — |
| 6 | 2026-12-17T17:44:41.031+00:00 | unlock | — | Verified | 79dd9fb5c708d749ed820f44307c86417b437d26f6a1e989344022d82763910b |
| 6 | 2026-12-17T17:44:41.034+00:00 | sign | 7.25 | Refused (409) | — |
| 6 | 2026-12-17T17:44:41.113+00:00 | sign | 7.25 | Verified | 876dfaa778e52d6f18d3261747b65fa0d6c8357ea7a119e71fc145cfb0aa1f96 |
| 7 | 2026-12-17T17:44:41.889+00:00 | enroll | — | Completed | — |
| 7 | 2026-12-17T17:44:41.898+00:00 | restore | — | Completed | — |
| 7 | 2026-12-17T17:44:41.971+00:00 | unlock | — | Verified | 7e66f38a21cc606c169d3386dc816c4efbbdcda8dd5447053494d52129b004e5 |
| 7 | 2026-12-17T17:44:41.974+00:00 | sign | 7.25 | Refused (409) | — |
| 7 | 2026-12-17T17:44:42.047+00:00 | sign | 7.25 | Verified | b26a4a24ca1d677a94c17ddc4f5ed2144aaa2500925bd0bcbab171607f2f231a |
| 8 | 2026-12-17T17:44:43.095+00:00 | enroll | — | Completed | — |
| 8 | 2026-12-17T17:44:43.103+00:00 | restore | — | Completed | — |
| 8 | 2026-12-17T17:44:43.182+00:00 | unlock | — | Verified | 12748fc23d67e3cdb136b864e88a227b12b1d8a8fac6212f461fc1cf7cf321fa |
| 8 | 2026-12-17T17:44:43.185+00:00 | sign | 7.25 | Refused (409) | — |
| 8 | 2026-12-17T17:44:43.263+00:00 | sign | 7.25 | Verified | 385f8126b3b24b78b0149a8f2167656b31754a0ed530ee25a3f7862e7c75a08a |
| 9 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | ebca6a344bbfe372fbcadeab46f66f78b7f53b1a3bbb3938f45116fa3f112ceb |
| 9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (429) | — |
| 9 | 2023-11-14T22:13:50.000+00:00 | unlock | — | Verified | f0a6590b1fd4b8c4b1c4d308d331a19489dff68d8f754491c9d94cd16d7e32a2 |
| 10 | 2026-12-17T17:44:33.316+00:00 | enroll | — | Completed | — |
| 10 | 2026-12-17T17:44:33.321+00:00 | unlock | — | Verified | 50216a7b1aa9d597ad27760a63c9b7b663e83575292728873fe629a7c2b70e46 |
| 13 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 13 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | e8b1361cf4184569e3705efff966e2b5425a52ae22c3e331672347153347a177 |
| 13 | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| 13 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | b9a6ca42087d31c202862576fd4eefa2155b8023260a07cfd58b73c9fade0ac9 |
| 13 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 7a33c4642d938d0d6e8cec6537c4c574fb48f519cc1b923df116c942342289d2 |
| 13 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 14 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 14 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | c1fbf6e556c16dd7695db33dca35251d104f120e0684b7e1150caecf362f82f9 |
| 14 | 2023-11-14T22:13:20.000+00:00 | export | — | Completed | — |
| 14 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Completed | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | fa74ccce3ab9bac22a3b159b65e22224ee56edf9deb207c2abdcdc96259b543e |
| 15 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 230aedb239c5f7d4eff81d047a76f8a4fe2efe939ba1a398e3ec87b285866981 |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | fc7ba9ec016b5882099675be2624ede78175b6ca59d782d02ebc18e6a5043bf2 |
| 15 | 2023-11-14T22:13:20.000+00:00 | erase | — | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | erase | — | Completed | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | restore | — | Completed | — |
| 17 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 17 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | bad9a88d59f64606df8388033589764b2c24c6be38d4f4046ec4482fb98fdc3b |
| 17 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 5e7bbc1aeac04a7b558634beb8c5999f295a369ebc979974d66eb3b5bec5c0dd |
| 18 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 5bb106fdf706acde7125cb6610f4506f590db431e4d0bd65bbf0c0642baf956e |
| 19 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 19 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 02ad198adcf478498f121ab82936eb5001f56d7b01d7d732df893cbf73c1deea |
| 19 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 9686ed594ff2aeaa403ca3c1cd6baa08a8c9208eefb138bf1cd8c80bf37bc4a9 |
| 19 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 19 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 19 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 11891f1f127dfe294e3e440de3e041d5d6b62dd0521a260f381b224129e75ea3 |
| 20 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | bc9e559555475c0621c3032d91f1f7b0505907901c76b35677283ff862138cc5 |
| 20 | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| 20 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | dba443080b317a72515caad7a754e294ee992507d35194db59423d4c65f9b0bc |
| 20 | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | 57b35d0acb31f7a3493ff9cb929adf534195d4fb261be9fde8f253c95b4319a4 |
| 20 | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| 20 | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 21 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 21 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Refused (409) | — |
| 21 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 09bff70f6c2ad12f0bb87d654b1e418c454934ba515684b1f269a1aab717fef8 |
| 21 | 2023-11-14T22:14:50.001+00:00 | enroll | — | Refused (409) | — |
| 21 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | 566aa4524e4f4ccccf55cda8dc46db641d1af4425f1564d313447b8e15aad52e |
| 21 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 21 | 2023-11-14T22:16:20.002+00:00 | unlock | — | Verified | 8bffc7986a0a1404eb41a0fc59f1e57213f566716eb1e473756bdce5212fbdd6 |
| 21 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 21 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Completed | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 7b88f1645440e4fcae9ae13a1a1cb9ed6f5266ae8e76c2186a5bea5ab9cc4866 |
| 23 | 2026-12-17T17:44:33.345+00:00 | enroll | — | Completed | — |
| 24 | 2026-12-17T17:44:33.348+00:00 | restore | — | Completed | — |
| 24 | 2026-12-17T17:44:33.349+00:00 | restore | — | Storage or input error | — |
| 25 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 25 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 9ff5c5a0cba381acac1fc1b41771b79efffeb558aafd1b7805e7652272206998 |
| 26 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 26 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | b74df0e3e33d032ce954fcd597932ccf8fc07f5c746f3b336122afdeca830082 |
| 27 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 27 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 2540681e45063d12a1627d49e95369b9996a7a9e6be64e42fb3be1d34d8b95dd |
| 27 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | fb6d266710c9cdc7af27f53c3d88d90fa7c6d44f54a737b0ef941f3ee1616566 |
| 28 | 2026-12-17T17:44:33.353+00:00 | enroll | — | Completed | — |

### Case 3 · Local presence boundary · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Each case forks one post-heartbeat ledger. Only the timestamp changes. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |

### Case 4 · Agent escalation · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. An agent spends under a merchant budget and requests escalation. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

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

### Case 11 · High-value authorization · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |

Local case 1 aborted. Its outcomes are unverified.

### Case 12 · High-value authorization · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Neural | Heartbeat | Accepted | 500 | 0 |
| 1 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 1 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 1 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 1 | Joint | Duplicate transfer | Rejected | 350 | 150 |

## Full suite

| Case | UTC | Operation | XLM | Outcome | Authorization digest |
| ---: | --- | --- | ---: | --- | --- |
| 1 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | e939c2d948927b858987db7ea8225996b286c380e0a7f08ca4aced0ee2c6cce2 |
| 1 | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | a76de59e6f28363d11583405c8c367840282119db61792605f93d584c95b2e7c |
| 2 | 2023-11-14T22:13:20.000+00:00 | lock | — | Completed | — |
| 5 | 2026-12-17T17:51:15.403+00:00 | enroll | — | Completed | — |
| 5 | 2026-12-17T17:51:15.415+00:00 | restore | — | Completed | — |
| 5 | 2026-12-17T17:51:15.520+00:00 | unlock | — | Verified | 02dc442c6a6d644c88f5a7a6d0e2a0382af0d90478662b70b2d9a17755f47d67 |
| 5 | 2026-12-17T17:51:15.524+00:00 | sign | 7.25 | Refused (409) | — |
| 5 | 2026-12-17T17:51:15.775+00:00 | sign | 7.25 | Verified | 71770df40d80fc8db87b3e5ba2a44d8c797aa6c831ed8b903bba71c04d954ebe |
| 6 | 2026-12-17T17:51:17.356+00:00 | enroll | — | Completed | — |
| 6 | 2026-12-17T17:51:17.377+00:00 | restore | — | Completed | — |
| 6 | 2026-12-17T17:51:17.554+00:00 | unlock | — | Verified | 8c856311f54fd787ba2be0c9b9fcda83b06f51a171528efd7e24086204f9fb33 |
| 6 | 2026-12-17T17:51:17.561+00:00 | sign | 7.25 | Refused (409) | — |
| 6 | 2026-12-17T17:51:17.715+00:00 | sign | 7.25 | Verified | 32f4bff02281f53e558c4ee296d6975ebb709dc5ef0f60b5c384787f2ac217a2 |
| 7 | 2026-12-17T17:51:20.764+00:00 | enroll | — | Completed | — |
| 7 | 2026-12-17T17:51:20.807+00:00 | restore | — | Completed | — |
| 7 | 2026-12-17T17:51:21.046+00:00 | unlock | — | Verified | 45cb9f1371e6c6f95df7c8148da0f084f002dcb7c6e7d3c9c090ad794bab47fb |
| 7 | 2026-12-17T17:51:21.057+00:00 | sign | 7.25 | Refused (409) | — |
| 7 | 2026-12-17T17:51:21.350+00:00 | sign | 7.25 | Verified | 9365f6e203f6ba825a0c4e70e33fac4f22e9632eef3502d594f8f117f5c4841a |
| 8 | 2026-12-17T17:51:24.080+00:00 | enroll | — | Completed | — |
| 8 | 2026-12-17T17:51:24.092+00:00 | restore | — | Completed | — |
| 8 | 2026-12-17T17:51:24.216+00:00 | unlock | — | Verified | 3bbe1837d83e2576bb5c009c0e213500604ae906bc2a27eb3b4b1824051f1117 |
| 8 | 2026-12-17T17:51:24.221+00:00 | sign | 7.25 | Refused (409) | — |
| 8 | 2026-12-17T17:51:24.351+00:00 | sign | 7.25 | Verified | c96bcde995d6fa300b89a1ef11b13f6b14ae1b0cab8ba081bcd069edc6a929d4 |
| 9 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | de8b815a4da2e1761c313cb166c1c523e8978b5f8251a8afb299836679e479f7 |
| 9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (429) | — |
| 9 | 2023-11-14T22:13:50.000+00:00 | unlock | — | Verified | 95484d043336fd0714b56d7f90562400bd9c7ffab32c5371b45c7194e8865c8e |
| 10 | 2026-12-17T17:51:06.007+00:00 | enroll | — | Refused (422) | — |
| 10 | 2026-12-17T17:51:06.020+00:00 | enroll | — | Refused (422) | — |
| 10 | 2026-12-17T17:51:06.033+00:00 | enroll | — | Refused (422) | — |
| 10 | 2026-12-17T17:51:06.122+00:00 | enroll | — | Completed | — |
| 10 | 2026-12-17T17:51:06.132+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:51:06.138+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:51:06.146+00:00 | reissue | — | Refused (422) | — |
| 10 | 2026-12-17T17:51:06.160+00:00 | unlock | — | Verified | a036c8d9fffd63a203dc387ce00e7ea2ab811d6c7bdba85b08a530c3f75496d8 |
| 10 | 2026-12-17T17:51:06.168+00:00 | sign | 1.50 | Refused (409) | — |
| 10 | 2026-12-17T17:51:06.177+00:00 | sign | 1.50 | Refused (422) | — |
| 10 | 2026-12-17T17:51:06.188+00:00 | sign | 1.50 | Verified | e5870066cfb57cd2c0480e41847f10e211022023691ed91a2e27382d137779ec |
| 10 | 2026-12-17T17:51:06.203+00:00 | enroll | — | Refused (409) | — |
| 10 | 2026-12-17T17:51:06.220+00:00 | unlock | — | Verified | 3c52af2e40396848376f5e41ac8c52f8468f16ede9ed347f91e7e343e8b1546e |
| 10 | 2026-12-17T17:51:06.233+00:00 | enroll | — | Completed | — |
| 10 | 2026-12-17T17:51:06.244+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:51:06.250+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:51:06.285+00:00 | unlock | — | Refused (403) | — |
| 10 | 2026-12-17T17:51:06.296+00:00 | unlock | — | Verified | dab39d8c96fd90fc3c1a0a0cd6a338061229bf1232890c2260958dc3db9b056a |
| 10 | 2026-12-17T17:51:06.306+00:00 | sign | 1.50 | Verified | 7122dc85741007ac0d57b6869971bcacf3d6988cfc91be50e28e2647d39eb053 |
| 10 | 2026-12-17T17:51:06.314+00:00 | sign | 1.50 | Refused (409) | — |
| 10 | 2026-12-17T17:51:06.325+00:00 | restore | — | Completed | — |
| 10 | 2026-12-17T17:51:06.340+00:00 | reissue | — | Verified | 8339abf71c1e301ea98356069a613a62a67f4645e6d6c3bc41c6aa8d7e27c6ee |
| 10 | 2026-12-17T17:51:06.351+00:00 | unlock | — | Verified | f438b1fde094f38ae9d7af102748198fac045f01e2e6f4f845df29000e31f6e2 |
| 10 | 2026-12-17T17:51:06.383+00:00 | sign | 1.50 | Refused (403) | — |
| 11 | 2026-12-17T17:51:06.483+00:00 | enroll | — | Completed | — |
| 11 | 2026-12-17T17:51:06.489+00:00 | unlock | — | Verified | b8bed40d232a47b2f30bef4fdbd9ece6733513f8fc44f3252dded34c6b5d504b |
| 14 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 14 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 29220fcefea63393bc13880f656f776e5cd5319b507160e1382ceb97663a2356 |
| 14 | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| 14 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | 9bf7c2b7984616d5ae15473f353c65be2878ffe3f32fe26c13d35bb76b649c8b |
| 14 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 782eadb394b44940c098457c550dca5af57f21659b5442cc5ed6801914a0228b |
| 14 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | a3b65082a574244f6cfd52ba123a8cbc076c1bf3e94cf2f1f12fb6b78a4494a4 |
| 15 | 2023-11-14T22:13:20.000+00:00 | export | — | Completed | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (409) | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | import | — | Completed | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | d810aa6dd6247c12eabd4f33b09f9d52393c8cde94953f67c1f221fa8c885bf3 |
| 16 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 399afb5cb8be18da943722150dff6ac303090b477f30fee476bf325dedb375cc |
| 16 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | d8d479c4fab035d54b28b1e51116f053a6489a41022afea7ab117d0cf78e55ec |
| 16 | 2023-11-14T22:13:20.000+00:00 | erase | — | Refused (409) | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | erase | — | Completed | — |
| 17 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 3c70010906eb2432c94b6d2bb151bf75949156f605bf37c4710f11d8fa4ee110 |
| 18 | 2023-11-14T22:13:20.000+00:00 | restore | — | Completed | — |
| 19 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 19 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 40bc976e5948071d0a8181db521c3c943e08d8b620911d0915627c93a0956ea8 |
| 19 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 7f7fc81fcf30d6c94d4076de497c7e3d64e0f4974c5f601a0d1d82b8eddb967a |
| 20 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 144580f7144a5a8f46d2951fc8f022f341c2adedbf88dbb31fe63cb09b7099b5 |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 39edd66eace479b744ad2fab4b2dfcc20047f6dbc88ebf1b1933c534d7c3fe55 |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 1d28394efda661c8147bd8436c81b02223a799a5f2fbdfb923b653b82a3264d8 |
| 21 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 21 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | eb71c8dde22646e118b47b28fcfb19cc9eaddff1c6a5494fe592bc841f6bcd09 |
| 21 | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| 21 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | 5de9c09ddd02a31b993fe672b809e03a8fabbee8f74963441f11bd0ad35fdc0f |
| 21 | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | 6b17d494856c479e49a05afa2208719fd441ab67a77abe72f6e2d9055111220e |
| 21 | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| 21 | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | f846a0eeac1bc926e6b89e2642d176367992c74f2b24359603ce213f054dfb43 |
| 22 | 2023-11-14T22:14:50.001+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | 1c3f4f1c323f715f665a6c7092502c5557d8a9e649352c10c60e7170dd973118 |
| 22 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:16:20.002+00:00 | unlock | — | Verified | b77d360df98ad21e2715c3a23bb9f3f63ddb45ca1538f39fcdcb0ed13cbfe852 |
| 22 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Completed | — |
| 23 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 23 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | f2119db2248325c65bae850943cf65301cc964c79814698c14c0bad1b025d872 |
| 24 | 2026-12-17T17:51:06.528+00:00 | enroll | — | Completed | — |
| 25 | 2026-12-17T17:51:06.530+00:00 | restore | — | Completed | — |
| 25 | 2026-12-17T17:51:06.531+00:00 | restore | — | Storage or input error | — |
| 26 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 26 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | d92d75c81b382e71915f6899499be881138059822b0e0879d6852b8e28ed44bf |
| 27 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 27 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 31be787c92517d9e88169d102b748e3886e536f9881a48b1fec43cfe3ee827fe |
| 28 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 28 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | c97f74bceb89abaf45d693f0c19977abc56999b56125b63aa9f085607ef3e20a |
| 28 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 19c7cd590f28be567aeec7ea48b4a97d086b582ef65461632c3b294c99b976e2 |
| 29 | 2026-12-17T17:51:06.537+00:00 | enroll | — | Completed | — |

### Case 3 · Local presence boundary · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Each case forks one post-heartbeat ledger. Only the timestamp changes. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |

### Case 4 · Agent escalation · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. An agent spends under a merchant budget and requests escalation. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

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

### Case 12 · High-value authorization · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |

Local case 1 aborted. Its outcomes are unverified.

### Case 13 · High-value authorization · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Neural | Heartbeat | Accepted | 500 | 0 |
| 1 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 1 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 1 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 1 | Joint | Duplicate transfer | Rejected | 350 | 150 |

## Release check

| Case | UTC | Operation | XLM | Outcome | Authorization digest |
| ---: | --- | --- | ---: | --- | --- |
| 1 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | a2d90d4d72c2344f38af00ba28c8ccb3f3aa2ece6e7344e04bd052549a2b3205 |
| 1 | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 619a7cfc904e8036895bf69f57c8fc37a3bcece380af9839242d4a83bc261029 |
| 2 | 2023-11-14T22:13:20.000+00:00 | lock | — | Completed | — |
| 5 | 2026-12-17T17:57:36.394+00:00 | enroll | — | Completed | — |
| 5 | 2026-12-17T17:57:36.405+00:00 | restore | — | Completed | — |
| 5 | 2026-12-17T17:57:36.487+00:00 | unlock | — | Verified | e4190519da44bb4556b07dc2ae8db5a6651d3067803c415f5fab47e41f1b04e0 |
| 5 | 2026-12-17T17:57:36.491+00:00 | sign | 7.25 | Refused (409) | — |
| 5 | 2026-12-17T17:57:36.689+00:00 | sign | 7.25 | Verified | 7b3f68fc275402247d359d576dd3d09c8d67309b0f17663feb4da8d4cc39bd92 |
| 6 | 2026-12-17T17:57:37.825+00:00 | enroll | — | Completed | — |
| 6 | 2026-12-17T17:57:37.835+00:00 | restore | — | Completed | — |
| 6 | 2026-12-17T17:57:37.925+00:00 | unlock | — | Verified | 58bbfef0340115014191e1572f521211451da2a425d767dd288f4b6c3cae0ffa |
| 6 | 2026-12-17T17:57:37.929+00:00 | sign | 7.25 | Refused (409) | — |
| 6 | 2026-12-17T17:57:38.019+00:00 | sign | 7.25 | Verified | f5920aa8bbe35eae4eff2be322a564936c6daaa40e80742f9679bd0aae518135 |
| 7 | 2026-12-17T17:57:38.834+00:00 | enroll | — | Completed | — |
| 7 | 2026-12-17T17:57:38.842+00:00 | restore | — | Completed | — |
| 7 | 2026-12-17T17:57:38.918+00:00 | unlock | — | Verified | afdace022be0120fc4e8e9d459cf9ece5c680ef7b4f5ca07cc505a1ea88de847 |
| 7 | 2026-12-17T17:57:38.921+00:00 | sign | 7.25 | Refused (409) | — |
| 7 | 2026-12-17T17:57:38.995+00:00 | sign | 7.25 | Verified | 68b6f942c4dc65e2bf1ee8720600afe95e6f579d9020f8a1ca50a3e0f86b505d |
| 8 | 2026-12-17T17:57:40.019+00:00 | enroll | — | Completed | — |
| 8 | 2026-12-17T17:57:40.027+00:00 | restore | — | Completed | — |
| 8 | 2026-12-17T17:57:40.106+00:00 | unlock | — | Verified | d1ce8384bc9383b7791758860352ce2a2576c56915b581248fd8ea399d928e57 |
| 8 | 2026-12-17T17:57:40.109+00:00 | sign | 7.25 | Refused (409) | — |
| 8 | 2026-12-17T17:57:40.186+00:00 | sign | 7.25 | Verified | d04ab3da657ce866ecd93a5dbe11cc1a2798778d67c5ee411a81c0b62184ad18 |
| 9 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | ad583779cb6fe20651818585178fdacdf8ae1b2d60fa84fbc78f495e57299beb |
| 9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (429) | — |
| 9 | 2023-11-14T22:13:50.000+00:00 | unlock | — | Verified | a5ee94248c6641a4d4ac024a081c0c0c9299703efa2d296c849a87e28c5905cc |
| 10 | 2026-12-17T17:57:30.500+00:00 | enroll | — | Refused (422) | — |
| 10 | 2026-12-17T17:57:30.508+00:00 | enroll | — | Refused (422) | — |
| 10 | 2026-12-17T17:57:30.517+00:00 | enroll | — | Refused (422) | — |
| 10 | 2026-12-17T17:57:30.569+00:00 | enroll | — | Completed | — |
| 10 | 2026-12-17T17:57:30.575+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:57:30.583+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:57:30.588+00:00 | reissue | — | Refused (422) | — |
| 10 | 2026-12-17T17:57:30.596+00:00 | unlock | — | Verified | 8b3e460038706a8769e2f9da05d58614b44169058ba68dc204ad3622251dd9f3 |
| 10 | 2026-12-17T17:57:30.602+00:00 | sign | 1.50 | Refused (409) | — |
| 10 | 2026-12-17T17:57:30.606+00:00 | sign | 1.50 | Refused (422) | — |
| 10 | 2026-12-17T17:57:30.613+00:00 | sign | 1.50 | Verified | 7aa8fabca1ecb68d71eb62cddf5c290b39bb800e830b0a3a740f93da5e3d1282 |
| 10 | 2026-12-17T17:57:30.622+00:00 | enroll | — | Refused (409) | — |
| 10 | 2026-12-17T17:57:30.634+00:00 | unlock | — | Verified | 37711defd32fe4d0107190cfe87c72cd4d14036557ced60f1a76ee685f88fe61 |
| 10 | 2026-12-17T17:57:30.641+00:00 | enroll | — | Completed | — |
| 10 | 2026-12-17T17:57:30.648+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:57:30.652+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:57:30.671+00:00 | unlock | — | Refused (403) | — |
| 10 | 2026-12-17T17:57:30.679+00:00 | unlock | — | Verified | 63b136fdf1c74bcad19fa107bcd303a6a301fea6b53734cd12b670895b5a27ed |
| 10 | 2026-12-17T17:57:30.687+00:00 | sign | 1.50 | Verified | 4b75f48cc6f667d921c3dab2919b6fb8fed361e2ac19b37df9b45668cd4dea7d |
| 10 | 2026-12-17T17:57:30.693+00:00 | sign | 1.50 | Refused (409) | — |
| 10 | 2026-12-17T17:57:30.699+00:00 | restore | — | Completed | — |
| 10 | 2026-12-17T17:57:30.709+00:00 | reissue | — | Verified | 30e719ee11122f5743b74ae15b57ba359c942e47517c5c95db8863b0b51a4b1a |
| 10 | 2026-12-17T17:57:30.717+00:00 | unlock | — | Verified | d0467839e808eb2d215ff7e83b03bbc172a543e370092e5dfd888991460cfd1d |
| 10 | 2026-12-17T17:57:30.737+00:00 | sign | 1.50 | Refused (403) | — |
| 11 | 2026-12-17T17:57:30.776+00:00 | enroll | — | Completed | — |
| 11 | 2026-12-17T17:57:30.780+00:00 | unlock | — | Verified | 880945906b1b6054847e7da28e7fc3ebaecbec4ba85c77b776e84bde83f28981 |
| 14 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 14 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 5954fb1f2c37e3eec861c2f179c3f9d5da3dbe671d133110a5a33a3dea5ce012 |
| 14 | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| 14 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | 53fde159c4c0926aeecbc3d5f1b4c19759e4e15f6eb56f58849e2034d171a18d |
| 14 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 21be84138af9f84e1faec5eeef5350eee2eb02f8eaa3cee510d9b69d69dc46f5 |
| 14 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Completed | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 3d175515d7eafe575cacba80ceca20e4fd9c8d7c69ffdba4a95efdd7ebe4251c |
| 15 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | cc03986b247f8489945638d9e8c7a70b41bdde3db9d92cb0c374a3890df8234f |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | b295fb613c37a3ca0a81b2b92a9ed6453894efe9e543110ff6eaa1819a157d42 |
| 15 | 2023-11-14T22:13:20.000+00:00 | erase | — | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | erase | — | Completed | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 7019bc5325905ced25bc28ed424ebe76f558e85b87298a7a19260bcc1d2535b1 |
| 16 | 2023-11-14T22:13:20.000+00:00 | export | — | Completed | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (409) | — |
| 17 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 700b10ec30434e6426cffe525d8ce5e6d8a445c66af0d9b55b2934f566d74948 |
| 18 | 2023-11-14T22:13:20.000+00:00 | restore | — | Completed | — |
| 19 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 19 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | f634ddfb5c47965adcfc45945dc4ba6c8c5c1352950b18997b38e744da36728b |
| 19 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | bac11bf3ec1a0e1729efa9f102981229b7a0e64b2ac271c11c51bea9786f8b7f |
| 20 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 2009754d3aa8ca45706f776175df77b13641ca2375de944ad0b70b74ba037d4e |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 567d3758c83ab009140d800a65c7577167440acaeaf34ce4ec2bf91869570ff5 |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 840e36be6b89a3bb152bde4cc3fc9917d4114e3b3f1bb1d6c72e9dff4bd38cf8 |
| 21 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 21 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 4bd80f1a89c6194ceb3da7e53dfa46fec063bebe0d805a59edd48c15cd696d2d |
| 21 | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| 21 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | c7a924d3b8c4fd58e7cefed9be529549b3c35dcb126a77b9642991f949faf358 |
| 21 | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | 951a45f26f063b6213e9c4945eb41d8163b444ee9ce1cf87e5dfb4dbf0b7e61e |
| 21 | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| 21 | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 7c67c62c46c950a7bbb67572155634abfabd4062cba4298128cb5ab9ae8489e2 |
| 22 | 2023-11-14T22:14:50.001+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | c24e15193fa43a28b6b37a0a8127fd8dbe6d85884dc13c1081f5f3b6d83d356b |
| 22 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:16:20.002+00:00 | unlock | — | Verified | 04873051e73758eaa8813f502b5341770e1c826cecc45a78433f8d1de9232769 |
| 22 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Completed | — |
| 23 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 23 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | e7ba5501fb689f7f1d802b98e844825129d243a8855f41b05d68edc5b7f3fd94 |
| 24 | 2026-12-17T17:57:30.799+00:00 | restore | — | Completed | — |
| 24 | 2026-12-17T17:57:30.800+00:00 | restore | — | Storage or input error | — |
| 25 | 2026-12-17T17:57:30.798+00:00 | enroll | — | Completed | — |
| 26 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 26 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | d87dfb804a05ba089a7967814c0c0aeb4124a9cb372e094ae393c47703c9e2e5 |
| 27 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 27 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 935ce2f05f9b4b7018d79dd514c34d6426a44fc9be40a817d98a88b98d3ad315 |
| 28 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 28 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | edcc10c8afe35dc2be956ee6651c22d7c5036770c0e5d58f27c8643d96f92f04 |
| 28 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 3e2833da4f94309217eb51a60061de6ca47c4edab216dd69170e487818cbcc4c |
| 29 | 2026-12-17T17:57:30.804+00:00 | enroll | — | Completed | — |

### Case 3 · Local presence boundary · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Each case forks one post-heartbeat ledger. Only the timestamp changes. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Shared | Authorized heartbeat | Accepted | 500 | 0 |
| 1 | 90 s | Transfer 10 | Accepted | 490 | 10 |
| 1 | 90 s | Repeat transfer nonce | Rejected | 490 | 10 |
| 1 | 90 s | Report expiry | False | 490 | 10 |
| 1 | 91 s | Identical transfer 10 | Rejected | 500 | 0 |
| 1 | 91 s | Report expiry | True | 500 | 0 |

### Case 4 · Agent escalation · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. An agent spends under a merchant budget and requests escalation. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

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

### Case 12 · High-value authorization · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | Setup | Mock issuer funds 500 | Funded | 500 | 0 |
| 1 | Neural | Heartbeat | Accepted | 500 | 0 |
| 1 | Neural | Missing passkey, 150 | Rejected | 500 | 0 |
| 1 | WebAuthn | Missing neural proof, 150 | Rejected | 500 | 0 |
| 1 | Joint | Neural + virtual passkey, 150 | Accepted | 350 | 150 |
| 1 | Joint | Duplicate transfer | Rejected | 350 | 150 |

### Case 13 · High-value authorization · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |

Local case 1 aborted. Its outcomes are unverified.

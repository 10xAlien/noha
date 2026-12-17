# Local fixture journal · 17 December 2026

The test suite uses disposable credentials and simulated ledgers. The first suite’s private import tests rejected temporary storage inside the checkout. The full run used a private directory outside it. The ledger rows include the deliberately interrupted test case. Timestamps come from each test clock. Counters, digests and amounts are fixture data. The [browser and headset journal](MUSE_V5_TRANSACTIONS.md) covers interactive requests separately.

## Initial suite

| Case | UTC | Operation | XLM | Outcome | Authorization digest |
| ---: | --- | --- | ---: | --- | --- |
| 1 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | b1946c41cf9821f2a2d9295c48a947ffa5f6cd702c2cd077048445d26f6289f8 |
| 1 | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 136bf4fe4434d4d1c1ce5694279ae01006dfdadd5610d80a01ac84e81301292e |
| 2 | 2023-11-14T22:13:20.000+00:00 | lock | — | Completed | — |
| 5 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 5 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 0daff9aeec630d3e08de98ba35c587d3a7632194e5bfdea9c6d66bc5b36071d1 |
| 5 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 5 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 5 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 5 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 5 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (429) | — |
| 5 | 2023-11-14T22:13:50.000+00:00 | unlock | — | Verified | 907e83a8dc891735d45b0174641994bc646f2179fbf12699c687928cd9b89727 |
| 6 | 2026-12-17T17:10:17.323+00:00 | enroll | — | Refused (422) | — |
| 6 | 2026-12-17T17:10:17.338+00:00 | enroll | — | Refused (422) | — |
| 6 | 2026-12-17T17:10:17.351+00:00 | enroll | — | Refused (422) | — |
| 6 | 2026-12-17T17:10:17.740+00:00 | enroll | — | Completed | — |
| 6 | 2026-12-17T17:10:17.822+00:00 | unlock | — | Refused (422) | — |
| 6 | 2026-12-17T17:10:17.852+00:00 | unlock | — | Refused (422) | — |
| 6 | 2026-12-17T17:10:17.861+00:00 | reissue | — | Refused (422) | — |
| 6 | 2026-12-17T17:10:17.880+00:00 | unlock | — | Verified | a8564794290cba92d468c7e6091d35a7a2c9580885d4f025c9990adf5c1050d6 |
| 6 | 2026-12-17T17:10:17.899+00:00 | sign | 1.50 | Refused (409) | — |
| 6 | 2026-12-17T17:10:17.926+00:00 | sign | 1.50 | Refused (422) | — |
| 6 | 2026-12-17T17:10:17.940+00:00 | sign | 1.50 | Verified | afc9bf5776677294793392b81f966aff40a26b4fe605193707ad41a89fc6883b |
| 6 | 2026-12-17T17:10:17.960+00:00 | enroll | — | Refused (409) | — |
| 6 | 2026-12-17T17:10:17.982+00:00 | unlock | — | Verified | 46ef5be5d615e5847a44a026004ca9931425ea15c9635c1a1ac761ca3dc5972f |
| 6 | 2026-12-17T17:10:17.995+00:00 | enroll | — | Completed | — |
| 6 | 2026-12-17T17:10:18.008+00:00 | unlock | — | Refused (422) | — |
| 6 | 2026-12-17T17:10:18.018+00:00 | unlock | — | Refused (422) | — |
| 6 | 2026-12-17T17:10:18.050+00:00 | unlock | — | Refused (403) | — |
| 6 | 2026-12-17T17:10:18.065+00:00 | unlock | — | Verified | bf925e03ab78fb1440bcbf718823e507448e17824e201b1db96fb8577f14402e |
| 6 | 2026-12-17T17:10:18.090+00:00 | sign | 1.50 | Verified | 671789929a23974504ff0c4c84d9f10e5a602e66247b5c2b55ac1969ecbb756d |
| 6 | 2026-12-17T17:10:18.100+00:00 | sign | 1.50 | Refused (409) | — |
| 6 | 2026-12-17T17:10:18.110+00:00 | restore | — | Completed | — |
| 6 | 2026-12-17T17:10:18.131+00:00 | reissue | — | Verified | cc68c5d76e1b5581b4f8d209e29b7b5f9b9688e987278ad1cbceacac18b6d0cf |
| 6 | 2026-12-17T17:10:18.146+00:00 | unlock | — | Verified | d71caacbd5f41bd973542a5f8ed2a788b2775258858931129507934bedd5d902 |
| 6 | 2026-12-17T17:10:18.182+00:00 | sign | 1.50 | Refused (403) | — |
| 7 | 2026-12-17T17:10:18.271+00:00 | enroll | — | Completed | — |
| 7 | 2026-12-17T17:10:18.276+00:00 | unlock | — | Verified | 71f915a431f9279aadb4a729b7316afd38cdc9b8423bb943c2c53fd845ca326c |
| 10 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 10 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 4ad304656a20f3d4b4ad7a9c972affd1569f91cdd726b55491af464046482d4c |
| 10 | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| 10 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | ef5de2813d5381b99dc5f36669b9fc97c79c4d799127915910400b9afa805c50 |
| 10 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | c66025238de9efc1c3c78448e0d15651c437a7157d432e1f34241321f14ca8ca |
| 10 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 11 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 11 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | c984e994bfad047401ef3b285cdb2c03ca3c508457d460da349e197b99ec7df8 |
| 11 | 2023-11-14T22:13:20.000+00:00 | export | — | Completed | — |
| 11 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (409) | — |
| 12 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 12 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 12 | 2023-11-14T22:13:20.000+00:00 | import | — | Completed | — |
| 12 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 12 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 12 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | b310a3839e011b2cac52b31a129e17e2ded0fa6697a76cc48e919517a9e309c2 |
| 12 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 537d0aef3b1089a507f15e91bf4781361005286287d6ddc64581ceea662d4d32 |
| 12 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 6d598d04964a0f5f3701cd9dc4d87b8147bdbef2cf167eabdaf7da75ffcee087 |
| 12 | 2023-11-14T22:13:20.000+00:00 | erase | — | Refused (409) | — |
| 12 | 2023-11-14T22:13:20.000+00:00 | erase | — | Completed | — |
| 13 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 13 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | c9d4283733b1995ebc3461880dfb1c50947f1c7bb87830a06902ea15031218fa |
| 13 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | e77368a3f7606b878a2d46b0aab640f08cf1d415f6ce9759d13f5a8af824e7c4 |
| 14 | 2023-11-14T22:13:20.000+00:00 | restore | — | Completed | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | cd42668499b06767d97a3d9fbc4ccf1090b1e800f10722169a78afd7b50e7a03 |
| 16 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 8ca10cbbfb70030dfbc5cffe2c6967f891423f759876da90a7b3bfc9ca421e4f |
| 16 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 805b83c3b17dd03a783181fc9328d9579efe6fcb72cba78811421a19c3841bc2 |
| 16 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 1402d0527f86774bfd219d743347f2a5ee6f2c0f8ca7f39d8ea212381452d2bf |
| 17 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 17 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | c17b69806b7e654b2e929cf305d2e8c66c0a8e8c09321edf23f914877c26093b |
| 17 | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| 17 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | 3db917b1d5053756f5cf4452275a4846f636f2b90924e6ed04ace469489cb4d6 |
| 17 | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | 21462a05a8297a6b6324504b3d6b1cd129ee9e02659e8762e2d0d4c3f9e85b96 |
| 17 | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| 17 | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 18 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 18 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Refused (409) | — |
| 18 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | e986a6e3a91baabb056711c56643c65a18f9c1264d8967add001dcc668a6bbd6 |
| 18 | 2023-11-14T22:14:50.001+00:00 | enroll | — | Refused (409) | — |
| 18 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | e7a1a84ea0995ef7d4144c86d682c1860844d163f26a8ddc7586facc2c6473b7 |
| 18 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 18 | 2023-11-14T22:16:20.002+00:00 | unlock | — | Verified | dc51ba4becea246c6f72dd6e6c3815770ff1ab18cb74f5047fd101594deeb953 |
| 18 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 18 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Completed | — |
| 19 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 19 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 20924899dd9ef3d8de0ca9c76cc0b05d11c2d325b36ade8adfe0438fe6c0f2e5 |
| 20 | 2026-12-17T17:10:18.323+00:00 | restore | — | Completed | — |
| 20 | 2026-12-17T17:10:18.326+00:00 | restore | — | Storage or input error | — |
| 21 | 2026-12-17T17:10:18.320+00:00 | enroll | — | Completed | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | c88a76ec6ff581615a70ccd476fa8c5c2205082e84af1b43505d9ab40e9e8ac9 |
| 23 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 23 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | f7863f9238004cfa09a4503be6ba8d40b9b856601f0548ea86f3e9fc09944026 |
| 24 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 24 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 738e2a524fa988fcbb6d7f11393987549f8cbe4733ab97e6e46fb32fcc027b10 |
| 24 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 2711273269753a15341af3f757f07fdf87c4fd04eaf1400d9f564904b9c2f995 |
| 25 | 2026-12-17T17:10:18.337+00:00 | enroll | — | Completed | — |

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

### Case 8 · High-value authorization · Synthetic control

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

### Case 9 · High-value authorization · Synthetic control

Local Soroban Wasm host, private network ID, simulated clock and issuer. Chromium supplies a disposable virtual CTAP2 authenticator. The 300-unit cap allows two 150-unit payments. Units are local fixtures. No Stellar ledger submissions or fees.

Scheduled 1, enrolled 1, heartbeat signatures 1, restored signatures 1, complete pairs 1. Only complete pairs enter the host. Each case uses a fresh ledger.

| Case | Branch | Call | Result | Wallet | Recipient |
| ---: | --- | --- | --- | ---: | ---: |

Local case 1 aborted. Its outcomes are unverified.

## Full suite

| Case | UTC | Operation | XLM | Outcome | Authorization digest |
| ---: | --- | --- | ---: | --- | --- |
| 1 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | a9f7df4de95f8486c8110171c1b34faaf623e7babd540f0c39aec3b59d002608 |
| 1 | 2023-11-14T22:13:20.000+00:00 | deny | 86.00 | Denied | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (403) | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | revoke | 72.50 | Completed | — |
| 1 | 2023-11-14T22:13:20.000+00:00 | request | 72.50 | Refused (409) | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 2 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 8c901054a13080acda23b42922e6366a0de90232e2503a57d89c25738903f71a |
| 2 | 2023-11-14T22:13:20.000+00:00 | lock | — | Completed | — |
| 5 | 2026-12-17T17:13:40.704+00:00 | enroll | — | Completed | — |
| 5 | 2026-12-17T17:13:40.714+00:00 | restore | — | Completed | — |
| 5 | 2026-12-17T17:13:40.805+00:00 | unlock | — | Verified | 5d5f7da413d7cadf1079e23bc3f43790daaef1fe46803e50941792aef08c9637 |
| 5 | 2026-12-17T17:13:40.808+00:00 | sign | 7.25 | Refused (409) | — |
| 5 | 2026-12-17T17:13:40.896+00:00 | sign | 7.25 | Verified | 4067c03d4d39cfb0116f0b9e04f95506059f01bffa94fb33b3c45560dda6e8b9 |
| 6 | 2026-12-17T17:13:42.105+00:00 | enroll | — | Completed | — |
| 6 | 2026-12-17T17:13:42.114+00:00 | restore | — | Completed | — |
| 6 | 2026-12-17T17:13:42.206+00:00 | unlock | — | Verified | fa5f3e635414b5682d5afee018ec5b4054bcc5aa0b82b9f0f08fdfbf7f287192 |
| 6 | 2026-12-17T17:13:42.209+00:00 | sign | 7.25 | Refused (409) | — |
| 6 | 2026-12-17T17:13:42.295+00:00 | sign | 7.25 | Verified | a721fd15f7579dc64341e0af06c2022b0ff4dd18f1a4fbb473e69d61cec4428c |
| 7 | 2026-12-17T17:13:43.085+00:00 | enroll | — | Completed | — |
| 7 | 2026-12-17T17:13:43.093+00:00 | restore | — | Completed | — |
| 7 | 2026-12-17T17:13:43.168+00:00 | unlock | — | Verified | 8a3f6d70f3496ddab3b9530b2d79f491fc9e8b1049628ebfe7d0427b5da5bae4 |
| 7 | 2026-12-17T17:13:43.171+00:00 | sign | 7.25 | Refused (409) | — |
| 7 | 2026-12-17T17:13:43.244+00:00 | sign | 7.25 | Verified | fc72741695ce12d2d3593094b394664f019e9812fc4a8e9a3e41a7860ad1a546 |
| 8 | 2026-12-17T17:13:44.384+00:00 | enroll | — | Completed | — |
| 8 | 2026-12-17T17:13:44.393+00:00 | restore | — | Completed | — |
| 8 | 2026-12-17T17:13:44.485+00:00 | unlock | — | Verified | 14a90756a9d3ca63f7529ac1db023dc62ba278d54f80bfeebe518e760255c8cf |
| 8 | 2026-12-17T17:13:44.488+00:00 | sign | 7.25 | Refused (409) | — |
| 8 | 2026-12-17T17:13:44.574+00:00 | sign | 7.25 | Verified | 8bbef1b12f089f49667409f391182b3e4cca047532a0d09ce0ab9d81a7fb4872 |
| 9 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | f663210bc79f178f7d579afbde4b898330760a668b4a1fddc367644147d62905 |
| 9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 9 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (429) | — |
| 9 | 2023-11-14T22:13:50.000+00:00 | unlock | — | Verified | 15908d0281da76f8e6aaadb231e3c976a8e0f5e2e2b8df092c20f136892c38fe |
| 10 | 2026-12-17T17:13:33.602+00:00 | enroll | — | Refused (422) | — |
| 10 | 2026-12-17T17:13:33.609+00:00 | enroll | — | Refused (422) | — |
| 10 | 2026-12-17T17:13:33.617+00:00 | enroll | — | Refused (422) | — |
| 10 | 2026-12-17T17:13:33.662+00:00 | enroll | — | Completed | — |
| 10 | 2026-12-17T17:13:33.668+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:13:33.672+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:13:33.675+00:00 | reissue | — | Refused (422) | — |
| 10 | 2026-12-17T17:13:33.682+00:00 | unlock | — | Verified | cbbe9fb0b7a00e18acbdf17771354376f8b3b55ca09974459236fca60aaed2e1 |
| 10 | 2026-12-17T17:13:33.686+00:00 | sign | 1.50 | Refused (409) | — |
| 10 | 2026-12-17T17:13:33.690+00:00 | sign | 1.50 | Refused (422) | — |
| 10 | 2026-12-17T17:13:33.696+00:00 | sign | 1.50 | Verified | 3ab33964895f04d33cd6898d442460f4cb855e4997e4a816459ea748eb43b9c6 |
| 10 | 2026-12-17T17:13:33.704+00:00 | enroll | — | Refused (409) | — |
| 10 | 2026-12-17T17:13:33.714+00:00 | unlock | — | Verified | 0dbc6110dedc9a7cd551ed1d28a6b525d905bf6f76c2875f5903a80f582e6a8b |
| 10 | 2026-12-17T17:13:33.720+00:00 | enroll | — | Completed | — |
| 10 | 2026-12-17T17:13:33.725+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:13:33.730+00:00 | unlock | — | Refused (422) | — |
| 10 | 2026-12-17T17:13:33.749+00:00 | unlock | — | Refused (403) | — |
| 10 | 2026-12-17T17:13:33.757+00:00 | unlock | — | Verified | c7fb9561d58c05cafcef32bcdf9170f7610daa91c74c9193b424559153d770d8 |
| 10 | 2026-12-17T17:13:33.764+00:00 | sign | 1.50 | Verified | 9d04bdd1fbe5d8008b9d6b05c7444b5dc451168366651108116c6e97aa41f213 |
| 10 | 2026-12-17T17:13:33.768+00:00 | sign | 1.50 | Refused (409) | — |
| 10 | 2026-12-17T17:13:33.772+00:00 | restore | — | Completed | — |
| 10 | 2026-12-17T17:13:33.781+00:00 | reissue | — | Verified | 2ed461ad1abf9f55d2e9ad4ec1da6c342d58aa429823f363f515bed49ae4df2d |
| 10 | 2026-12-17T17:13:33.788+00:00 | unlock | — | Verified | 2ff2b6f7aa9d47c68d18e0760a66c78a1c268c771114e87ec017200ff8cfd7fd |
| 10 | 2026-12-17T17:13:33.808+00:00 | sign | 1.50 | Refused (403) | — |
| 11 | 2026-12-17T17:13:33.849+00:00 | enroll | — | Completed | — |
| 11 | 2026-12-17T17:13:33.852+00:00 | unlock | — | Verified | 3eba3212a644e580a1797d66602348b1c59b1b251cf86870e00096777cb332c6 |
| 14 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 14 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 8a59f0bd2765327ea7bcfe468a87bb10582b07c9dc5d43b0b641e9ab83cd62a4 |
| 14 | 2023-11-14T22:13:20.000+00:00 | agent | 85.00 | Refused (409) | — |
| 14 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Verified | 1c19f25517e01aaf937c924f46df861200d5344d97a53695194534cd5690a0fa |
| 14 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 46376be8b60f3458b88971e76b27667b6e7f6ccde75ff63b99cf0704886483cb |
| 14 | 2023-11-14T22:13:20.000+00:00 | agent | 86.00 | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (422) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | import | — | Completed | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Refused (403) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | efc8db57ec5b127d24bdb61fd171b50171a0c7c7f5bb7e75b92af79ebe6ccfa3 |
| 15 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | f5db3797b843383c7c8c7364b048d8cb06562315b022a2a5382f7d831d91294c |
| 15 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 969b14039fd9afd4c4c44a62ba3b33d5c158d74cd9d916b3812f71f2a4306b1b |
| 15 | 2023-11-14T22:13:20.000+00:00 | erase | — | Refused (409) | — |
| 15 | 2023-11-14T22:13:20.000+00:00 | erase | — | Completed | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 27fb3f419de8f1c083fe5cf0804ede0e86ccce6c97047d80a146ddbbc796ea4b |
| 16 | 2023-11-14T22:13:20.000+00:00 | export | — | Completed | — |
| 16 | 2023-11-14T22:13:20.000+00:00 | import | — | Refused (409) | — |
| 17 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 350a8a0a079c1e2401178010adcbd6db579c4b2bb777035a846a7619a4efcad9 |
| 18 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 18 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | e21ff08550e8a92e78feb2da9d7baeec5cd638bc868d8abdf46b6a9e380c4853 |
| 18 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | 8141a62c62ba348ce7f28a88db05332571eb361b35a7d9920e65b462de9b78b8 |
| 19 | 2023-11-14T22:13:20.000+00:00 | restore | — | Completed | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | e22c2ab94cf32de407e4c4957a2831e2b66d11960a560909b89d1091bac78b91 |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | e55738713d053a5c5d55fa4aece74b9bd38ab2461880c551f635aceccfccc6a0 |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Refused (409) | — |
| 20 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | b5d3c9c4e911c438973dc4efe183b6a50a806fc826db402699d1f63fc0e405ef |
| 21 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 21 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | c9f9875a885234515dd393f5c266e7b2178070282c277f2d512d9be586e2eeea |
| 21 | 2023-11-14T22:14:50.001+00:00 | sign | 25.00 | Refused (409) | — |
| 21 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | 7c43c5f327d521daf9b5581f3b0588280b444c666f481ad69912a648622192d9 |
| 21 | 2023-11-14T22:16:20.001+00:00 | sign | 200.00 | Verified | 2b2de2e6aa177f36b7362b920bee89d947818e8c541a891f30b304e256e3ad3c |
| 21 | 2023-11-14T22:16:20.001+00:00 | sign | 1E-7 | Refused (409) | — |
| 21 | 2023-11-14T22:16:20.002+00:00 | merchant | — | Refused (409) | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | df5460663fe15890e97fd86754014444e1d52e04337140ccc8cc21d79229bf76 |
| 22 | 2023-11-14T22:14:50.001+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:14:50.001+00:00 | unlock | — | Verified | 19f3274eb834df278ae1a19aa31ae15801abfaa79769cd25b3c80e0cb5897b87 |
| 22 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:16:20.002+00:00 | unlock | — | Verified | 81a38ae000adac4070938960c46827da0a27e677229b109ae3e304b2cf5cb521 |
| 22 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Refused (409) | — |
| 22 | 2023-11-14T22:16:20.002+00:00 | enroll | — | Completed | — |
| 23 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 23 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | eb70c0517ab9ab41f362af80a30f907503b81643e4eb846e9ac088b84477d94c |
| 24 | 2026-12-17T17:13:33.896+00:00 | restore | — | Completed | — |
| 24 | 2026-12-17T17:13:33.898+00:00 | restore | — | Storage or input error | — |
| 25 | 2026-12-17T17:13:33.894+00:00 | enroll | — | Completed | — |
| 26 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 26 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 94cf628d363cc4ccfbfed94485f0d325320d244df3dc895445e8b7fb16985d33 |
| 27 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 27 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | fc87fe772928ef1ce63abc519b8658141beb91c5418aa41b7c30baaffbcd2eb3 |
| 28 | 2023-11-14T22:13:20.000+00:00 | enroll | — | Completed | — |
| 28 | 2023-11-14T22:13:20.000+00:00 | unlock | — | Verified | 01889918c57d236e8cea81e191604b2ab440fbc1588d4d5b6ed30b1c0b34acf0 |
| 28 | 2023-11-14T22:13:20.000+00:00 | sign | 25.00 | Verified | e8effb716ed261183be63b204bb54379c503212287be04cfbedd4791f93505e0 |
| 29 | 2026-12-17T17:13:33.904+00:00 | enroll | — | Completed | — |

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

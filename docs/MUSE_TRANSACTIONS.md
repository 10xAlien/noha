# Muse 2 local wallet journal

On 17 December 2026 the [wallet study](../ml/eval/muse_wallet.py) exercised every available return visit. The [browser test](../tests/muse.spec.ts) separately replayed guided setup, a wrong-person attempt and local transfers to Ada. Each enrollment starts a fresh simulated 500 XLM balance. The digest identifies the signed instruction. **No submissions to Stellar** occurred in these runs. The [EEG comparison studies](../ml/MUSE.md) use random challenges or disposable words without payment instructions.

## Muse v3 wallet API

All 12 wallets enrolled on visit 2. Each session lists visit 4 first and visit 5 after restore where available. Twelve of the 20 unlocks verified and each led to a verified 1.00 local XLM payment. Eight refusals left balances unchanged. Session numbers follow randomized test order.

| Session | UTC | Operation | Local XLM | Outcome | Authorization digest |
| --- | --- | --- | ---: | --- | --- |
| 1 | 11:16:03.277 | enroll | — | Completed | — |
| 1 | 11:16:06.449 | unlock | — | Verified | `2dc2d6354e24005b7050d9a0caae45caacf5aacdb60dd942c8623512bfd52f37` |
| 1 | 11:16:06.809 | sign | 1.00 | Verified | `79670a67ccbd2db74414714823be10202c9aa09575efd76ff2298635c5c8a379` |
| 2 | 11:16:08.136 | enroll | — | Completed | — |
| 2 | 11:16:08.448 | unlock | — | Refused (403) | — |
| 3 | 11:16:09.765 | enroll | — | Completed | — |
| 3 | 11:16:10.171 | unlock | — | Verified | `f40282d30b763f3b88456a0690dff3035ac2387f18389dcb850657ae03c3c631` |
| 3 | 11:16:10.571 | sign | 1.00 | Verified | `e3c95d31e7f81433c05a3503b1c43f849e85b5b264a72e22756bde6ea9ca4310` |
| 3 | 11:16:10.580 | restore | — | Completed | — |
| 3 | 11:16:10.956 | unlock | — | Verified | `0cbf1e35dc304fe076cdda3f45554e6c537781b777b28b85cd9571d14be55462` |
| 3 | 11:16:11.309 | sign | 1.00 | Verified | `319292f1bbe59d8e31679051eb4fbab9720ab91a9f692bd14e81526df98c678e` |
| 4 | 11:16:12.738 | enroll | — | Completed | — |
| 4 | 11:16:13.140 | unlock | — | Verified | `393594d24835b53f96305acae6ef619d99c3bec4c5e6ac1e5d08b19475bffb29` |
| 4 | 11:16:13.577 | sign | 1.00 | Verified | `b76b31a50bce76e207794e32d32f1a4f3a9bfbb7943cf02b4f70e23bedbacf38` |
| 4 | 11:16:13.586 | restore | — | Completed | — |
| 4 | 11:16:14.020 | unlock | — | Verified | `3fab3ec5c3e11b3fc355ab1758791a4d12a934274e3691b3902e360bf9e4cd36` |
| 4 | 11:16:14.461 | sign | 1.00 | Verified | `09f9462041302567a0640a20ec71da2a4da3df8a9fcabc3f17a459797fe01906` |
| 5 | 11:16:16.049 | enroll | — | Completed | — |
| 5 | 11:16:16.540 | unlock | — | Verified | `30bc066063769b7bf8e3cc282600ab4cedc9506923137524f83a818d1afcbe2b` |
| 5 | 11:16:16.990 | sign | 1.00 | Verified | `5a3830167768205aa4fd93a06fe9743ab83dd0eda3490ed0abed4acb4184759f` |
| 5 | 11:16:17.000 | restore | — | Completed | — |
| 5 | 11:16:17.348 | unlock | — | Refused (403) | — |
| 6 | 11:16:18.884 | enroll | — | Completed | — |
| 6 | 11:16:19.203 | unlock | — | Verified | `0ba1d933ed517aaebe04fdaae944ad14f20f62d381ac670427534455cf159d2f` |
| 6 | 11:16:19.516 | sign | 1.00 | Verified | `a39ef7887f88dd283f343f8c771969c93a260b6f293354f22904c0c939e0bf2b` |
| 6 | 11:16:19.522 | restore | — | Completed | — |
| 6 | 11:16:19.855 | unlock | — | Verified | `54f58cbcf47e39f20c448d9fd860a376d9808a38747e21d38eae11a6ac6a6185` |
| 6 | 11:16:20.181 | sign | 1.00 | Verified | `bc8b1403bb68ffaeeb1d1b115aa6830b0790267abb6f0cc17db52b5dc8f7fc2b` |
| 7 | 11:16:21.252 | enroll | — | Completed | — |
| 7 | 11:16:21.507 | unlock | — | Refused (403) | — |
| 7 | 11:16:21.513 | restore | — | Completed | — |
| 7 | 11:16:21.748 | unlock | — | Refused (403) | — |
| 8 | 11:16:22.934 | enroll | — | Completed | — |
| 8 | 11:16:23.253 | unlock | — | Verified | `c998657c2ff47db1bcf5878cbe96ec577148d228b9db022a795a91c27d058040` |
| 8 | 11:16:23.571 | sign | 1.00 | Verified | `f4f48b597f8bb159b860b94312877fad1c3ede73a46119e3be324b03c53e887e` |
| 9 | 11:16:24.660 | enroll | — | Completed | — |
| 9 | 11:16:24.834 | unlock | — | Refused (403) | — |
| 9 | 11:16:24.843 | restore | — | Completed | — |
| 9 | 11:16:25.618 | unlock | — | Refused (403) | — |
| 10 | 11:16:27.107 | enroll | — | Completed | — |
| 10 | 11:16:27.471 | unlock | — | Refused (403) | — |
| 11 | 11:16:29.169 | enroll | — | Completed | — |
| 11 | 11:16:29.515 | unlock | — | Verified | `ca4b5030336496537ae3e5781ce3007cbfb2815efc605297e3826b3091c25450` |
| 11 | 11:16:29.949 | sign | 1.00 | Verified | `9aa0e1161b54bdb8b658563d34f3cce3ec89ec4d1c7793ad490c4b2b242e5300` |
| 11 | 11:16:29.956 | restore | — | Completed | — |
| 11 | 11:16:30.496 | unlock | — | Verified | `dd6fcfbe4f6f3209f325619047fd4a49fe37a06f3db5eebcfd3ef535abfe56ca` |
| 11 | 11:16:30.903 | sign | 1.00 | Verified | `0249ef8d1ead6487ea4e01873a6df83b1c674d5f274871c930b4f336d316ed66` |
| 12 | 11:16:32.418 | enroll | — | Completed | — |
| 12 | 11:16:32.781 | unlock | — | Refused (403) | — |
| 12 | 11:16:32.790 | restore | — | Completed | — |
| 12 | 11:16:33.182 | unlock | — | Verified | `18ace0efdb889b2883d9430eff589968c595e0f3a629945af0ea9a583db95f18` |
| 12 | 11:16:33.587 | sign | 1.00 | Verified | `91bde95d34a69cd39f4b2b7c59f1e768ca37426d3aaa5b202b187d6171581dc9` |

## Muse v3 in Chrome

Participant 5 enrolled. Participant 6 supplied the refused unlock. The desktop session used visit 4 A to unlock and B to sign 25.00 local XLM. After restore, the mobile layout used visit 5 A to unlock and B to sign 2.00 local XLM. Both receipts verified under the original signer.

| Session | UTC | Operation | Local XLM | Outcome | Authorization digest |
| --- | --- | --- | ---: | --- | --- |
| 1 | 11:18:28.682 | enroll | — | Completed | — |
| 1 | 11:18:29.623 | unlock | — | Refused (403) | — |
| 1 | 11:18:31.746 | unlock | — | Verified | `71e5e56b98c0bef176c74c7503dd66a5032d5f6760adc500f3974d5ead7435bf` |
| 1 | 11:18:33.108 | sign | 25.00 | Verified | `9064665c3dff26e23407d5e01f866038b83c976dda4e274d54689309b1cfebc7` |
| 1 | 11:18:34.143 | restore | — | Completed | — |
| 1 | 11:18:34.632 | unlock | — | Verified | `7c944c9babe3dffdee9ce9aaf049297b0933be2e987d8d352a7be3e38bdc4016` |
| 1 | 11:18:35.592 | sign | 2.00 | Verified | `d90fa4b8fca988aea5298efd61d7cf4ad43ba91fc75a1f50e7379c827e11a011` |

## Previous guard study

The guarded API verified eight payments on 20 visits and refused 12 unlocks. All eight successful unlocks led to a verified payment for the same signer using the other set of EEG intervals. Before the fifth visit, the API restored the backup and checked the original commitment. The guarded browser runs also checked two receipts on different return dates after enrolling with participant 5. Both browser runs used the same public recordings and independently generated accounts.

## Guarded wallet API

Wallet numbers follow randomized test order and carry no participant identifier. Each first pair after enrollment uses Visit 4. Each pair after restore uses Visit 5. A refused unlock leaves the balance unchanged and stops that payment. A declined signature also leaves the balance unchanged.

### Visit 2 enrollment with signal guard

| Session | UTC | Operation | Local XLM | Outcome | Authorization digest |
| --- | --- | --- | ---: | --- | --- |
| 1 | 10:31:48.160 | enroll | — | Completed | — |
| 1 | 10:31:50.962 | unlock | — | Verified | `f1f8137c35befb06285b89379c3305b28ff81b10f53e0c03523a3848f0fa3c1a` |
| 1 | 10:31:51.503 | sign | 1.00 | Verified | `45baa0bd02c7c6e4ca0b95c4a70bd7f221353c860b89b7ea314898be3aac2490` |
| 1 | 10:31:51.580 | restore | — | Completed | — |
| 1 | 10:31:52.335 | unlock | — | Verified | `be846c764923c79b0fbfd47bf60ad9565b66032af548e2e0b784f1b4a6fcf81e` |
| 1 | 10:31:52.860 | sign | 1.00 | Verified | `fe1b54b6955be662d33cdc2a75d6e73acd506940278dda1f22156e8534b61491` |
| 2 | 10:31:54.384 | enroll | — | Completed | — |
| 2 | 10:31:54.864 | unlock | — | Refused (403) | — |
| 3 | 10:31:56.809 | enroll | — | Completed | — |
| 3 | 10:31:57.230 | unlock | — | Refused (403) | — |
| 3 | 10:31:57.240 | restore | — | Completed | — |
| 3 | 10:31:57.595 | unlock | — | Refused (403) | — |
| 4 | 10:31:59.131 | enroll | — | Completed | — |
| 4 | 10:31:59.529 | unlock | — | Refused (403) | — |
| 4 | 10:31:59.536 | restore | — | Completed | — |
| 4 | 10:32:00.038 | unlock | — | Verified | `999221b1eee5ce6eed60037ed17c442bfd9f63d33fe2f6eccfe4a8ba1e3d1e44` |
| 4 | 10:32:00.530 | sign | 1.00 | Verified | `1e9d822777831b04333f2eee167d1ecda10264dd7b0c830e9f1d18faac91a569` |
| 5 | 10:32:01.847 | enroll | — | Completed | — |
| 5 | 10:32:02.130 | unlock | — | Refused (403) | — |
| 5 | 10:32:02.137 | restore | — | Completed | — |
| 5 | 10:32:02.563 | unlock | — | Verified | `ad80923b5bc89ce2390ff53b2a616d934b945bddf2b0164a4d1552c5df40f189` |
| 5 | 10:32:03.045 | sign | 1.00 | Verified | `03713ee4ddf8ff24e08914879b99b13b8bdd7a70f9d521368d87118173c04268` |
| 6 | 10:32:04.424 | enroll | — | Completed | — |
| 6 | 10:32:04.852 | unlock | — | Verified | `a5b9e55081e2d2ea196e9cc3f967e2e1113021978485fd071553e912fe48877a` |
| 6 | 10:32:05.405 | sign | 1.00 | Verified | `2d94f91c063ca4ea0231d02cf873e66508068085650b9b1ae04d3175084ae05a` |
| 6 | 10:32:05.412 | restore | — | Completed | — |
| 6 | 10:32:05.858 | unlock | — | Verified | `9437f13f587b001ebcb68fecfb014764ac83cb6158cd49f4afe9ad1552b57f4b` |
| 6 | 10:32:06.297 | sign | 1.00 | Verified | `ab0359dcce2b5afffe5f8eda47c232e8b675abeca75e6db4420f7d88b6160bf8` |
| 7 | 10:32:07.620 | enroll | — | Completed | — |
| 7 | 10:32:07.926 | unlock | — | Refused (403) | — |
| 8 | 10:32:09.154 | enroll | — | Completed | — |
| 8 | 10:32:09.275 | unlock | — | Refused (403) | — |
| 8 | 10:32:09.281 | restore | — | Completed | — |
| 8 | 10:32:09.516 | unlock | — | Refused (403) | — |
| 9 | 10:32:10.910 | enroll | — | Completed | — |
| 9 | 10:32:11.342 | unlock | — | Verified | `cce37060a34fc5aa74171b09b060f6bcb74abb743e65876ca8d9a223e55f01f7` |
| 9 | 10:32:11.768 | sign | 1.00 | Verified | `cc0caa8d0208773d503eef281d2c7d9b2f67682bb5138962a40845791d3b7926` |
| 10 | 10:32:13.014 | enroll | — | Completed | — |
| 10 | 10:32:13.260 | unlock | — | Refused (403) | — |
| 11 | 10:32:14.500 | enroll | — | Completed | — |
| 11 | 10:32:14.807 | unlock | — | Refused (403) | — |
| 11 | 10:32:14.813 | restore | — | Completed | — |
| 11 | 10:32:15.105 | unlock | — | Refused (403) | — |
| 12 | 10:32:16.453 | enroll | — | Completed | — |
| 12 | 10:32:16.844 | unlock | — | Verified | `00927c77a8bba3760603a37775a3f2d09b9e317bafd244758b8604159bc66c1f` |
| 12 | 10:32:17.256 | sign | 1.00 | Verified | `71a9a6840c16ebee8b88ce0d7e73cdfbcc42e410093cf1d241e5fe20aaeb6cf0` |
| 12 | 10:32:17.263 | restore | — | Completed | — |
| 12 | 10:32:17.541 | unlock | — | Refused (403) | — |

## Guarded browser sessions

The first transfer used Visit 4 B after A unlocked the vault. After restore, Visit 5 A unlocked the vault and B authorized the second transfer. Participant 6 supplied the refused unlock.

| Session | UTC | Operation | Local XLM | Outcome | Authorization digest |
| --- | --- | --- | ---: | --- | --- |
| 1 | 10:32:39.183 | enroll | — | Completed | — |
| 1 | 10:32:39.727 | unlock | — | Refused (403) | — |
| 1 | 10:32:41.375 | unlock | — | Verified | `268cf2e64cf3287f73a3064e07646d8158ddb97fc6c8b0b5eb408feedbd833d8` |
| 1 | 10:32:42.747 | sign | 25.00 | Verified | `f021169d3863ab6fb6610a78cae2504a7b5a1ca5897c0b2f6a90522c42cd6f60` |
| 1 | 10:32:43.660 | restore | — | Completed | — |
| 1 | 10:32:44.093 | unlock | — | Verified | `f3b9ab54a88fd0604f12501367da99fe2f1b096c93f329cbf83f895c52058bde` |
| 1 | 10:32:45.170 | sign | 2.00 | Verified | `ba09deda6e429bb81e18336c0ba236a34ac099c28c3a2651953897255188d533` |
| 2 | 10:36:00.754 | enroll | — | Completed | — |
| 2 | 10:36:02.091 | unlock | — | Refused (403) | — |
| 2 | 10:36:07.276 | unlock | — | Verified | `945f93f8b491bdce32c9d881d544798878266749dd47675ac6ebfe6ba7074b3a` |
| 2 | 10:36:10.689 | sign | 25.00 | Verified | `8c3175f10383c0fb492f2d9ad4607d5662f6be0a7cdddd2a43c3618f5253db8c` |
| 2 | 10:36:12.081 | restore | — | Completed | — |
| 2 | 10:36:13.337 | unlock | — | Verified | `e31c21392e1689fc460302e12b65292539d24c732fa5e551b477ecd3533d124f` |
| 2 | 10:36:14.847 | sign | 2.00 | Verified | `d91e7e4345d44e96fc78e211d60ad11a2b3ddde3889be091f31b3a6def10f032` |

## Earlier wallet API study

Before the independent controls exposed incorrect secret recovery, the original encoder verified 10 of 20 payments, refused eight unlocks and refused two signatures.

| Session | UTC | Operation | Local XLM | Outcome | Authorization digest |
| --- | --- | --- | ---: | --- | --- |
| 1 | 10:20:11.540 | enroll | — | Completed | — |
| 1 | 10:20:15.230 | unlock | — | Verified | `41c2576b8825b47349875204290d3dcde61fd41546104b8c4d24917b41d688da` |
| 1 | 10:20:15.591 | sign | 1.00 | Verified | `b05115a70411320ec3d3a83b9eefa6add5d6f75ae0023fdb1da01f0ce135924e` |
| 1 | 10:20:15.598 | restore | — | Completed | — |
| 1 | 10:20:15.972 | unlock | — | Verified | `708a3a19ec45be38c1554ad57c9531d92381f0307ad8172fd29ff72652f5b299` |
| 1 | 10:20:16.342 | sign | 1.00 | Verified | `e846e8aa579a613133c419c18d6e2715b7c7827d0ff545c20386efbc2101b56f` |
| 2 | 10:20:17.002 | enroll | — | Completed | — |
| 2 | 10:20:17.305 | unlock | — | Refused (403) | — |
| 3 | 10:20:18.101 | enroll | — | Completed | — |
| 3 | 10:20:18.453 | unlock | — | Verified | `f0c16ad31b8f675346f7788477b523b9c014a965cae1f3784748fd6a3b4d9ec6` |
| 3 | 10:20:18.847 | sign | 1.00 | Verified | `fcb43bb99ac56553737e5cccff463ea03d6832a29c765d0c81825995239440c9` |
| 3 | 10:20:18.853 | restore | — | Completed | — |
| 3 | 10:20:19.244 | unlock | — | Verified | `57744d25ff50fc0caa7c106069d77c03793d3b4376e4d926bc676c7782d983cc` |
| 3 | 10:20:19.653 | sign | 1.00 | Verified | `bf07b3739d7cbb115d6911f109116fec7aa5483f18f74f1cb296c7a85f437c3d` |
| 4 | 10:20:20.544 | enroll | — | Completed | — |
| 4 | 10:20:20.959 | unlock | — | Verified | `1870316ef253e04c91ea1919b9433a213cbe4e2c40dbc570a4de174e635fb933` |
| 4 | 10:20:21.336 | sign | 1.00 | Refused (403) | — |
| 4 | 10:20:21.341 | restore | — | Completed | — |
| 4 | 10:20:21.759 | unlock | — | Verified | `4b4602d96f2899ed7f5ac5f3316b0f5680d0a972d12fe14054e9374e1bf74fe3` |
| 4 | 10:20:22.210 | sign | 1.00 | Verified | `04360f91444e144b843d9e64eb11aa9e6ebde184bc1303512beef78b2456058c` |
| 5 | 10:20:23.589 | enroll | — | Completed | — |
| 5 | 10:20:24.248 | unlock | — | Verified | `f9fe48b1e522c72bc4b66086047f96061f26a7afb13f9648765c052ac03cbf7d` |
| 5 | 10:20:24.904 | sign | 1.00 | Verified | `e907437b5bc73b8c815534be4798da756bd6ab4bf367b352010f4d718035a5fc` |
| 6 | 10:20:26.125 | enroll | — | Completed | — |
| 6 | 10:20:26.687 | unlock | — | Refused (403) | — |
| 7 | 10:20:27.821 | enroll | — | Completed | — |
| 7 | 10:20:28.385 | unlock | — | Refused (403) | — |
| 7 | 10:20:28.394 | restore | — | Completed | — |
| 7 | 10:20:28.941 | unlock | — | Refused (403) | — |
| 8 | 10:20:30.170 | enroll | — | Completed | — |
| 8 | 10:20:30.895 | unlock | — | Verified | `cc3aea19818b3c9765881e4a8e09bfe5a0faa248b62d5207b45fcfac2317d86f` |
| 8 | 10:20:31.581 | sign | 1.00 | Verified | `1cc114558ef5c94709f2c766577c7ee8a47523a071ac44b5b215eea80c2e0c6e` |
| 8 | 10:20:31.593 | restore | — | Completed | — |
| 8 | 10:20:32.140 | unlock | — | Verified | `dda7d3370d6f15675f33b47881391c923aa12be264b2fce38b5ff61bd276d6f6` |
| 8 | 10:20:32.680 | sign | 1.00 | Refused (403) | — |
| 9 | 10:20:33.845 | enroll | — | Completed | — |
| 9 | 10:20:34.131 | unlock | — | Refused (403) | — |
| 9 | 10:20:34.138 | restore | — | Completed | — |
| 9 | 10:20:34.568 | unlock | — | Refused (403) | — |
| 10 | 10:20:35.699 | enroll | — | Completed | — |
| 10 | 10:20:36.209 | unlock | — | Refused (403) | — |
| 10 | 10:20:36.218 | restore | — | Completed | — |
| 10 | 10:20:36.730 | unlock | — | Verified | `c935c0b492fc87951eb63b94d5bfcf3c97d397f56bb6a77e651db29ae2d6ab92` |
| 10 | 10:20:37.237 | sign | 1.00 | Verified | `aba0421f90420b75d9414788d948b1756dea027abb78ee75839d134fc850f77f` |
| 11 | 10:20:38.503 | enroll | — | Completed | — |
| 11 | 10:20:39.137 | unlock | — | Verified | `8806d021dbc5070f7140349d10b423054b11566dfb59b9a389fcf347c292e4b1` |
| 11 | 10:20:39.776 | sign | 1.00 | Verified | `5e191172cf0b0972adafe84f0d02cc7e9c65f306dd0c350f531475d7c6c0ad79` |
| 11 | 10:20:39.785 | restore | — | Completed | — |
| 11 | 10:20:40.397 | unlock | — | Verified | `fa007a2e52b40b0fa50c24f7f2c9af076db463c8776e3c967fd9583693f19910` |
| 11 | 10:20:40.944 | sign | 1.00 | Verified | `3095b38509f423da11efcc2d5be0881916c12a314615570e9e1be301585120f5` |
| 12 | 10:20:42.061 | enroll | — | Completed | — |
| 12 | 10:20:42.510 | unlock | — | Refused (403) | — |

## Earlier browser sessions

Participant 2 enrolled. Participant 3 supplied the refused unlock. The first test stopped after the refusal when a browser assertion matched two page elements. The following two runs verified a local transfer each.

| Session | UTC | Operation | Local XLM | Outcome | Authorization digest |
| --- | --- | --- | ---: | --- | --- |
| 1 | 10:20:10.603 | enroll | — | Completed | — |
| 1 | 10:20:11.833 | unlock | — | Refused (403) | — |
| 2 | 10:21:08.997 | enroll | — | Completed | — |
| 2 | 10:21:09.790 | unlock | — | Refused (403) | — |
| 2 | 10:21:12.771 | unlock | — | Verified | `58445a51ac1c5f1b2c0ab9e1e63f506dacdc692fd2b8754ecdbe2f472e603e8d` |
| 2 | 10:21:14.882 | sign | 25.00 | Verified | `0cc4769074dcdbcf5bf0c14f8aede2b9e7047fae2193bfbd6f07993439d3fef5` |
| 3 | 10:24:39.453 | enroll | — | Completed | — |
| 3 | 10:24:39.807 | unlock | — | Refused (403) | — |
| 3 | 10:24:41.368 | unlock | — | Verified | `16102eeb87fb3051fd92157bd5627d805cf240043ed608e07c76b3f84a8b6e07` |
| 3 | 10:24:42.519 | sign | 25.00 | Verified | `9967b41bb4b849c2ba5f0ab9aacf38ebd4e9eb3da077c50102cf6655e95e7a39` |

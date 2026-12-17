# Imported EEG · local wallet trial

**18 of 24 people completed a signed payment.** All 24 enrolled and restored the same signer. Nineteen unlocked with the first return recording. Eighteen authorized a 1.00 simulated XLM transfer to Ada with the second recording. Four unlocks failed verification, one had insufficient usable signal and one payment failed verification. Each wallet began with 500.00 simulated XLM. A verified transfer left 499.00. No transaction went to Stellar.

Run `make eval-imported` to repeat [the wallet trial](../ml/eval/imported.py). It uses the same public [reserved Dortmund group](../ml/INDEPENDENT.md#longer-enrollment-on-a-new-group) as the signature study. It exercises the local importer and wallet API with fresh credentials. The [other-person control results](metrics.md) are measured separately.

The script writes temporary CSV files in volts at 160 Hz, imports them with separate enrollment and return sessions and preserves the cap offsets. Synthetic dates encode visit order because the dataset reports only years. The importer performs its usual checks. The wallet previews enrollment, seals a signer, restores the backup, then unlocks and authorizes using disjoint readings. It verifies the amount, unlock digest, payment slot, signature, original commitment and final balance on each success. A failed step ends that trial. Every run uses a fresh local session with testnet disabled. The journal uses random run order without participant identifiers.

## 17 December 2026 · API journal

| Run | UTC | Operation | XLM | Outcome | Authorization digest |
| ---: | --- | --- | ---: | --- | --- |
| 1 | 2026-12-17T09:30:54.084+00:00 | enroll | — | Completed | — |
| 1 | 2026-12-17T09:30:54.087+00:00 | restore | — | Completed | — |
| 1 | 2026-12-17T09:30:55.021+00:00 | unlock | — | Verified | `eb86b14d00b53007f682f89c4242eb2bc574f2c6276c934e4100b278bd1b7bdd` |
| 1 | 2026-12-17T09:30:55.060+00:00 | sign | 1.00 | Verified | `5f4f5bf0d3b9b14d3c089c98ebc70a548c636ebd51b6c94ecf0629810d009ca9` |
| 2 | 2026-12-17T09:30:55.675+00:00 | enroll | — | Completed | — |
| 2 | 2026-12-17T09:30:55.678+00:00 | restore | — | Completed | — |
| 2 | 2026-12-17T09:30:55.721+00:00 | unlock | — | Verified | `058dd586bedd17d79db992e2a748cc6ac58628ffefa660407ce6d3c18c0ac422` |
| 2 | 2026-12-17T09:30:55.762+00:00 | sign | 1.00 | Verified | `20c9b6781930d78cd5e1c484c46a5482e4252059fc429bd35e5f8bc15f320bae` |
| 3 | 2026-12-17T09:30:56.507+00:00 | enroll | — | Completed | — |
| 3 | 2026-12-17T09:30:56.513+00:00 | restore | — | Completed | — |
| 3 | 2026-12-17T09:30:56.580+00:00 | unlock | — | Verified | `2f464068d969cba289deb74fc91574fb44d0736933695478956b109db6e61859` |
| 3 | 2026-12-17T09:30:56.621+00:00 | sign | 1.00 | Refused (403) | — |
| 4 | 2026-12-17T09:30:57.264+00:00 | enroll | — | Completed | — |
| 4 | 2026-12-17T09:30:57.267+00:00 | restore | — | Completed | — |
| 4 | 2026-12-17T09:30:57.310+00:00 | unlock | — | Verified | `c02870542aceea03a5c5a55b0aaaa4f9102f1c5dad6f4ad609dee96f506626fb` |
| 4 | 2026-12-17T09:30:57.351+00:00 | sign | 1.00 | Verified | `968c6651fd85edc77f11516ddf2a62ced2bc4f60dd1cf759fe618bfbaa0314f3` |
| 5 | 2026-12-17T09:30:57.912+00:00 | enroll | — | Completed | — |
| 5 | 2026-12-17T09:30:57.915+00:00 | restore | — | Completed | — |
| 5 | 2026-12-17T09:30:57.947+00:00 | unlock | — | Refused (403) | — |
| 6 | 2026-12-17T09:30:58.613+00:00 | enroll | — | Completed | — |
| 6 | 2026-12-17T09:30:58.619+00:00 | restore | — | Completed | — |
| 6 | 2026-12-17T09:30:58.683+00:00 | unlock | — | Verified | `10219cecd30046a7c16cdc6956f7dba342217babf2acdb4ff5e390bb4ae24c6d` |
| 6 | 2026-12-17T09:30:58.770+00:00 | sign | 1.00 | Verified | `76db2b740d0b654b81f19889df8894b2661d4efb64a37cdaedf5d2a7e650f5c1` |
| 7 | 2026-12-17T09:31:00.151+00:00 | enroll | — | Completed | — |
| 7 | 2026-12-17T09:31:00.157+00:00 | restore | — | Completed | — |
| 7 | 2026-12-17T09:31:00.265+00:00 | unlock | — | Verified | `1142bf0f99f2ee442feb708edf2befc3f6309044cfab0c9b5ef8f8502c51660f` |
| 7 | 2026-12-17T09:31:00.368+00:00 | sign | 1.00 | Verified | `3b845ab6c8ab92effc90a88b8e824eea2f6a3c6ce14e99809347db729b993d99` |
| 8 | 2026-12-17T09:31:01.757+00:00 | enroll | — | Completed | — |
| 8 | 2026-12-17T09:31:01.762+00:00 | restore | — | Completed | — |
| 8 | 2026-12-17T09:31:01.875+00:00 | unlock | — | Verified | `26c19d6a5798405380fd69b3d72f52ceb53113065c7ea5d58ff1994bd7252e91` |
| 8 | 2026-12-17T09:31:01.968+00:00 | sign | 1.00 | Verified | `1d79d675379159ce25b7767a2f589bc2480ed55dbfe0c844161b508c5bef21b5` |
| 9 | 2026-12-17T09:31:03.081+00:00 | enroll | — | Completed | — |
| 9 | 2026-12-17T09:31:03.086+00:00 | restore | — | Completed | — |
| 9 | 2026-12-17T09:31:03.163+00:00 | unlock | — | Verified | `63622cc4bb5c310dac156d92a310d4588f71aada7c99dfccad60af59c15dca68` |
| 9 | 2026-12-17T09:31:03.236+00:00 | sign | 1.00 | Verified | `79262ad6d1f91d9325ce2ad4237c7c62527e54a6c56b57575d5950aa724c06d5` |
| 10 | 2026-12-17T09:31:04.208+00:00 | enroll | — | Completed | — |
| 10 | 2026-12-17T09:31:04.213+00:00 | restore | — | Completed | — |
| 10 | 2026-12-17T09:31:04.268+00:00 | unlock | — | Refused (403) | — |
| 11 | 2026-12-17T09:31:05.226+00:00 | enroll | — | Completed | — |
| 11 | 2026-12-17T09:31:05.231+00:00 | restore | — | Completed | — |
| 11 | 2026-12-17T09:31:05.305+00:00 | unlock | — | Verified | `c7ce233564ffa786a330cd353f024751b961cd044dddafb7759dde5e80be7a52` |
| 11 | 2026-12-17T09:31:05.375+00:00 | sign | 1.00 | Verified | `abf452911c851ff93032901f75a692fb71f79351a6ee551d9625f76d9fe89b88` |
| 12 | 2026-12-17T09:31:06.349+00:00 | enroll | — | Completed | — |
| 12 | 2026-12-17T09:31:06.353+00:00 | restore | — | Completed | — |
| 12 | 2026-12-17T09:31:06.427+00:00 | unlock | — | Verified | `4c0d9f1934073ab24fa8579021f678016f99c2a0a64faa5c640f0ee0b53ca768` |
| 12 | 2026-12-17T09:31:06.497+00:00 | sign | 1.00 | Verified | `005e089ee396e0fbd973443c5aa9e56e408654754bc5e4bcaf987a91149a32c3` |
| 13 | 2026-12-17T09:31:07.890+00:00 | enroll | — | Completed | — |
| 13 | 2026-12-17T09:31:07.899+00:00 | restore | — | Completed | — |
| 13 | 2026-12-17T09:31:08.040+00:00 | unlock | — | Verified | `998a8c8d5c450a5004f482928dfad836f059e7990408ed83069860e16fbbd8e7` |
| 13 | 2026-12-17T09:31:08.182+00:00 | sign | 1.00 | Verified | `f7adca177a7930809d017fbd62f6bcce9963be79a118b7dbb8f57976298bea00` |
| 14 | 2026-12-17T09:31:09.577+00:00 | enroll | — | Completed | — |
| 14 | 2026-12-17T09:31:09.582+00:00 | restore | — | Completed | — |
| 14 | 2026-12-17T09:31:09.687+00:00 | unlock | — | Verified | `0fd5cc9eeea119b8d62f31fb4fca521015018c2bd822c9ac081dfbffc0011712` |
| 14 | 2026-12-17T09:31:09.789+00:00 | sign | 1.00 | Verified | `2972fb01985eadc3cdcb94e44a7b1f368234b8580f4daa8858886046b5d57a96` |
| 15 | 2026-12-17T09:31:11.038+00:00 | enroll | — | Completed | — |
| 15 | 2026-12-17T09:31:11.044+00:00 | restore | — | Completed | — |
| 15 | 2026-12-17T09:31:11.137+00:00 | unlock | — | Verified | `6f718cb431abd7461540d50620559621db1e161eef98bb17e8e437d08a3ec7bb` |
| 15 | 2026-12-17T09:31:11.222+00:00 | sign | 1.00 | Verified | `3ca486fca44c9662658e5bb932f30b8485d44e103f95130fdf7368a61d7dc396` |
| 16 | 2026-12-17T09:31:12.293+00:00 | enroll | — | Completed | — |
| 16 | 2026-12-17T09:31:12.297+00:00 | restore | — | Completed | — |
| 16 | 2026-12-17T09:31:12.358+00:00 | unlock | — | Refused (403) | — |
| 17 | 2026-12-17T09:31:13.554+00:00 | enroll | — | Completed | — |
| 17 | 2026-12-17T09:31:13.562+00:00 | restore | — | Completed | — |
| 17 | 2026-12-17T09:31:13.652+00:00 | unlock | — | Verified | `99f5a5cfd2d9ecdde5108f8bd82263e6f86119bcafd2977849a0885ce752ed87` |
| 17 | 2026-12-17T09:31:13.731+00:00 | sign | 1.00 | Verified | `7db9a051e8dabb1fccb925ff90297608de95ab1f73ac83332e2243562d9f3794` |
| 18 | 2026-12-17T09:31:14.787+00:00 | enroll | — | Completed | — |
| 18 | 2026-12-17T09:31:14.791+00:00 | restore | — | Completed | — |
| 18 | 2026-12-17T09:31:14.822+00:00 | unlock | — | Refused (422) | — |
| 19 | 2026-12-17T09:31:15.851+00:00 | enroll | — | Completed | — |
| 19 | 2026-12-17T09:31:15.856+00:00 | restore | — | Completed | — |
| 19 | 2026-12-17T09:31:15.935+00:00 | unlock | — | Verified | `015596f4f9f8ee7fe1122d0f0bd7eb5b2042b753b85ae792c0d95cf2628aa4f7` |
| 19 | 2026-12-17T09:31:16.013+00:00 | sign | 1.00 | Verified | `331a4421be032e5c0eb48fbf3ba8c65d839708e96621eb4f72a561649286013e` |
| 20 | 2026-12-17T09:31:17.280+00:00 | enroll | — | Completed | — |
| 20 | 2026-12-17T09:31:17.285+00:00 | restore | — | Completed | — |
| 20 | 2026-12-17T09:31:17.346+00:00 | unlock | — | Refused (403) | — |
| 21 | 2026-12-17T09:31:18.478+00:00 | enroll | — | Completed | — |
| 21 | 2026-12-17T09:31:18.483+00:00 | restore | — | Completed | — |
| 21 | 2026-12-17T09:31:18.566+00:00 | unlock | — | Verified | `94a1b3696bff257376a8e2a2cd35da5c3fa3d99cbd6d179fff5a3d22c1450c9d` |
| 21 | 2026-12-17T09:31:18.650+00:00 | sign | 1.00 | Verified | `efc39f3099215ad7d81a5ff4a7e557ec01e75e6490eddd79da8743e1430f8f20` |
| 22 | 2026-12-17T09:31:19.803+00:00 | enroll | — | Completed | — |
| 22 | 2026-12-17T09:31:19.808+00:00 | restore | — | Completed | — |
| 22 | 2026-12-17T09:31:19.894+00:00 | unlock | — | Verified | `b76066739aa24cfea7eb947aa4ad4f2b521eae65ae9ffa8f3e3fa68e31bf647f` |
| 22 | 2026-12-17T09:31:19.981+00:00 | sign | 1.00 | Verified | `aaaeed6fd93f39863f12179e5300142f859bafb0b0c17e83b512f688e5c997ee` |
| 23 | 2026-12-17T09:31:21.141+00:00 | enroll | — | Completed | — |
| 23 | 2026-12-17T09:31:21.146+00:00 | restore | — | Completed | — |
| 23 | 2026-12-17T09:31:21.234+00:00 | unlock | — | Verified | `32800d9028f3e8a9a1a0ac10338c24b085dfdcad7e7f082b55236148dc6ee9cc` |
| 23 | 2026-12-17T09:31:21.320+00:00 | sign | 1.00 | Verified | `2d2f6edec2c9ee010e777b878ec2013b5a2f7828e050a842e17fa2d166022413` |
| 24 | 2026-12-17T09:31:22.422+00:00 | enroll | — | Completed | — |
| 24 | 2026-12-17T09:31:22.427+00:00 | restore | — | Completed | — |
| 24 | 2026-12-17T09:31:22.509+00:00 | unlock | — | Verified | `6ed8947b1ea4776b3f6f3fa5b5cd9b9b8f53531bf3cf56b2b479f0b79befa4a4` |
| 24 | 2026-12-17T09:31:22.592+00:00 | sign | 1.00 | Verified | `c72b34bb9b49d838f86289aced3ebd140619a09dc4bc484fbdee396dfb1f2cea` |

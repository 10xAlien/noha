# Paired wallet transaction journal

17 December 2026 · UTC · local fixtures only. No Stellar network submissions, network fees, deposits or withdrawals. Each wallet starts with 500 simulated XLM. A verification on another isolated ledger leaves the wallet unchanged. The [58 historical testnet transactions](TRANSACTIONS.md) are a separate record.

## Verified payments

The contact list maps Ada to `GBP7H5KFQCF7ID6NCYR7UIO42X7B5C6QR56Q6YMV6ZBXO3LSAOCQFKB3` and Leo to `GA2OEIQ4MZJWE5JZW2NPOOIKCHJY3ZXBNPNZ5D5MEROPQ4HDHIW2GOFV`.

20 payments from public Muse recordings across 14 local sessions. Each digest identifies one signed instruction. A refusal has no successful payment digest.

| Time | Source and wearer | Recipient | XLM | Digest |
| --- | --- | --- | --- | --- |
| 20:54:52.395 | v6 · standalone host test 117 | Leo | 12.3456789 | 90b52ac6bdda2bc221f55e504c3932769409e4e72fbd446f63e0e40ab910063c |
| 20:58:07.517 | v6 · standalone host test 117 | Leo | 12.3456789 | 87140c7fffa300048b5f2f0536ba40ddc754c86b7e01a93bda6e99e6c8c63c39 |
| 21:00:21.489 | v6 · Chrome 117 | Ada | 25.00 | 845cc832c3cc9eda9907e46635298f5a24b98b227bbef093e188ff336f3fe410 |
| 21:06:10.971 | v6 · Chrome 117 and virtual passkey | Ada | 120.00 | d96a03af0b83494e014afa3d0eac1753f2430570c73362b2579b5b5400434d17 |
| 21:09:14.294 | v7 · API 117 · field | Leo | 2.50 | df9382a3b73e3b4d2b6293cdeb20e7fdd6d24ad314341db468a14cbbb62dc5a4 |
| 21:10:37.923 | v7 · API 117 · two dates | Leo | 2.50 | 28621cdac4f1f5c70e70b72293c578671f8b7e57d3d3baaa53cadf1ba651f919 |
| 21:10:39.418 | v7 · API 117 · two dates | Ada | 3.00 | da370f9f761bc19d9924743bc14c6342fb279d77fcf3f4fa9447054f954a9556 |
| 21:16:00.500 | v7 · Chrome 117 · two dates | Ada | 25.00 | 9b635fb4dc70569debfde6bdbceb6a336a19f000be1fe155f06bd99441860a1b |
| 21:16:08.484 | v7 · Chrome 117 · two dates | Ada | 2.00 | 3b88eec34347e852085dfb38bd2e610591d0a6daf72194cd5f6ba6edfaad5601 |
| 21:18:34.890 | v7 · Chrome 117 and virtual passkey | Ada | 120.00 | cd5d1c854bf77ac33e981da2a1cd19b4ea29cdf720dffbc37acd2ddfd9cc970a |
| 21:20:13.619 | v7 · Chrome 117 · mobile recheck | Ada | 25.00 | 9620d89ad733ddbb61915c7249e3fae8ea1679184bfac2181f6b032d3f59ec62 |
| 21:20:17.719 | v7 · Chrome 117 · mobile recheck | Ada | 2.00 | 44029cb3874c35677da702f52392e466382a64a3fed7eaecf7dc952edd097ff0 |
| 21:22:06.152 | v7 · API 101 · restore between dates | Leo | 2.50 | 69420f6e28d24206acc70fd2191b3cebc08418eb3d6bdb4a9612a82556aea820 |
| 21:22:07.894 | v7 · API 101 · restore between dates | Ada | 3.00 | 879e9b8a84b721fa1d78826f10849020a700462a8ec2a162404337a083b4e507 |
| 21:22:16.315 | v7 · API 117 · restore between dates | Leo | 2.50 | 4dad8f27e17ff7d5905ebb17788d632c5ae900196fc4a17901fec53ecd70c11b |
| 21:22:17.836 | v7 · API 117 · restore between dates | Ada | 3.00 | f82f283e6eedc71be6c4510dc7fce8fdda415f35529fade67f8472ff0f5da149 |
| 21:22:26.443 | v7 · API 123 · restore between dates | Leo | 2.50 | d536e2bfea9153734804439f61106dfca785c7e2d1827cbb2763641cff5a0f07 |
| 21:22:28.928 | v7 · API 123 · restore between dates | Ada | 3.00 | 92e439c8947c292db33b58eca69ec3fc57abb3921393004784e3c3686aab1f4d |
| 21:24:44.073 | v7 · Chrome 123 · two dates | Ada | 25.00 | 9ad279c038d790e4411893caca999654025e13a81641a65f50c12baa3a6c13cb |
| 21:24:50.197 | v7 · Chrome 123 · two dates | Ada | 2.00 | c150ad214100679c347369461856fc9215999f242f9aa432ef32ddfae5ce181d |

The [paired flow](UNIFIED_WALLET.md) exercises Field A and B, recovery and Lab 2 A and B. The 25 and 2 XLM Chrome payments left 473 XLM per two-date wallet. Freeze cancelled an 86 XLM request without debiting it. Each 120 XLM check refused the first attempt and verified a fresh virtual passkey assertion. The API runs used 2.50 XLM to Leo and 3 XLM to Ada. A wrong-wearer attempt returned 403. A mismatched return visit returned 422.

## Authorization timelines

Each section names its local Markdown file under `.cache/replay-transactions/`, `.cache/unified/v7/` or `.cache/guarded/muse/`. The first Chrome run reached unlock and stopped before payment when the paired receipt could not download. Subsequent runs verified the downloaded receipts.

### v6 · standalone host test 117 · `976eedfad3c8b22db44434e1db54bd67.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T20:54:48.721+00:00 | enroll | — | Completed | — |
| 2026-12-17T20:54:50.295+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T20:54:51.677+00:00 | unlock | — | Verified | 1ba9ad90056a0975749e1e4068f974943dada62f88a9f62e5e9bd81e679efb1b |
| 2026-12-17T20:54:52.395+00:00 | sign | 12.3456789 | Verified | 90b52ac6bdda2bc221f55e504c3932769409e4e72fbd446f63e0e40ab910063c |

### v6 · Chrome 117 · stopped at receipt download · `94378b092a60d431a4889597b06b7d70.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T20:57:33.028+00:00 | enroll | — | Completed | — |
| 2026-12-17T20:57:34.710+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T20:57:39.008+00:00 | unlock | — | Verified | 35a03f25c184906d8e2c2e9752e1eda484476ee0a0b7836ad13f8bff4bad3ec1 |

### v6 · standalone host test 117 · `115c9bf42a4c0c596c7b5fae5e48b7b0.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T20:58:04.495+00:00 | enroll | — | Completed | — |
| 2026-12-17T20:58:05.840+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T20:58:06.845+00:00 | unlock | — | Verified | 5f1a8baa09a16dda139932d821453a861ac5a47290c278ccf225b498c16aac9d |
| 2026-12-17T20:58:07.517+00:00 | sign | 12.3456789 | Verified | 87140c7fffa300048b5f2f0536ba40ddc754c86b7e01a93bda6e99e6c8c63c39 |

### v6 · Chrome 117 · `c84e96c593ca15a8bbb6831bdf49c6dd.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:00:12.760+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:00:14.741+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T21:00:18.420+00:00 | unlock | — | Verified | e639c206877d37a7f61795877d423f6e38cb27d54b546f5426cb1b00acf03000 |
| 2026-12-17T21:00:21.489+00:00 | sign | 25.00 | Verified | 845cc832c3cc9eda9907e46635298f5a24b98b227bbef093e188ff336f3fe410 |

### v6 · Chrome 117 and virtual passkey · `85381edcb737cf434215fab4db51586c.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:06:01.977+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:06:04.774+00:00 | unlock | — | Verified | 469ce14f9b39dbf8bda983d9462b203a923013309c6cb400077574d6e9d5fd6b |
| 2026-12-17T21:06:08.469+00:00 | register | — | Completed | — |
| 2026-12-17T21:06:08.503+00:00 | sign | 120.00 | Refused (403) | — |
| 2026-12-17T21:06:10.971+00:00 | sign | 120.00 | Verified | d96a03af0b83494e014afa3d0eac1753f2430570c73362b2579b5b5400434d17 |

### v7 · API 117 · field · `f329d30286315d2bdf4ef2000a950560.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:09:06.872+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:09:07.917+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T21:09:11.157+00:00 | unlock | — | Verified | ec3ea2d6074cac98c62fed5759749a95e8e7d1b6f3307d3f8b131e23a505c774 |
| 2026-12-17T21:09:12.427+00:00 | sign | 2.50 | Refused (403) | — |
| 2026-12-17T21:09:12.428+00:00 | restore | — | Completed | — |
| 2026-12-17T21:09:13.558+00:00 | unlock | — | Verified | 6e8acbf581d21a8d797b749d384ce59759f6d2e39841102f4e84a1b45a9d6389 |
| 2026-12-17T21:09:14.294+00:00 | sign | 2.50 | Verified | df9382a3b73e3b4d2b6293cdeb20e7fdd6d24ad314341db468a14cbbb62dc5a4 |

### v7 · API 117 · two dates · `61069b0169ac0aa93510c47e1316d806.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:10:31.175+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:10:32.255+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T21:10:35.127+00:00 | unlock | — | Verified | 33cae8291930ed945e579f5ff150b9d02b148e7f2177456e3e2e8a65038d11d8 |
| 2026-12-17T21:10:36.292+00:00 | sign | 2.50 | Refused (403) | — |
| 2026-12-17T21:10:36.293+00:00 | restore | — | Completed | — |
| 2026-12-17T21:10:37.277+00:00 | unlock | — | Verified | 03b75c6d2eea05592bc19671c5438a0306221717174804b9fae7a8469c32927c |
| 2026-12-17T21:10:37.923+00:00 | sign | 2.50 | Verified | 28621cdac4f1f5c70e70b72293c578671f8b7e57d3d3baaa53cadf1ba651f919 |
| 2026-12-17T21:10:38.899+00:00 | unlock | — | Verified | 949d814c1c9a7f79697cb599b9027a3cf6ed1a97d8649aa211f1bd3a8d48b61f |
| 2026-12-17T21:10:38.900+00:00 | sign | 2.50 | Refused (422) | — |
| 2026-12-17T21:10:39.418+00:00 | sign | 3.00 | Verified | da370f9f761bc19d9924743bc14c6342fb279d77fcf3f4fa9447054f954a9556 |

### v7 · Chrome 117 · two dates · `0468f7c5e6f998abe4466ac203586667.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:15:40.857+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:15:43.430+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T21:15:54.237+00:00 | unlock | — | Verified | 2de45c58acbb4d737b68eeae3c77d14c7b2e70dcc86d6f1420fc47e07a4ad89c |
| 2026-12-17T21:16:00.500+00:00 | sign | 25.00 | Verified | 9b635fb4dc70569debfde6bdbceb6a336a19f000be1fe155f06bd99441860a1b |
| 2026-12-17T21:16:04.000+00:00 | freeze | 86.00 | Completed | — |
| 2026-12-17T21:16:04.660+00:00 | restore | — | Completed | — |
| 2026-12-17T21:16:07.185+00:00 | unlock | — | Verified | 41ba562a14a8bbefaaa35da0d34c080394a420986125ef206c403de7f39fd979 |
| 2026-12-17T21:16:07.319+00:00 | resume | — | Completed | — |
| 2026-12-17T21:16:08.484+00:00 | sign | 2.00 | Verified | 3b88eec34347e852085dfb38bd2e610591d0a6daf72194cd5f6ba6edfaad5601 |

### v7 · Chrome 117 and virtual passkey · `32c23c243e3c29ceae6c4e4d3dd23ff9.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:18:25.324+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:18:29.003+00:00 | unlock | — | Verified | 7a111b16e5667c6102c842558c29c2bb84efca6c3b3c86f0429c9f5de0d110ea |
| 2026-12-17T21:18:32.050+00:00 | register | — | Completed | — |
| 2026-12-17T21:18:32.170+00:00 | sign | 120.00 | Refused (403) | — |
| 2026-12-17T21:18:34.890+00:00 | sign | 120.00 | Verified | cd5d1c854bf77ac33e981da2a1cd19b4ea29cdf720dffbc37acd2ddfd9cc970a |

### v7 · Chrome 117 · mobile recheck · `afeac207e0c2ad76b27b53ed8b372c18.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:19:59.086+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:20:02.791+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T21:20:09.814+00:00 | unlock | — | Verified | 50454333a7124565c960f9da65c3a539606b1604cfa91f601fe9a5032b92a7aa |
| 2026-12-17T21:20:13.619+00:00 | sign | 25.00 | Verified | 9620d89ad733ddbb61915c7249e3fae8ea1679184bfac2181f6b032d3f59ec62 |
| 2026-12-17T21:20:14.590+00:00 | freeze | 86.00 | Completed | — |
| 2026-12-17T21:20:15.255+00:00 | restore | — | Completed | — |
| 2026-12-17T21:20:16.360+00:00 | unlock | — | Verified | 8bebddd7da759dd2d6ed7a44caa5e3a59611e698f350a1da0f2f5d6e242ee0df |
| 2026-12-17T21:20:16.840+00:00 | resume | — | Completed | — |
| 2026-12-17T21:20:17.719+00:00 | sign | 2.00 | Verified | 44029cb3874c35677da702f52392e466382a64a3fed7eaecf7dc952edd097ff0 |

### v7 · API 101 · restore between dates · `7a976a5a6484d2cf37b749ac16b8320f.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:21:59.513+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:22:00.595+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T21:22:03.470+00:00 | unlock | — | Verified | c38797046b6704eb63f978e88bcdaa8fececfac5c5c47922fa5b7573192a8e24 |
| 2026-12-17T21:22:04.529+00:00 | sign | 2.50 | Refused (403) | — |
| 2026-12-17T21:22:04.530+00:00 | restore | — | Completed | — |
| 2026-12-17T21:22:05.591+00:00 | unlock | — | Verified | 479d7c894beae4fb0f082896477f86f186d692fd08ac51dc394055f5037c9ccb |
| 2026-12-17T21:22:06.152+00:00 | sign | 2.50 | Verified | 69420f6e28d24206acc70fd2191b3cebc08418eb3d6bdb4a9612a82556aea820 |
| 2026-12-17T21:22:06.153+00:00 | restore | — | Completed | — |
| 2026-12-17T21:22:07.274+00:00 | unlock | — | Verified | 5553b92bae7299ad2421728dc1da56b3526ec73a0200e5b2bcf51a8e43936b7d |
| 2026-12-17T21:22:07.274+00:00 | sign | 2.50 | Refused (422) | — |
| 2026-12-17T21:22:07.894+00:00 | sign | 3.00 | Verified | 879e9b8a84b721fa1d78826f10849020a700462a8ec2a162404337a083b4e507 |

### v7 · API 117 · restore between dates · `5fdc595b4c70a386159789ee10352fd5.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:22:09.526+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:22:10.743+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T21:22:12.533+00:00 | unlock | — | Verified | ac163cb2ee8dbe4e0a472686b1265aae0485b8b9fb46559e4c1207aed612f3f8 |
| 2026-12-17T21:22:13.739+00:00 | sign | 2.50 | Refused (403) | — |
| 2026-12-17T21:22:13.740+00:00 | restore | — | Completed | — |
| 2026-12-17T21:22:15.413+00:00 | unlock | — | Verified | fc5d46216a7458642b011a91a944f9f5118ccc9c8928c4a83c719e5840ecc2b5 |
| 2026-12-17T21:22:16.315+00:00 | sign | 2.50 | Verified | 4dad8f27e17ff7d5905ebb17788d632c5ae900196fc4a17901fec53ecd70c11b |
| 2026-12-17T21:22:16.315+00:00 | restore | — | Completed | — |
| 2026-12-17T21:22:17.321+00:00 | unlock | — | Verified | b2227da60c2516086de006c79e1a05fafd7598e9a22cd21cb09c6e5143a9384a |
| 2026-12-17T21:22:17.321+00:00 | sign | 2.50 | Refused (422) | — |
| 2026-12-17T21:22:17.836+00:00 | sign | 3.00 | Verified | f82f283e6eedc71be6c4510dc7fce8fdda415f35529fade67f8472ff0f5da149 |

### v7 · API 123 · restore between dates · `8197c371f2b1987daca89c55975b4e27.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:22:19.790+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:22:21.324+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T21:22:22.517+00:00 | unlock | — | Verified | 1ebbcd48fb3ba7cb47b28f2035da88c8048ba3623c291232837cb440a35ce74c |
| 2026-12-17T21:22:24.270+00:00 | sign | 2.50 | Refused (403) | — |
| 2026-12-17T21:22:24.272+00:00 | restore | — | Completed | — |
| 2026-12-17T21:22:25.507+00:00 | unlock | — | Verified | efb0cf260d5c8b2a7ab12841a9018c37167f91df9fcae3532b7d4da6a5a99034 |
| 2026-12-17T21:22:26.443+00:00 | sign | 2.50 | Verified | d536e2bfea9153734804439f61106dfca785c7e2d1827cbb2763641cff5a0f07 |
| 2026-12-17T21:22:26.445+00:00 | restore | — | Completed | — |
| 2026-12-17T21:22:28.310+00:00 | unlock | — | Verified | 2ed9dc9e82046819bc186746af598585417444f3b207d6070714a94269967f63 |
| 2026-12-17T21:22:28.312+00:00 | sign | 2.50 | Refused (422) | — |
| 2026-12-17T21:22:28.928+00:00 | sign | 3.00 | Verified | 92e439c8947c292db33b58eca69ec3fc57abb3921393004784e3c3686aab1f4d |

### v7 · Chrome 123 · two dates · `7b4dd34c33a83f071b2c2e96f3f3d1c0.md`

| UTC | Operation | XLM | Outcome | Digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T21:24:31.149+00:00 | enroll | — | Completed | — |
| 2026-12-17T21:24:33.374+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T21:24:37.250+00:00 | unlock | — | Verified | f9baedfca93c6988d761c4b032985e7603a77534055ab99c30521cfbd7411846 |
| 2026-12-17T21:24:44.073+00:00 | sign | 25.00 | Verified | 9ad279c038d790e4411893caca999654025e13a81641a65f50c12baa3a6c13cb |
| 2026-12-17T21:24:46.260+00:00 | freeze | 86.00 | Completed | — |
| 2026-12-17T21:24:47.113+00:00 | restore | — | Completed | — |
| 2026-12-17T21:24:49.082+00:00 | unlock | — | Verified | adc1b767b348a4cafe43a7577b335e22011e8ec1dd87d1fa82f1a254ee06adcb |
| 2026-12-17T21:24:49.241+00:00 | resume | — | Completed | — |
| 2026-12-17T21:24:50.197+00:00 | sign | 2.00 | Verified | c150ad214100679c347369461856fc9215999f242f9aa432ef32ddfae5ce181d |

## Other test records

- [Every Guarded host action](UNIFIED_HOST.md) includes the independent rechecks, altered amounts, missing and expired heartbeats, duplicate controls and unavailable host fixtures.
- [Compiled lifecycle drill](GUARDED_LOCAL.md#recovery-and-revocation-drill) covers 37 local contract calls with software factors.
- [Protected archive recovery](PORTABLE_TRANSACTIONS.md) records the payment, revocation, deletion and restore exercises.
- [Browser and test fixtures](UNIFIED_FIXTURES.md) records the in-memory UI transfers, synthetic headset reviews and payment attempts from retained automated test journals.
- [Muse v7 measurements](../ml/MUSE_V7.md) and [wake screening](../ml/AWAKE.md) used challenge signatures or signal checks only. Neither evaluator initiated payments.

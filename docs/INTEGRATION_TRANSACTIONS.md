# Local browser and integration transactions · 17 December 2026

The [Stellar ledger](TRANSACTIONS.md) records all 58 network transactions, including every fee, funding transaction and rejected control. This log covers the local runs during the wearable, wake and Stellar integration work. Times are UTC. Each new browser run starts with an isolated wallet. Public recording challenges identify the signed instruction by digest. No row below moves ledger funds.

## Replay wallets

### Muse onboarding and testnet review

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T12:43:17.037+00:00 | enroll | — | Completed | — |
| 2026-12-17T12:43:17.309+00:00 | restore | — | Completed | — |
| 2026-12-17T12:43:19.726+00:00 | unlock | — | Verified | acf02b9e029e80e788d207751f17503e377a507a035f7f31028909907639059d |
| 2026-12-17T12:43:21.683+00:00 | lock | — | Completed | — |
| 2026-12-17T12:43:23.503+00:00 | unlock | — | Verified | be4a801d2bd087b3238340b6d6c1e22e6bdb7c39825e2915fa53e9b82f08709f |

### Muse v3 browser setup for 0.25 test XLM

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T12:46:34.106+00:00 | enroll | — | Completed | — |
| 2026-12-17T12:46:34.410+00:00 | restore | — | Completed | — |
| 2026-12-17T12:46:36.742+00:00 | unlock | — | Verified | aa73ce2e4d4b200ed84db5d9378b5c7890b95b645c527aed303dfb4eb9791924 |

### Muse v3 backup and return

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T12:49:30.230+00:00 | enroll | — | Completed | — |
| 2026-12-17T12:49:31.024+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T12:49:33.136+00:00 | unlock | — | Verified | 4c8bef3783793b301d5620e03e2df8b5ca4c7be667bd5b8871cabf12e5574c3a |
| 2026-12-17T12:49:34.385+00:00 | sign | 25.00 | Verified | 8a5a6a9983c927fa57c18ed14b420a43caa4f8481ca29253e27b7bed9b7391fd |
| 2026-12-17T12:49:35.414+00:00 | restore | — | Completed | — |
| 2026-12-17T12:49:35.795+00:00 | unlock | — | Verified | 486362f6fe420bb2606b5c6a05f1cb3b828ce2e02237bf2055f75038258abe35 |
| 2026-12-17T12:49:36.910+00:00 | sign | 2.00 | Verified | 868ce164aafc685bf4ac07b75092e6ba7eca49887734906357456fa864490300 |
| 2026-12-17T12:49:37.831+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T12:49:37.913+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T12:49:38.013+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T12:49:38.246+00:00 | export | — | Completed | — |
| 2026-12-17T12:49:38.396+00:00 | erase | — | Completed | — |
| 2026-12-17T12:49:38.529+00:00 | import | — | Completed | — |
| 2026-12-17T12:49:38.943+00:00 | unlock | — | Verified | 8fc5c0b8fa0b69bb623b2d35f3ed9bad1b0a4e8a6faf03efc2dc437439b96ae0 |

### Lab replay with two factors

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:02:40.400+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:02:41.210+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T13:02:53.179+00:00 | unlock | — | Verified | 8ebf438eddbf8e31fde5e97c82df46d6c6a476fd540df15e78cb9b41e8d07d01 |
| 2026-12-17T13:02:54.591+00:00 | sign | 25.00 | Verified | 599e22768bfc7cab1f8cfc92b78d7af538cd3e4bc6000407ad509ee5fb50b8d3 |
| 2026-12-17T13:02:58.775+00:00 | restore | — | Completed | — |
| 2026-12-17T13:03:02.023+00:00 | unlock | — | Verified | c0056d0eb81ade370948900b4f8d688cbd396b5637848ee74f4c75576d5d623c |
| 2026-12-17T13:03:04.875+00:00 | register | — | Completed | — |
| 2026-12-17T13:03:05.154+00:00 | sign | 120.00 | Refused (403) | — |
| 2026-12-17T13:03:07.627+00:00 | sign | 120.00 | Verified | 53aca95a738c315f075c186af72b574de0c8e0cfe473c2701fd436dea074e572 |
| 2026-12-17T13:03:20.954+00:00 | reissue | — | Verified | 26cfb6d29b0f634da89150da63e4426a6c2d7dfa99ae54f7a5a5565c9517df9c |
| 2026-12-17T13:03:24.354+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:03:25.822+00:00 | unlock | — | Verified | 6a0cc284787eda749313a9f0a1c15a4340090f8723f1d361163402c6fe267fc8 |
| 2026-12-17T13:03:26.660+00:00 | agent | 86.00 | Verified | aaed73c7464658d03204ebdfc41f5995e2871175cbb5ae6734f655e8e928c252 |
| 2026-12-17T13:03:28.535+00:00 | lock | — | Completed | — |

### Muse v4 backup and return

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:05:04.081+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:05:05.074+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T13:05:07.731+00:00 | unlock | — | Verified | fc243ebb955ba9ba4766f4e12eb603b9fb3818ddef4febcf8f721ef3bd64ae42 |
| 2026-12-17T13:05:09.391+00:00 | sign | 25.00 | Verified | 9d27267bf629de235cad3a54d326a5fb7d73d7bf624de2bb6b48d09b815218ea |
| 2026-12-17T13:05:10.603+00:00 | restore | — | Completed | — |
| 2026-12-17T13:05:11.094+00:00 | unlock | — | Verified | e75059f84fadcabd47586d24f494977a71ec67b4064d52018a499215f4cc3f2d |
| 2026-12-17T13:05:12.189+00:00 | sign | 2.00 | Verified | b9c751b6a46ef41e856f7c4e4e2a357bc6786a1756dbcbccde3bb20fec7b7716 |
| 2026-12-17T13:05:13.550+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T13:05:13.667+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T13:05:13.763+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T13:05:14.146+00:00 | export | — | Completed | — |
| 2026-12-17T13:05:14.346+00:00 | erase | — | Completed | — |
| 2026-12-17T13:05:14.536+00:00 | import | — | Completed | — |
| 2026-12-17T13:05:15.489+00:00 | unlock | — | Verified | 662359a67d15749de15e5098572934f5f9f819baac632b5aca32ba6cea55d868 |

### Lab replay with two factors, second run

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:07:15.554+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:07:16.199+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T13:07:32.174+00:00 | unlock | — | Verified | 2f0540f560bd2f1f35d3315ff8b137c23632a6405b8c977263ce2def0bf0162b |
| 2026-12-17T13:07:34.705+00:00 | sign | 25.00 | Verified | 42109349ce5eb6ba8bac6d279336de2a03c81a0ebb1a831faa130a03c526eb79 |
| 2026-12-17T13:07:36.789+00:00 | restore | — | Completed | — |
| 2026-12-17T13:07:37.182+00:00 | unlock | — | Verified | 7def918ee5a048ff28d09f5dcca7593da86b1111c2728665e7622b02867026ed |
| 2026-12-17T13:07:37.993+00:00 | register | — | Completed | — |
| 2026-12-17T13:07:38.041+00:00 | sign | 120.00 | Refused (403) | — |
| 2026-12-17T13:07:38.911+00:00 | sign | 120.00 | Verified | 81e0fe692a97d25c412c7f43f8d499edbf13baed00dfa035102d68fda78347b7 |
| 2026-12-17T13:07:42.440+00:00 | reissue | — | Verified | 638782b7aff019b1ae7a1accb53d8efe24001689aa71eb55bf03bcf4e8aa225c |
| 2026-12-17T13:07:43.800+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:07:45.014+00:00 | unlock | — | Verified | 5131d37da150043561f2bf57cf3bf24d5975a2df13eb20df28628c222284c660 |
| 2026-12-17T13:07:45.471+00:00 | agent | 86.00 | Verified | 8c020d63a49f99fe538b6b140c846a7182d68d34a855bb0193a2dd85705eec42 |
| 2026-12-17T13:07:45.971+00:00 | lock | — | Completed | — |

### Muse v4 browser setup for 0.10 test XLM

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:07:55.785+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:07:56.068+00:00 | restore | — | Completed | — |
| 2026-12-17T13:08:00.675+00:00 | unlock | — | Verified | 9234f25c6ca189603accda100a2ebb6630512e672c1f02d03c495ef0daf77584 |

### Muse v3.1 backup and return

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:11:33.654+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:11:34.493+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T13:11:36.874+00:00 | unlock | — | Verified | 825b84cc27f8f226b645f9f971c9b1e1555d361e5b73dc0e33d8cabef6be013b |
| 2026-12-17T13:11:39.480+00:00 | sign | 25.00 | Verified | 075ed012731c9c8ca6ac0e6a05148dedfdfe331d4d05c9c23e8f2fbc183b0511 |
| 2026-12-17T13:11:40.737+00:00 | restore | — | Completed | — |
| 2026-12-17T13:11:41.171+00:00 | unlock | — | Verified | e7c77e0b51eec1e70ec93b4aa1646307eb1f57fb54b739d6db0e862a464f264c |
| 2026-12-17T13:11:42.414+00:00 | sign | 2.00 | Verified | 20b321268afb0a873aa41ab321f03c5edf0191ec7d188cc50b28445c82efa7ed |
| 2026-12-17T13:11:43.387+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T13:11:43.471+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T13:11:43.571+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T13:11:43.835+00:00 | export | — | Completed | — |
| 2026-12-17T13:11:43.985+00:00 | erase | — | Completed | — |
| 2026-12-17T13:11:44.120+00:00 | import | — | Completed | — |
| 2026-12-17T13:11:44.635+00:00 | unlock | — | Verified | 82867fe13e1a296cc98449163a355dda8e555b04f5ae819a8a54cc3c490749ca |

### Muse v4 backup and return, second run

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:12:18.942+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:12:20.068+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T13:12:26.037+00:00 | unlock | — | Verified | 9bff29512f491ed4a441c09af8600dd4cf666e4d41d8cab6e14216cdbf8b6244 |
| 2026-12-17T13:12:28.595+00:00 | sign | 25.00 | Verified | abe161270e57502f1ddd0163c31be8c1fe6befdf0722497c586974468652797a |
| 2026-12-17T13:12:30.066+00:00 | restore | — | Completed | — |
| 2026-12-17T13:12:30.750+00:00 | unlock | — | Verified | c25b8fcde0d304bb69bef53efc958a938ff1010f501b7e4201e9a7599972775f |
| 2026-12-17T13:12:32.028+00:00 | sign | 2.00 | Verified | 2c0efb905d70f9e6933ffd06b7334025317e6eb03e6f80720e3f70175c9dca1b |
| 2026-12-17T13:12:33.580+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T13:12:33.679+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T13:12:33.778+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T13:12:34.130+00:00 | export | — | Completed | — |
| 2026-12-17T13:12:34.314+00:00 | erase | — | Completed | — |
| 2026-12-17T13:12:34.463+00:00 | import | — | Completed | — |
| 2026-12-17T13:12:35.093+00:00 | unlock | — | Verified | 04e614c685102d50fde3afb726d5acb363f7330dcdfbd9f7110ffa313e088eb2 |

### Lab replay onboarding and review

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:13:08.312+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:13:08.784+00:00 | restore | — | Completed | — |
| 2026-12-17T13:13:12.727+00:00 | unlock | — | Verified | a03d1920fcd7e302840b7046d70cf5554eda55f928ea3615acbfc255a766a82e |
| 2026-12-17T13:13:15.336+00:00 | lock | — | Completed | — |
| 2026-12-17T13:13:16.327+00:00 | unlock | — | Verified | 2c84cd83144b55d62f0cea1b2faba592404715feaf26381c3284fd3b03732fc7 |

### Lab replay up to the replacement UI check

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:13:41.046+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:13:41.568+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T13:13:44.801+00:00 | unlock | — | Verified | a2b7a894ceb004e894beef870eaa307825df3531ae24afef95620f46cde63e3e |
| 2026-12-17T13:13:45.820+00:00 | sign | 25.00 | Verified | 77f1875bc4f0fe169c5cbf7ac38938f315f5b1964764fc0a0df6e800548a2fe4 |
| 2026-12-17T13:13:46.986+00:00 | restore | — | Completed | — |
| 2026-12-17T13:13:47.150+00:00 | unlock | — | Verified | 46c7cde7d87a7a2dcd5314a073f528256e297f574b67e3446d974de951250471 |
| 2026-12-17T13:13:47.759+00:00 | register | — | Completed | — |
| 2026-12-17T13:13:47.806+00:00 | sign | 120.00 | Refused (403) | — |
| 2026-12-17T13:13:48.428+00:00 | sign | 120.00 | Verified | 2b5135dfb9782e7e8edfbf927e5012dd1b41cfa0e4fa1616e95d66c805755341 |
| 2026-12-17T13:13:50.679+00:00 | reissue | — | Verified | 75de2519c3b179bb0b9d7e751c6167bf9d3073eee17f660553d5c3fa602e188e |

### Lab replay with locked replacement protection

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:16:05.057+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:16:06.267+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T13:16:14.753+00:00 | unlock | — | Verified | a48512786b9324163002ee17904fa5b1e9f611ed94343bf773a9e140b7cfaac9 |
| 2026-12-17T13:16:15.744+00:00 | sign | 25.00 | Verified | d4ede858be6a4baa596090c1e12690f4ffcdc21e6c6467fb9743f39f2723ec41 |
| 2026-12-17T13:16:18.730+00:00 | restore | — | Completed | — |
| 2026-12-17T13:16:19.699+00:00 | unlock | — | Verified | c7e23402d67ce3333d9ee79f8d54be12c28228863891e70f450d113e80b17289 |
| 2026-12-17T13:16:21.288+00:00 | register | — | Completed | — |
| 2026-12-17T13:16:21.440+00:00 | sign | 120.00 | Refused (403) | — |
| 2026-12-17T13:16:22.441+00:00 | sign | 120.00 | Verified | f62a18be712557a2bd369a6663a4370c1edb19e5289ec6267791b7ed222f1661 |
| 2026-12-17T13:16:25.977+00:00 | reissue | — | Verified | 696733fcb50179b5c4bdd8b8654c8cf1ab0d2c5de276f32b0e7c03d8c71bcf64 |
| 2026-12-17T13:16:26.475+00:00 | unlock | — | Verified | cb5f338ef56026272a8a4c063648c360b2f1cad8a62c7bd1b5369ce6505b3461 |
| 2026-12-17T13:16:27.719+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:16:28.455+00:00 | unlock | — | Verified | 1244d8bb513b0fc775c17f251f095c9d323059faa0275355fac9339bc087bb1d |
| 2026-12-17T13:16:28.824+00:00 | agent | 86.00 | Verified | 4839a55c5e38e1ede90f14ba713d2d8b41b7da0e269b49442da3e1dc1ac63121 |
| 2026-12-17T13:16:29.184+00:00 | lock | — | Completed | — |

### Muse v4 review and testnet label check

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:31:26.404+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:31:26.663+00:00 | restore | — | Completed | — |
| 2026-12-17T13:31:29.687+00:00 | unlock | — | Verified | fbf2641749df18ee97d8ba5cd2a60a90b4645da8c9d6a0955c93e1c5b6705e40 |
| 2026-12-17T13:31:32.428+00:00 | lock | — | Completed | — |
| 2026-12-17T13:31:33.696+00:00 | unlock | — | Verified | 1e745610d686bac2afa0388cd951682f7590d7792fdff98c95b817cc7f142261 |

### Muse v3.1 local mode and backup check

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T13:32:02.744+00:00 | enroll | — | Completed | — |
| 2026-12-17T13:32:03.304+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T13:32:05.611+00:00 | unlock | — | Verified | deca86f6555ddc4fdd9a3fd00c45cda7686a6162c346907def25dd6ae273bb0e |
| 2026-12-17T13:32:06.964+00:00 | sign | 25.00 | Verified | ecc8376e86ceb4dccf9b39dcbcc4be8d9e1f1cfbccf930a23dc774f05bbb33e8 |
| 2026-12-17T13:32:08.083+00:00 | restore | — | Completed | — |
| 2026-12-17T13:32:08.586+00:00 | unlock | — | Verified | e5e923d043a82030798002ee588af833c5b112d242f997f5d1f1e225cf05d914 |
| 2026-12-17T13:32:09.943+00:00 | sign | 2.00 | Verified | 02341834a1a7463573d721c0f7c81267fe7846039fb794cc74e28d6c141a9991 |
| 2026-12-17T13:32:10.667+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T13:32:10.766+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T13:32:10.864+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T13:32:11.132+00:00 | export | — | Completed | — |
| 2026-12-17T13:32:11.314+00:00 | erase | — | Completed | — |
| 2026-12-17T13:32:11.446+00:00 | import | — | Completed | — |
| 2026-12-17T13:32:11.951+00:00 | unlock | — | Verified | d5e64a36d67d5b2b385afde716baa80d8fa66f74a14e291fb4ebffea6100cd46 |

## Mock server

Wallet history from the simulated browser runs. Each refusal leaves the simulated balance unchanged.

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T13:00:07.788Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T13:01:06.815Z | mock-agent-32 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T13:01:09.225Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |
| 2026-12-17T13:17:23.117Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T13:18:17.003Z | mock-agent-32 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T13:18:18.956Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |
| 2026-12-17T13:23:08.254Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T13:23:59.118Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |
| 2026-12-17T13:24:08.454Z | mock-agent-32 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T13:24:11.845Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |

## Isolated static demo

Each viewport refused an incorrect owner, locked on removal, required another unlock, approved one payment, then revoked the simulated agent.

| UTC | Viewport | Activity | Party | Amount | Balance |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T12:56:04.670Z | 1440 px | Mock browser payment | Ada | 25.00 XLM | 475.00 XLM |
| 2026-12-17T12:56:06.429Z | 390 px | Mock browser payment | Ada | 25.00 XLM | 475.00 XLM |
| 2026-12-17T13:12:27.635Z | 1440 px | Mock browser payment | Ada | 25.00 XLM | 475.00 XLM |
| 2026-12-17T13:12:30.662Z | 390 px | Mock browser payment | Ada | 25.00 XLM | 475.00 XLM |
| 2026-12-17T13:16:05.421Z | 1440 px | Mock browser payment | Ada | 25.00 XLM | 475.00 XLM |
| 2026-12-17T13:16:09.798Z | 390 px | Mock browser payment | Ada | 25.00 XLM | 475.00 XLM |
| 2026-12-17T13:23:08.591Z | 1440 px | Mock browser payment | Ada | 25.00 XLM | 475.00 XLM |
| 2026-12-17T13:23:11.492Z | 390 px | Mock browser payment | Ada | 25.00 XLM | 475.00 XLM |

## Deterministic fixtures

These tests recreate the same in-memory cases on each run. They have no transaction hashes. The benchmark challenges use random bytes and never request payments.

| Test | Instruction | Outcome |
| --- | --- | --- |
| [Headset API](../services/neuro/tests/test_live_api.py) | 1.00 local XLM to Ada | Synthetic identity and explicit confirmation verified the local signature. The wrong session, cancellation, expiry and duplicate confirmation created no second payment. |
| [Headset browser](../tests/live.spec.ts) | 1.00 simulated XLM to Ada | One mocked confirmation, then a second review cancelled on page exit. No signing key entered the browser. |
| [Agent](../tests/muse.spec.ts) | Deny 86.00 XLM, request 72.50 XLM, revoke | Both orders closed without spending. Each run appears above. |
| [Guarded host](../contracts/noha-guarded/src/test.rs) | Start at 500 units. Spend 5 as agent, revoke, spend 10 as owner | Incomplete administration and revoked agent calls were denied, including after the daily reset. Final balance 485 units. |
| [Guarded testnet simulation](../deployments/guarded.json) | 0.10 test XLM probe | The same signed simulation passed before revocation and failed afterward. Neither simulation submitted a transaction. |

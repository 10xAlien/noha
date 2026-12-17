# Muse v6 · Local verification journal · 17 December 2026

All rows describe local simulated balances. No XLM moved and no ledger received a submission. Each browser process uses a disposable vault. Times are UTC. Digests identify local authorization challenges. See [network receipts](TRANSACTIONS.md) for earlier testnet work.

The [model runs](../ml/MUSE_V6.md) use random offline challenges with no amount or payee. The offline hardware check sends no transactions. The headset browser tests use fixtures, including a local Ada review for 1.00 XLM. [Engine fixtures](MUSE_V6_FIXTURES.md) cover the test ledgers separately.

## Browser replays

Each Muse S example uses a distinct field reading for each step. A second participant must fail before the owner can unlock and sign. The first series tested the original scoring rule. The second series repeats the flow with the additional spectrum check. Each completed payment has a receipt verified against the original signer. The cap and Muse 2 regressions exercise additional backup and factor controls.

### Session 1 · Initial browser replay · Muse S · 117

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:38:29.021+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:38:31.280+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:38:35.167+00:00 | unlock | — | Verified | 006d75fe72fdfac32dff7f4ed51846443b8bf112fe82d14dd00bd6041880f742 |
| 2026-12-17T17:38:36.327+00:00 | sign | 25.00 | Verified | 6c5630174d61e646686c8e64498cc15e37fea0e87ab0df3b66e2af83b7b6591d |

### Session 2 · Original v6 · Muse S · 112

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:45:31.315+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:45:32.757+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:45:35.695+00:00 | unlock | — | Verified | a04b972eb1841673d41e0f941986bdc7ea73f2f5a193e3629f4c631905f84327 |
| 2026-12-17T17:45:37.221+00:00 | sign | 25.00 | Verified | 35f713a15712d86545dd3dd6c18b0a1f61f85cebc078ef3bfbcb08de6b50b675 |

### Session 3 · Original v6 · Muse S · 124

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:46:08.760+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:46:10.287+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:46:13.000+00:00 | unlock | — | Verified | 89f907f5f7e2a0376ce58fa78c0e184e47b7d65b102f86ae2357c96a6457122f |
| 2026-12-17T17:46:14.047+00:00 | sign | 25.00 | Verified | 3612fa04aa58ab302040ab9ec91537bd50b5df8426ffc45cf585d402891a84f1 |

### Session 4 · Original v6 · Muse S · 101

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:46:45.939+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:46:47.338+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:46:50.176+00:00 | unlock | — | Verified | efcb0cd4cd5c120f29270176ec3b307c33fbc88d097fe6dfbd2f85b9521a0080 |
| 2026-12-17T17:46:51.194+00:00 | sign | 25.00 | Verified | 0f38934210c4af0aa572f1cfea6d169a135bffd83d5e9416e75add549f94f622 |

### Session 5 · Original v6 · Muse S · 102

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:47:23.018+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:47:24.477+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:47:27.145+00:00 | unlock | — | Verified | 6844d568fe0ebcfa4a29fa8f108b87acd8f667cbbfffd31d616f3be8f259d9ad |
| 2026-12-17T17:47:28.263+00:00 | sign | 25.00 | Verified | c7cfb2377d283938495d9fddf2eb337689c270f019db2b1971fbf2b28f1f281e |

### Session 6 · Original v6 · Muse S · 108

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:47:59.724+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:48:01.024+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:48:03.956+00:00 | unlock | — | Verified | f8036d6afc6fecc962969415246bca2bb9fa66ab68931746dab426fd9c4181b8 |
| 2026-12-17T17:48:05.675+00:00 | sign | 25.00 | Verified | ed71010168c7dd551652f1e541a217cbc4d27880495b6556f8b69ed9572328cb |

### Session 7 · Original v6 · Muse S · 117

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:48:41.662+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:48:43.582+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:48:46.418+00:00 | unlock | — | Verified | dff3781e01b85fae728e561eb5361eefaa63b2f72a263e8c1de839ccbc2ddc1c |
| 2026-12-17T17:48:47.462+00:00 | sign | 25.00 | Verified | dd1ca161dcec2415f23c64313879ee07fe0dccc6104a0aeab52b3cc2ea3d5e32 |

### Session 8 · Muse 2 v5 · 12

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:51:12.930+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:51:13.894+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:51:17.191+00:00 | unlock | — | Verified | dee6e12e29639e9078b9ae3cda7f702a1970249b3c6babdbcc45e4ce0903299b |
| 2026-12-17T17:51:20.655+00:00 | sign | 25.00 | Verified | 45ec409ca66865ff782546704f5c4dbda62dd6ace48b87214ff67a3457818373 |
| 2026-12-17T17:51:23.165+00:00 | restore | — | Completed | — |
| 2026-12-17T17:51:24.319+00:00 | unlock | — | Verified | 155c5a9eb01c7de52c85342d9a4ff24f2189e7f1d483fa8cbeb1a9c66dcc88cc |
| 2026-12-17T17:51:25.046+00:00 | sign | 2.00 | Verified | 954e3da2a0428368bf298987990809b50860d50f905a75d182c4ba4cbc03542b |
| 2026-12-17T17:51:26.371+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T17:51:26.504+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T17:51:26.614+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T17:51:26.962+00:00 | export | — | Completed | — |
| 2026-12-17T17:51:27.163+00:00 | erase | — | Completed | — |
| 2026-12-17T17:51:27.632+00:00 | import | — | Completed | — |
| 2026-12-17T17:51:28.254+00:00 | unlock | — | Verified | 26c04b7ccae71e2d9ecb9ea2fc0cdf3ab5ee8d6c331c597e854578cc7ef225d4 |
| 2026-12-17T17:51:28.547+00:00 | lock | — | Completed | — |

### Session 9 · Guarded v6 · Muse S · 117

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:51:30.073+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:51:31.504+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:51:34.367+00:00 | unlock | — | Verified | 00766645d2bc77791249de3b570f25819eeaafe661f0fe69c8cdd25da2742d2f |
| 2026-12-17T17:51:35.513+00:00 | sign | 25.00 | Verified | 33a5a355f8e252afa63301d4c21a79ba638532eb9f9df125b09c717957e95ab7 |

### Session 10 · Guarded v6 · Muse S · 112

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:52:15.871+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:52:19.961+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:52:30.549+00:00 | unlock | — | Verified | 082059d3abd04201295f5cfc307afe487b4b23c4487af41ed5359b92df2ed26b |
| 2026-12-17T17:52:54.690+00:00 | sign | 25.00 | Verified | 46401c30c22292e06c138e6a36f38830b5545411e031e8d04ebc05e98704a6ff |

### Session 11 · Lab cap · backup and second factor

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:53:42.075+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:53:43.601+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:53:55.270+00:00 | unlock | — | Verified | 9c33d88a6d7ae8a74c4d356a4a7131dbab79dcba016a3b71feb6797cdafbdaee |
| 2026-12-17T17:53:59.290+00:00 | sign | 25.00 | Verified | 7f42f9cf996ae008982c35c00fd8d295faef2b2ead7a7acdfda37c8ed7d723ae |
| 2026-12-17T17:54:07.543+00:00 | restore | — | Completed | — |
| 2026-12-17T17:54:07.897+00:00 | unlock | — | Verified | 850a8a4fed171aad6c7dc82c94ec1043175f5644e5e23c405f65fcb1a4c91e98 |
| 2026-12-17T17:54:09.829+00:00 | register | — | Completed | — |
| 2026-12-17T17:54:09.949+00:00 | sign | 120.00 | Refused (403) | — |
| 2026-12-17T17:54:11.315+00:00 | sign | 120.00 | Verified | 75bb52dd92fe0da45678604901b19ff4e89956801ec62fb8c8599d9239551a33 |
| 2026-12-17T17:54:15.003+00:00 | reissue | — | Verified | c015ae2d574087ee7596bada35dd3617d3e85c883f75e706d1ca6e788543ebbe |
| 2026-12-17T17:54:16.393+00:00 | unlock | — | Verified | f874a83ba19cb52a48b51ae26f32fd4029830b5109789bec524d0f61f670f1eb |
| 2026-12-17T17:54:22.786+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:54:23.795+00:00 | unlock | — | Verified | 244e8f9df4e33772b855fe3d0248dea745df11d774d369027edcd7818e801bde |
| 2026-12-17T17:54:25.296+00:00 | agent | 86.00 | Verified | 9bfbb96cf2896479aca2719047008df27fe1f4c87b8ce17b3329f463b885cc83 |
| 2026-12-17T17:54:26.733+00:00 | lock | — | Completed | — |

### Session 12 · Guarded v6 · Muse S · 124

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:55:07.944+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:55:09.511+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:55:12.177+00:00 | unlock | — | Verified | f7c45ed0d1796ceb34bbec23bc562f09a49fc583b37e1fd7852eb616b9699433 |
| 2026-12-17T17:55:13.529+00:00 | sign | 25.00 | Verified | 28a581e8f98f40b2076f773b73996def35a7c37b1bafc20ba3cca4abd0bfe6c9 |

### Session 13 · Guarded v6 · Muse S · 101

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:55:45.583+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:55:47.314+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:55:50.225+00:00 | unlock | — | Verified | 3dc1d03702b7b502ddee362110cfa2d587b94ff4d224fe09ee0a3139e9c80396 |
| 2026-12-17T17:55:52.186+00:00 | sign | 25.00 | Verified | ad065f9c435efaddc3b0ec4944861d91caa97b9c9896f5121142892a821d10c9 |

### Session 14 · Guarded v6 · Muse S · 102

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:56:24.145+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:56:25.652+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:56:28.378+00:00 | unlock | — | Verified | ceea77ace1f226c71de29d76201a18560f54902860a10ba690c25adec7a03719 |
| 2026-12-17T17:56:29.657+00:00 | sign | 25.00 | Verified | d8d7a1a986f1ee631afe9657809735d33f518511682d4dc1ae669b20eb04300f |

### Session 15 · Guarded v6 · Muse S · 108

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:57:16.239+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:57:17.963+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:57:20.774+00:00 | unlock | — | Verified | 526b44d1bf8c7d618b3abef7744eab60c96dff17a4ec0c91040b15fa8e619fc3 |
| 2026-12-17T17:57:21.945+00:00 | sign | 25.00 | Verified | 2252ba17cadce60109b76b64258067480a77c7372eaaefedbd0d6ef676257927 |

### Session 16 · Release replay · Muse S · 117

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:59:26.754+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:59:28.497+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:59:31.372+00:00 | unlock | — | Verified | 3d3e0218b7029706598cc8a9943370659a3ffd9c8c6f1cc3d7caaa01bdfcf135 |
| 2026-12-17T17:59:33.791+00:00 | sign | 25.00 | Verified | b0375cad84c78e65488dd8d76e637eb54c31b36f9ab10fd67a10bce51687c18f |

## Browser headset review fixtures

Each entry represents a 1.00 local XLM review for Ada through an intercepted browser response. There is no signer, ledger or real headset behind these UI fixtures. The live test suite ran in the targeted check and each full browser check. The challenge and confirmation tests use fixed dummy values.

| Run | Review one | Review two | Review three | Review four | Review five |
| --- | --- | --- | --- | --- | --- |
| Targeted | Locked at blink | Confirmed in fixture | Cancelled on exit | Mismatched receipt refused | Lost signal |
| Full browser | Locked at blink | Confirmed in fixture | Cancelled on exit | Mismatched receipt refused | Lost signal |
| Final browser | Locked at blink | Confirmed in fixture | Cancelled on exit | Mismatched receipt refused | Lost signal |

## Mock and standalone browser actions

### Browser-only demo

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:38:18.683Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |

### mock approval records one payment and refuses a mid-flow lock

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:54:05.280Z | mock-intent-13 | sent | 25.00 XLM | Ada | Mock payment |

### Browser-only demo

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:54:44.066Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |

### agent escalation records one payment and clears the pending request

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:54:54.090Z | mock-agent-31 | agent | 86.00 XLM | Northwind Air | Mock payment |

### deny and allowlist changes leave balances intact

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:54:55.317Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |

### mock approval records one payment and refuses a mid-flow lock

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:58:19.559Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |

### Browser-only demo

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:58:40.292Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |

### agent escalation records one payment and clears the pending request

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:58:48.704Z | mock-agent-30 | agent | 86.00 XLM | Northwind Air | Mock payment |

### deny and allowlist changes leave balances intact

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:58:49.307Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |

## Headset HTTP fixtures · First integration run

- 2026-12-17T17:44:23.579+00:00 · Ada · 1.00 local XLM · requested · `652b4f53ab4b7dc0cfbde05209e11e3964bb545a9c6fff7beda0684142c4a0a1`
- 2026-12-17T17:44:23.582+00:00 · Ada · 1.00 local XLM · verified · `652b4f53ab4b7dc0cfbde05209e11e3964bb545a9c6fff7beda0684142c4a0a1`
- 2026-12-17T17:44:23.585+00:00 · Ada · 1.00 local XLM · requested · `cc2ef5d31be35d82498a3e83ef20c88804380a71a73d5e4108d25f68aac8f059`
- 2026-12-17T17:44:23.587+00:00 · Ada · 1.00 local XLM · refused · `cc2ef5d31be35d82498a3e83ef20c88804380a71a73d5e4108d25f68aac8f059`
- 2026-12-17T17:44:23.588+00:00 · Ada · 1.00 local XLM · requested · `eb9b772674c53d2ad4d04350cb16a38c1c02fc19611028da77345bf6ac2d2231`
- 2026-12-17T17:44:23.589+00:00 · Ada · 1.00 local XLM · cancelled · `eb9b772674c53d2ad4d04350cb16a38c1c02fc19611028da77345bf6ac2d2231`
- 2026-12-17T17:44:23.597+00:00 · Ada · 1.00 local XLM · requested · `77ec7acbe37aaae4393bae35f88175561fdcccccdc68f384ac89c27e3cf67d75`
- 2026-12-17T17:44:23.599+00:00 · Ada · 1.00 local XLM · refused · `77ec7acbe37aaae4393bae35f88175561fdcccccdc68f384ac89c27e3cf67d75`
- 2026-12-17T17:44:23.601+00:00 · Ada · 1.00 local XLM · requested · `657d9e4e432d2e2a6e89aec98dd28c45b19a9d90dce9568eaf0302adcd4e44a8`
- 2026-12-17T17:44:23.602+00:00 · Ada · 1.00 local XLM · cancelled · `657d9e4e432d2e2a6e89aec98dd28c45b19a9d90dce9568eaf0302adcd4e44a8`

## Headset HTTP fixtures · Full suite

- 2026-12-17T17:50:48.029+00:00 · Ada · 1.00 local XLM · requested · `afe1e3d8eb96d87813593dd375961af38de96504d813bb057438b5d3116043b4`
- 2026-12-17T17:50:48.039+00:00 · Ada · 1.00 local XLM · verified · `afe1e3d8eb96d87813593dd375961af38de96504d813bb057438b5d3116043b4`
- 2026-12-17T17:50:48.061+00:00 · Ada · 1.00 local XLM · requested · `294d2ca1c0f383b6077548ebb3e94b734f720afad369cc75eb9140fc5f3cb20b`
- 2026-12-17T17:50:48.068+00:00 · Ada · 1.00 local XLM · refused · `294d2ca1c0f383b6077548ebb3e94b734f720afad369cc75eb9140fc5f3cb20b`
- 2026-12-17T17:50:48.071+00:00 · Ada · 1.00 local XLM · requested · `f788ec52e29ff0b1b2412161d12f5748baee4027cd8ee8d8b7635992a0a88bf2`
- 2026-12-17T17:50:48.075+00:00 · Ada · 1.00 local XLM · cancelled · `f788ec52e29ff0b1b2412161d12f5748baee4027cd8ee8d8b7635992a0a88bf2`
- 2026-12-17T17:50:48.094+00:00 · Ada · 1.00 local XLM · requested · `ebc027520cdd4ca7d30ee0560d6391865bdd1efa9b43a0c5d262bd3bc7d08ef7`
- 2026-12-17T17:50:48.097+00:00 · Ada · 1.00 local XLM · refused · `ebc027520cdd4ca7d30ee0560d6391865bdd1efa9b43a0c5d262bd3bc7d08ef7`
- 2026-12-17T17:50:48.100+00:00 · Ada · 1.00 local XLM · requested · `990c193aae9f482cce2111d14c485d0587f11443a8264e85d787e0529211a216`
- 2026-12-17T17:50:48.104+00:00 · Ada · 1.00 local XLM · cancelled · `990c193aae9f482cce2111d14c485d0587f11443a8264e85d787e0529211a216`

## Headset HTTP fixtures · Release check

- 2026-12-17T17:57:20.929+00:00 · Ada · 1.00 local XLM · requested · `a52f6d2b276623c1d3fe191d08eeebe187b3a00af1695fe91f468971dd47c36d`
- 2026-12-17T17:57:20.933+00:00 · Ada · 1.00 local XLM · verified · `a52f6d2b276623c1d3fe191d08eeebe187b3a00af1695fe91f468971dd47c36d`
- 2026-12-17T17:57:20.936+00:00 · Ada · 1.00 local XLM · requested · `1c7473fad16f696fad110ef9b2ae4c9c4fd2659c20600914a64f3e640d41f7e0`
- 2026-12-17T17:57:20.939+00:00 · Ada · 1.00 local XLM · refused · `1c7473fad16f696fad110ef9b2ae4c9c4fd2659c20600914a64f3e640d41f7e0`
- 2026-12-17T17:57:20.940+00:00 · Ada · 1.00 local XLM · requested · `f3b063782a3e0f90ab25fd0dcefa7720cd31da55f25ed9610f96b9c07eaf325c`
- 2026-12-17T17:57:20.941+00:00 · Ada · 1.00 local XLM · cancelled · `f3b063782a3e0f90ab25fd0dcefa7720cd31da55f25ed9610f96b9c07eaf325c`
- 2026-12-17T17:57:20.948+00:00 · Ada · 1.00 local XLM · requested · `e8607bfc9aece3ae6af0f63286c6fe0bddfe120d7b9951a84f5dfe0ca8c32020`
- 2026-12-17T17:57:20.950+00:00 · Ada · 1.00 local XLM · refused · `e8607bfc9aece3ae6af0f63286c6fe0bddfe120d7b9951a84f5dfe0ca8c32020`
- 2026-12-17T17:57:20.951+00:00 · Ada · 1.00 local XLM · requested · `c7c4111a358dd5ae8969c9b8f5496e6e3fafa49863ae992c79cc31a0776bf778`
- 2026-12-17T17:57:20.953+00:00 · Ada · 1.00 local XLM · cancelled · `c7c4111a358dd5ae8969c9b8f5496e6e3fafa49863ae992c79cc31a0776bf778`

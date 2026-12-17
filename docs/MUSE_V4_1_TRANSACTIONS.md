# Authentication and signing · 17 December 2026

Local Chrome sessions only. Each replay starts with its own disposable vault and a simulated 500 XLM balance. No deployment, network payment, ledger fee or Stellar transaction hash resulted from any entry below. The digests are local authorization receipts. Times are UTC.

The [Muse browser test](../tests/muse.spec.ts) challenges the enrolled signer with another wearer, then unlocks with Visit 4 A and signs 25 XLM to Ada with Visit 4 B. After a backup restore it uses Visit 5 A and B for 2 XLM to Ada. Each successful run leaves 473 simulated XLM. The agent denial and revoked request move no funds. Imported backups require another unlock. The [cap replay](../tests/replay.spec.ts) exercises a high-value refusal, passkey and an agent payment.

The [model study](../ml/MUSE_V4_1.md), the [independent evaluation](../ml/MUSE_INDEPENDENT.md) and the excerpt audit challenge random messages. They create no payment instructions. Unit tests use throwaway application state and in-memory contract fixtures. The [earlier Stellar testnet receipts](TRANSACTIONS.md) remain separate.

## Original v4 · participant 5

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T14:27:04.479+00:00 | enroll | — | Completed | — |
| 2026-12-17T14:27:05.936+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T14:27:13.718+00:00 | unlock | — | Verified | ae59e9873d6cfe88d24bc0d2d203055fef6a7038465e4c107c4e1dd8023d66f9 |
| 2026-12-17T14:27:19.512+00:00 | sign | 25.00 | Verified | 91c5a0eafab70e130cb1208dbc759ae5b0dc166d422d5feb12497810b62cb288 |
| 2026-12-17T14:27:22.489+00:00 | restore | — | Completed | — |
| 2026-12-17T14:27:24.167+00:00 | unlock | — | Verified | 357f5339fc0ea9daa445ff6b60de64a52fca1be05cbb8f6940614df33a39747a |
| 2026-12-17T14:27:25.676+00:00 | sign | 2.00 | Verified | f65737c3d7e3d9897b3bcdc7d8d9b96a09f2fedaf53a1f9a791a3088780f9121 |
| 2026-12-17T14:27:27.784+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T14:27:28.109+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T14:27:28.349+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T14:27:28.964+00:00 | export | — | Completed | — |
| 2026-12-17T14:27:29.450+00:00 | erase | — | Completed | — |
| 2026-12-17T14:27:30.555+00:00 | import | — | Completed | — |
| 2026-12-17T14:27:31.698+00:00 | unlock | — | Verified | 1e148fe8b07ca335d1601a9200401ea86ae79348c96da4d567405d4e2308fb4a |
| 2026-12-17T14:27:32.553+00:00 | lock | — | Completed | — |

## Paired v3.1 · participant 5

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T14:30:11.709+00:00 | enroll | — | Completed | — |
| 2026-12-17T14:30:12.913+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T14:30:22.291+00:00 | unlock | — | Verified | 70849b67c995c2bf65270aca8f44496067e8a4e4b1996f6257b3f7c39f936318 |
| 2026-12-17T14:30:28.577+00:00 | sign | 25.00 | Verified | 956eaeddd243d1c8f7f130ce7ed06f494e5cf22de642fbea90d207045af0f09a |
| 2026-12-17T14:30:33.083+00:00 | restore | — | Completed | — |
| 2026-12-17T14:30:45.983+00:00 | unlock | — | Verified | 6c7687edd390890d000898314545d0b28c169b165ca0541c4b86beecdaba8032 |
| 2026-12-17T14:30:57.862+00:00 | sign | 2.00 | Verified | 05ba36f6f6131431ed4d8df0c129e977646f0f454da4c04a9a1f6ba31e4e5458 |
| 2026-12-17T14:31:22.083+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T14:31:22.496+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T14:31:22.753+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T14:31:25.425+00:00 | export | — | Completed | — |
| 2026-12-17T14:31:26.388+00:00 | erase | — | Completed | — |
| 2026-12-17T14:31:29.498+00:00 | import | — | Completed | — |
| 2026-12-17T14:31:34.932+00:00 | unlock | — | Verified | ebed2a83942347f05b5a5e50fee220a55c85b3ae57dd52915008f7c49b805294 |
| 2026-12-17T14:31:35.592+00:00 | lock | — | Completed | — |

## OpenNeuro cap · cross-day wallet and passkey

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T14:31:40.367+00:00 | enroll | — | Completed | — |
| 2026-12-17T14:31:40.770+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T14:31:45.697+00:00 | unlock | — | Verified | bd4ddf2008aa03abef38b5953256aa9f2545fe645e277d502d48c1cbe2e4ec82 |
| 2026-12-17T14:31:47.170+00:00 | sign | 25.00 | Verified | 3453eaf65b670e5028904c57a445987b64e98eea9d7035bb7e5da9d00205ddd3 |
| 2026-12-17T14:31:48.768+00:00 | restore | — | Completed | — |
| 2026-12-17T14:31:49.074+00:00 | unlock | — | Verified | e25f3379575ab584738abcf73df9333c29f3c4eb6ea788fca24b8ac267473083 |
| 2026-12-17T14:31:49.787+00:00 | register | — | Completed | — |
| 2026-12-17T14:31:49.885+00:00 | sign | 120.00 | Refused (403) | — |
| 2026-12-17T14:31:50.688+00:00 | sign | 120.00 | Verified | 901df37c03dbe313d6b95b75224da1c143e5b7eda1ff9ae2e9b2987e2c6fd38d |
| 2026-12-17T14:31:52.490+00:00 | reissue | — | Verified | d95ef323f0b5f0ea01534c52c69c3b4b6b3f13da4cd55576113049a1cbd53531 |
| 2026-12-17T14:31:53.464+00:00 | unlock | — | Verified | b18b5cea41d055e69e07f83db3152cc044f3e09ac21f842118c079a83b891c2b |
| 2026-12-17T14:31:54.415+00:00 | enroll | — | Completed | — |
| 2026-12-17T14:31:55.285+00:00 | unlock | — | Verified | 996f9c1e63418339bec4226020f273bff9d392d3610b1a95a93508e49a973903 |
| 2026-12-17T14:31:57.238+00:00 | agent | 86.00 | Verified | 6cf23e46a37cb8b89e1b2682908ce62d19c22e10ee465d08ff6e131ccaefe990 |
| 2026-12-17T14:31:58.029+00:00 | lock | — | Completed | — |

## Single-date v4.1 · participant 2

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T14:47:41.230+00:00 | enroll | — | Completed | — |
| 2026-12-17T14:47:43.235+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T14:47:53.432+00:00 | unlock | — | Verified | 608a8c991cfb34bb215d94052e1b7a0d19b763c79ab447d18dbd2aee69274f59 |
| 2026-12-17T14:48:06.676+00:00 | sign | 25.00 | Verified | fb7bc519fd83ed9fdb900493c99c3444af1e69bea6344af412f11f9d43306e11 |
| 2026-12-17T14:48:09.955+00:00 | restore | — | Completed | — |
| 2026-12-17T14:48:11.340+00:00 | unlock | — | Verified | 21e97dc0db133ca35a2bf165f194bea8d962580b329aa606cdb077da314b6396 |
| 2026-12-17T14:48:13.291+00:00 | sign | 2.00 | Verified | a07cc385fb378751e4334a3ca94ac86053813f6b02b55124ebbe66931e625c6b |
| 2026-12-17T14:48:20.354+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T14:48:20.639+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T14:48:20.989+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T14:48:21.579+00:00 | export | — | Completed | — |
| 2026-12-17T14:48:21.945+00:00 | erase | — | Completed | — |
| 2026-12-17T14:48:23.088+00:00 | import | — | Completed | — |
| 2026-12-17T14:48:26.954+00:00 | unlock | — | Verified | 2cff40aefabc146d494a84d096752470f5843e011b7e43d3df7dcd1ca998569b |
| 2026-12-17T14:48:27.463+00:00 | lock | — | Completed | — |

## Single-date v4.1 · participant 5

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T14:55:19.935+00:00 | enroll | — | Completed | — |
| 2026-12-17T14:55:21.690+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T14:55:28.445+00:00 | unlock | — | Verified | 7bfbb70e95bdb51f12a1a83847fa4d28d9e3df11f44301572024b4eb44c01c5a |
| 2026-12-17T14:55:37.387+00:00 | sign | 25.00 | Verified | 1792c3c46a8cbc128c6deef9c013e89bc6cee29cebaf83cfe63b1ca20304b2f2 |
| 2026-12-17T14:55:41.358+00:00 | restore | — | Completed | — |
| 2026-12-17T14:55:42.982+00:00 | unlock | — | Verified | cd6780a82a508373736a281c0b8f5ea7bd95dae1d7ffdc5ebb5686394f2fcb2d |
| 2026-12-17T14:55:45.855+00:00 | sign | 2.00 | Verified | dd0dcabf6cd630f3573ea784c661bbbeae59e3d94796d6a3c5aac733692ecde9 |
| 2026-12-17T14:55:49.451+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T14:55:49.765+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T14:55:50.038+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T14:55:51.271+00:00 | export | — | Completed | — |
| 2026-12-17T14:55:51.739+00:00 | erase | — | Completed | — |
| 2026-12-17T14:55:53.066+00:00 | import | — | Completed | — |
| 2026-12-17T14:55:54.220+00:00 | unlock | — | Verified | 2feb8d297444f960a6a8a65d41a9c28275bd9b078d494d99d0fb51b0dc638517 |
| 2026-12-17T14:55:54.772+00:00 | lock | — | Completed | — |

## Single-date v4.1 · participant 11

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T14:57:20.058+00:00 | enroll | — | Completed | — |
| 2026-12-17T14:57:20.929+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T14:57:24.593+00:00 | unlock | — | Verified | b7fb55d04cac1eaa4faf953db6ace9c86092a6576afe809a057c40245399b782 |
| 2026-12-17T14:57:27.740+00:00 | sign | 25.00 | Verified | 2ba7568227dde80550bda75af44978d4ac129a84d6ada86e5bc470a134a012cb |
| 2026-12-17T14:57:29.626+00:00 | restore | — | Completed | — |
| 2026-12-17T14:57:30.638+00:00 | unlock | — | Verified | 2696f041728cb06ddc4ff304c7ce8f7805121752da2b7e4d416da00b9d325948 |
| 2026-12-17T14:57:33.067+00:00 | sign | 2.00 | Verified | 2df0864f5bf8dbc5cb4a17150276040b622690b04b03f969e9b4ebeda240e62d |
| 2026-12-17T14:57:34.728+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T14:57:35.678+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T14:57:35.831+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T14:57:36.264+00:00 | export | — | Completed | — |
| 2026-12-17T14:57:36.596+00:00 | erase | — | Completed | — |
| 2026-12-17T14:57:38.045+00:00 | import | — | Completed | — |
| 2026-12-17T14:57:38.818+00:00 | unlock | — | Verified | 46411853a4dc93f7cce3a6007528734f78372b3e860eced7e9f8534e2e5b7965 |
| 2026-12-17T14:57:39.070+00:00 | lock | — | Completed | — |

## Simulated browser activity

The mock and browser-only demo use separate balances. Test sessions reset their activity IDs. Each mid-flow sleep check stops before a 25 XLM transfer can post. Each corresponding later approval appears below.

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T14:50:00.436Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T14:50:41.222Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |
| 2026-12-17T14:50:54.495Z | mock-agent-32 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T14:50:56.339Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |
| 2026-12-17T14:58:35.053Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |
| 2026-12-17T14:59:07.661Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |
| 2026-12-17T14:59:22.092Z | mock-agent-32 | agent | 86.00 XLM | Northwind Air | Mock payment |
| 2026-12-17T14:59:23.870Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |

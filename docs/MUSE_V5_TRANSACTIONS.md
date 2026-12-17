# Local verification journal · 17 December 2026

This journal covers the v5 browser and engine checks. All times are UTC. Each test starts with a separate simulated balance. No XLM moved, no network payment was attempted and no site was published. Digests identify local authorization challenges. [Earlier network receipts](TRANSACTIONS.md) are separate.

Model benchmarks sign random challenges with no payee or amount. Unit tests also exercise synthetic fixtures. [Headset development runs](LIVE_V5_TESTS.md) record the local HTTP reviews from the live adapter work. The final integrated tests are recorded below.

## Browser replays

The [v5 tests](../tests/muse.spec.ts) verified three local payment instructions totaling 52 simulated XLM across two disposable vaults. Participant 12 signed 25 XLM and then 2 XLM after restoration. Participant 8 signed 25 XLM. The test downloaded the receipts and verified them against the original signer. Participant 12 also denied a simulated agent payment and revoked a payment request.

The first replay session refused a wrong wearer and expired while the machine was under load. The next session ran the full replay, including refusal before a second factor was registered or supplied. Further sessions use Muse 2, with separate A and B readings for unlock and signing. The same signer must survive restoration. The request, lock and recovery rows provide context for each simulated payment.

### Session 1 · Lab cap · timeout

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:48:29.446+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:48:34.517+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:50:30.331+00:00 | unlock | — | Refused (409) | — |

### Session 2 · Lab cap · replay and second factor

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T16:57:30.268+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:57:32.334+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T16:57:59.018+00:00 | unlock | — | Verified | 285c5969c913bf46a4c9d936e5ab392f08b09a1b899d62e42224778e7afda7d9 |
| 2026-12-17T16:58:00.450+00:00 | sign | 25.00 | Verified | bad6fd5f4bce27c6f15c2b57de436d01d84db6c6a0dfadfa4722cccd9ee2c877 |
| 2026-12-17T16:58:09.636+00:00 | restore | — | Completed | — |
| 2026-12-17T16:58:10.122+00:00 | unlock | — | Verified | 4703c8c0b1f42e02a596d34b3a809539514aad4c8a31620bc11d6721a6103c78 |
| 2026-12-17T16:58:21.059+00:00 | register | — | Completed | — |
| 2026-12-17T16:58:21.241+00:00 | sign | 120.00 | Refused (403) | — |
| 2026-12-17T16:58:23.701+00:00 | sign | 120.00 | Verified | 9b825ee5cddd329d8d26d59d8e751ded5a091f7d4228ee79bf0e4d932a363ff4 |
| 2026-12-17T16:58:30.759+00:00 | reissue | — | Verified | 19203f9919e24d7c11825496f3b2a37c0fd966ca6d88b68ab8cd3a80c27942fa |
| 2026-12-17T16:58:32.507+00:00 | unlock | — | Verified | 2612b1476a9e24bbe0b2ed8c03fee6f650c1aed6b91735b8a6a77bca6557fa54 |
| 2026-12-17T16:58:40.921+00:00 | enroll | — | Completed | — |
| 2026-12-17T16:58:41.771+00:00 | unlock | — | Verified | 5b45c19d7e57001c64b61129db7e51c6b327f280ca9973465a3f8ee764cab358 |
| 2026-12-17T16:58:42.734+00:00 | agent | 86.00 | Verified | 249a642b0e026830cfd7d1355f5a10ff02fa34f5d936629fb0d541331d0774c9 |
| 2026-12-17T16:58:43.833+00:00 | lock | — | Completed | — |

### Session 3 · Muse 2 v5 · Participant 12 · Visits 4 and 5

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:11:49.083+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:11:49.933+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:11:54.576+00:00 | unlock | — | Verified | c3cff43b4cec5474cbad21ca2af11c271b78f2ef33437d9844ce59e26001dc38 |
| 2026-12-17T17:11:58.565+00:00 | sign | 25.00 | Verified | b897107aded3eeb6ea593fa25aa27654995c36843b46d23516a292aebcf778e7 |
| 2026-12-17T17:12:04.445+00:00 | restore | — | Completed | — |
| 2026-12-17T17:12:06.027+00:00 | unlock | — | Verified | 9476a3f9775344c2c7d7061b1d26973bca4307590b58a2787063d6748521f1e4 |
| 2026-12-17T17:12:06.939+00:00 | sign | 2.00 | Verified | 35233e980fc37472a23793a94612f789d810140660a83c55916ffaf5e876aae4 |
| 2026-12-17T17:12:09.309+00:00 | deny | 86.00 | Denied | — |
| 2026-12-17T17:12:09.489+00:00 | request | 72.50 | Completed | — |
| 2026-12-17T17:12:09.618+00:00 | revoke | 72.50 | Completed | — |
| 2026-12-17T17:12:10.556+00:00 | export | — | Completed | — |
| 2026-12-17T17:12:11.531+00:00 | erase | — | Completed | — |
| 2026-12-17T17:12:14.396+00:00 | import | — | Completed | — |
| 2026-12-17T17:12:15.337+00:00 | unlock | — | Verified | 0a20aecb365135fc140d25f1734ff0eae763e71fd62d8d52bacf17e7b9f3f5d0 |
| 2026-12-17T17:12:15.624+00:00 | lock | — | Completed | — |

### Session 4 · Muse 2 v5 · Participant 8 · Visit 4

| UTC | Operation | XLM | Outcome | Authorization digest |
| --- | --- | --- | --- | --- |
| 2026-12-17T17:14:46.893+00:00 | enroll | — | Completed | — |
| 2026-12-17T17:14:48.518+00:00 | unlock | — | Refused (403) | — |
| 2026-12-17T17:14:52.611+00:00 | unlock | — | Verified | 642c7120b7de99f6f41cba865db9433283633cef829ca5cd809ee5ff363656a8 |
| 2026-12-17T17:14:55.493+00:00 | sign | 25.00 | Verified | efa98ef8aec5585182af1c97fbf634e80cc38f1f0f17f62f907a6d9251595a16 |

## Mock and standalone browser actions

The first mock run also started the 25 XLM Ada approval test. Its mid-flow lock was exercised and the signing-screen check timed out before the test could record a terminal result. The complete rerun passed all 27 browser scenarios. The mock journal lists the recorded events below, including the in-memory standalone browser balance.

### Browser-only demo

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T16:51:12.594Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |

### Agent payment approved

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T16:51:23.755Z | mock-agent-28 | agent | 86.00 XLM | Northwind Air | Mock payment |

### Agent payment refused

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T16:51:25.063Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |

### Approval after a mid-review lock

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T16:54:54.438Z | mock-intent-14 | sent | 25.00 XLM | Ada | Mock payment |

### Browser-only demo

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T16:55:22.422Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |

### Agent payment approved

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T16:55:32.036Z | mock-agent-31 | agent | 86.00 XLM | Northwind Air | Mock payment |

### Agent payment refused

MOCK · in memory · no ledger submission

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T16:55:32.855Z | demo-order | refused | 86.00 XLM | Northwind Air | Agent request denied |

### Browser-only demo

| UTC | Activity | Result | Amount | Party | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-12-17T17:15:30.762Z | browser-demo | sent | 25.00 XLM | Ada | Simulated balance 475.00 XLM |

## Headset HTTP fixtures · check

- 2026-12-17T17:09:58.147+00:00 · Ada · 1.00 local XLM · requested · `353c8f811da3d0ca81a6702d8a2d7eea84abfaad7016a1520bb4cf8106ba0e6c`
- 2026-12-17T17:09:58.156+00:00 · Ada · 1.00 local XLM · verified · `353c8f811da3d0ca81a6702d8a2d7eea84abfaad7016a1520bb4cf8106ba0e6c`
- 2026-12-17T17:09:58.165+00:00 · Ada · 1.00 local XLM · requested · `6692f53c01f39dfbc0439b711c9f81abfdfb70452fd0fc383e8feb9254ab8d4f`
- 2026-12-17T17:09:58.170+00:00 · Ada · 1.00 local XLM · refused · `6692f53c01f39dfbc0439b711c9f81abfdfb70452fd0fc383e8feb9254ab8d4f`
- 2026-12-17T17:09:58.173+00:00 · Ada · 1.00 local XLM · requested · `5aacfad81c296af594781a7d4bcdf80c2a51d8dc33baaf7b866aa0f1601e777e`
- 2026-12-17T17:09:58.177+00:00 · Ada · 1.00 local XLM · cancelled · `5aacfad81c296af594781a7d4bcdf80c2a51d8dc33baaf7b866aa0f1601e777e`
- 2026-12-17T17:09:58.197+00:00 · Ada · 1.00 local XLM · requested · `249e4df3853ef825a95dd9d42ea4f3e85ac4661b66f9f59765f1983bb66db132`
- 2026-12-17T17:09:58.200+00:00 · Ada · 1.00 local XLM · refused · `249e4df3853ef825a95dd9d42ea4f3e85ac4661b66f9f59765f1983bb66db132`
- 2026-12-17T17:09:58.205+00:00 · Ada · 1.00 local XLM · requested · `0316167bc9d7af9d68b1fa8fe06925a778b4b4c4e62f8ef3f037de062567bfc1`
- 2026-12-17T17:09:58.208+00:00 · Ada · 1.00 local XLM · cancelled · `0316167bc9d7af9d68b1fa8fe06925a778b4b4c4e62f8ef3f037de062567bfc1`

## Headset HTTP fixtures · live

- 2026-12-17T17:06:38.853+00:00 · Ada · 1.00 local XLM · requested · `d5d2c77f8afd927af056b0bdcffce9b028995835cf5622f617cad3d9f3436efa`
- 2026-12-17T17:06:39.020+00:00 · Ada · 1.00 local XLM · verified · `d5d2c77f8afd927af056b0bdcffce9b028995835cf5622f617cad3d9f3436efa`
- 2026-12-17T17:06:39.122+00:00 · Ada · 1.00 local XLM · requested · `a1ca74736665d1a85a01c3fdae0eb0b33004fb631f9fa56d045422eacb1d1d4a`
- 2026-12-17T17:06:39.218+00:00 · Ada · 1.00 local XLM · refused · `a1ca74736665d1a85a01c3fdae0eb0b33004fb631f9fa56d045422eacb1d1d4a`
- 2026-12-17T17:06:41.047+00:00 · Ada · 1.00 local XLM · requested · `20cfdd49a081f93965dd7c1aead4d7256cd0c6f92af4631dc9ab664061201e8d`
- 2026-12-17T17:06:41.069+00:00 · Ada · 1.00 local XLM · verified · `20cfdd49a081f93965dd7c1aead4d7256cd0c6f92af4631dc9ab664061201e8d`
- 2026-12-17T17:06:41.186+00:00 · Ada · 1.00 local XLM · requested · `e2992e6de0932f50af6fec3a30c705ad2f10c2f61f65510257f1e7c3c8fae16b`
- 2026-12-17T17:06:41.215+00:00 · Ada · 1.00 local XLM · refused · `e2992e6de0932f50af6fec3a30c705ad2f10c2f61f65510257f1e7c3c8fae16b`
- 2026-12-17T17:06:41.218+00:00 · Ada · 1.00 local XLM · requested · `300970fd5a23a71fde2cb6a417c04450c534d2b14542c1dd189f0a253c00efcc`
- 2026-12-17T17:06:41.266+00:00 · Ada · 1.00 local XLM · cancelled · `300970fd5a23a71fde2cb6a417c04450c534d2b14542c1dd189f0a253c00efcc`
- 2026-12-17T17:06:41.369+00:00 · Ada · 1.00 local XLM · requested · `dba16fbe4cf9d080d162e7f938cacefd3a49f60e34c1b03710059dbc486a49c4`
- 2026-12-17T17:06:41.402+00:00 · Ada · 1.00 local XLM · refused · `dba16fbe4cf9d080d162e7f938cacefd3a49f60e34c1b03710059dbc486a49c4`
- 2026-12-17T17:06:41.412+00:00 · Ada · 1.00 local XLM · requested · `e54925b8978b7c5208c12ef2a16ccee5fdde4bdbc30f969604e14c4aaa17a648`
- 2026-12-17T17:06:41.432+00:00 · Ada · 1.00 local XLM · cancelled · `e54925b8978b7c5208c12ef2a16ccee5fdde4bdbc30f969604e14c4aaa17a648`

## Headset HTTP fixtures · scored

- 2026-12-17T17:12:58.228+00:00 · Ada · 1.00 local XLM · requested · `26517d4192f4e42c261a8c7ec7b084b0ba719fc7dff7e49a8eec0296e9926af1`
- 2026-12-17T17:12:58.271+00:00 · Ada · 1.00 local XLM · verified · `26517d4192f4e42c261a8c7ec7b084b0ba719fc7dff7e49a8eec0296e9926af1`
- 2026-12-17T17:12:58.308+00:00 · Ada · 1.00 local XLM · requested · `7a71b51425d5b95551c445b129728d1fa738273474692be92cef4f0d1ff0062f`
- 2026-12-17T17:12:58.343+00:00 · Ada · 1.00 local XLM · refused · `7a71b51425d5b95551c445b129728d1fa738273474692be92cef4f0d1ff0062f`

## Headset HTTP fixtures · full suite

- 2026-12-17T17:13:22.437+00:00 · Ada · 1.00 local XLM · requested · `9de2890fc885023618a983051d1cebfa6a5edaa96aba601debd4daea93ab7dbf`
- 2026-12-17T17:13:22.441+00:00 · Ada · 1.00 local XLM · verified · `9de2890fc885023618a983051d1cebfa6a5edaa96aba601debd4daea93ab7dbf`
- 2026-12-17T17:13:22.445+00:00 · Ada · 1.00 local XLM · requested · `160ac6640c836487070141af724cd84521f82ec75c4564b1ba2f8c7b42dfdc0a`
- 2026-12-17T17:13:22.448+00:00 · Ada · 1.00 local XLM · refused · `160ac6640c836487070141af724cd84521f82ec75c4564b1ba2f8c7b42dfdc0a`
- 2026-12-17T17:13:22.450+00:00 · Ada · 1.00 local XLM · requested · `1e3fc27a5560b96215869e414cc59fc09809a054e6b4c4b072418e941d1b4ca9`
- 2026-12-17T17:13:22.452+00:00 · Ada · 1.00 local XLM · cancelled · `1e3fc27a5560b96215869e414cc59fc09809a054e6b4c4b072418e941d1b4ca9`
- 2026-12-17T17:13:22.462+00:00 · Ada · 1.00 local XLM · requested · `1f654df97190dbb14d122faaa9a5c4532a59de99fd6325bd47e8677b6e2dfba5`
- 2026-12-17T17:13:22.463+00:00 · Ada · 1.00 local XLM · refused · `1f654df97190dbb14d122faaa9a5c4532a59de99fd6325bd47e8677b6e2dfba5`
- 2026-12-17T17:13:22.466+00:00 · Ada · 1.00 local XLM · requested · `e36123d42af18970b2764f5db6d8c31f3301f0084974a5b73ff6401bd84b93c1`
- 2026-12-17T17:13:22.467+00:00 · Ada · 1.00 local XLM · cancelled · `e36123d42af18970b2764f5db6d8c31f3301f0084974a5b73ff6401bd84b93c1`

Additional [local fixtures](MUSE_V5_FIXTURES.md) cover replay operations, in-process contract controls and intentionally aborted cases.

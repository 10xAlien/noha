# Noha test transactions

The [local wallet journal](UNIFIED_TRANSACTIONS.md) records offline Muse v7 and Guarded V2 approvals. The testnet counts below cover earlier public ledger runs.

**58 Stellar testnet transactions** across 9 disposable accounts. 54 succeeded and 4 failed as expected. All amounts are test assets. Failed transfers moved no XLM to the recipient and still incurred fees.

The test payers incurred 316,570,051 stroops. The 9 Friendbot creation transactions incurred another 900 stroops. Total fees were 316,570,951 stroops.

Each section starts with the faucet transaction. All subsequent operations use the named test payer. The table includes ledger submissions, including the failed controls. Simulations, local denials, read-only checks and the idempotent deployment check produced no transactions.

The [funding and deployment receipts](../deployments/infrastructure.json) include each payer’s last observed sequence number. The sequence from account creation through the final submission has no gaps. Contract events and transaction history identified the additional intermediate run. No private keys or EEG samples are included.

Run `make verify-archive` offline to check the wallet signatures and this document. Run `make verify-testnet` to check the archived ledger against Stellar RPC while its history is available. Run `make transactions` to regenerate this snapshot offline. New runs write to `deployments/transactions.local.md`. See [verification details](INTENT.md) and [contract addresses](onchain.md). [Local simulations](LOCAL_TRANSACTIONS.md) and [integration tests](INTEGRATION_TRANSACTIONS.md) have separate logs.

## Shared deployment

Four Wasm uploads and three shared instances. Each test wallet uses the account Wasm separately.

- Test payer `GAS77URQZU6NQ32BJMC4C5XRL7MQ6Y6JZUJOMEGUCZ32UVNQE2LHMQ4I`
- [Archived receipts](../deployments/testnet-archive.json)

| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |
| ---: | --- | ---: | --- | --- | ---: | --- |
| 1 | 2026-12-16 23:21:24 | 6287206 | Friendbot creates payer with 10000 test XLM | SUCCESS | 100 | [`05059209ac64c10e81ce0156813ec30edc92a3d8e6aff6be6e3228491107f913`](https://stellar.expert/explorer/testnet/tx/05059209ac64c10e81ce0156813ec30edc92a3d8e6aff6be6e3228491107f913) |
| 2 | 2026-12-16 23:21:29 | 6287207 | Upload ML-DSA verifier Wasm | SUCCESS | 8243579 | [`1b6e8d61c7ec8c23b7ee70d3998b61fc09beac8bcd0a61ae809a3d7d3ed05021`](https://stellar.expert/explorer/testnet/tx/1b6e8d61c7ec8c23b7ee70d3998b61fc09beac8bcd0a61ae809a3d7d3ed05021) |
| 3 | 2026-12-16 23:21:34 | 6287208 | Deploy ML-DSA verifier | SUCCESS | 53098 | [`63f5d977415f3cb890a1a1d66708e4391dbd595d40725b10096255440526c805`](https://stellar.expert/explorer/testnet/tx/63f5d977415f3cb890a1a1d66708e4391dbd595d40725b10096255440526c805) |
| 4 | 2026-12-16 23:21:39 | 6287209 | Upload presence policy Wasm | SUCCESS | 35780765 | [`ca06d3806017422e47c2872882334de89a576a73554c44cbfdf5326b26020ef1`](https://stellar.expert/explorer/testnet/tx/ca06d3806017422e47c2872882334de89a576a73554c44cbfdf5326b26020ef1) |
| 5 | 2026-12-16 23:21:44 | 6287210 | Deploy presence policy | SUCCESS | 53159 | [`e9d8c8b652b4207b1b08de6e31342a5138fd0f84b10a0e328eef7f32ea55ee39`](https://stellar.expert/explorer/testnet/tx/e9d8c8b652b4207b1b08de6e31342a5138fd0f84b10a0e328eef7f32ea55ee39) |
| 6 | 2026-12-16 23:21:49 | 6287211 | Upload spending policy Wasm | SUCCESS | 38643734 | [`aadb1beacc0e458552c3831f543db817e6ce29ff86e0f75484039f60426e94df`](https://stellar.expert/explorer/testnet/tx/aadb1beacc0e458552c3831f543db817e6ce29ff86e0f75484039f60426e94df) |
| 7 | 2026-12-16 23:21:54 | 6287212 | Deploy spending policy | SUCCESS | 53153 | [`6562c7be3352f1d2163cd068721417fbe1bacd78e6e4cb8fb981a13828535cb8`](https://stellar.expert/explorer/testnet/tx/6562c7be3352f1d2163cd068721417fbe1bacd78e6e4cb8fb981a13828535cb8) |
| 8 | 2026-12-16 23:21:59 | 6287213 | Upload smart account Wasm | SUCCESS | 90971002 | [`3c805d3701c53f04be23611f814fff722f4f23398d57356d912f869d44b4bc82`](https://stellar.expert/explorer/testnet/tx/3c805d3701c53f04be23611f814fff722f4f23398d57356d912f869d44b4bc82) |

## First payment

Disposable signing key without an EEG gate.

- Test payer `GDEMNDX25UEWHTXJHJXKDCXC2M7S5DWO7WO3A64JAGAYPLNDP5YHTAHN`
- Wallet `CAYYL4DXMJOPDGCZVCMXRRUY42T6UOZBFRWI2ZOXYA672FPHZFP6SCOL`
- [Archived receipts](../deployments/first-payment.json)

| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |
| ---: | --- | ---: | --- | --- | ---: | --- |
| 9 | 2026-12-16 23:23:39 | 6287233 | Friendbot creates payer with 10000 test XLM | SUCCESS | 100 | [`de7806c3ef5a31a8dcf8f4d3f48163519c81b537787525483c657627d9d7c9ae`](https://stellar.expert/explorer/testnet/tx/de7806c3ef5a31a8dcf8f4d3f48163519c81b537787525483c657627d9d7c9ae) |
| 10 | 2026-12-16 23:23:44 | 6287234 | Create test wallet | SUCCESS | 1695106 | [`6a58198fa8d8eeb210788b97807c67fc82828c49feb515baa0bd66f368c30b77`](https://stellar.expert/explorer/testnet/tx/6a58198fa8d8eeb210788b97807c67fc82828c49feb515baa0bd66f368c30b77) |
| 11 | 2026-12-16 23:23:49 | 6287235 | Payer funds wallet with 2 test XLM | SUCCESS | 454363 | [`e9f6b59b971d8dea6550ac9f8a8d234bd47206c8a712ab45f8c63cce6f1453a1`](https://stellar.expert/explorer/testnet/tx/e9f6b59b971d8dea6550ac9f8a8d234bd47206c8a712ab45f8c63cce6f1453a1) |
| 12 | 2026-12-16 23:23:54 | 6287236 | Refresh presence for rule 1 | SUCCESS | 916749 | [`d86419740383092adb130a1217a10d3aae0244eee1ffadb859ea50edf7d5860b`](https://stellar.expert/explorer/testnet/tx/d86419740383092adb130a1217a10d3aae0244eee1ffadb859ea50edf7d5860b) |
| 13 | 2026-12-16 23:23:59 | 6287237 | Wallet returns 1 test XLM to payer | SUCCESS | 2255394 | [`990ce8c5fe173fe59861935a5dfb7bfac7143730950065ed5531ec19eacada24`](https://stellar.expert/explorer/testnet/tx/990ce8c5fe173fe59861935a5dfb7bfac7143730950065ed5531ec19eacada24) |
| 14 | 2026-12-16 23:24:04 | 6287238 | Attempt 1 test XLM with a damaged signature | FAILED | 21137 | [`1b8a6aba776623fce7ca4167b368238e745664ab897e26b816af331585db5064`](https://stellar.expert/explorer/testnet/tx/1b8a6aba776623fce7ca4167b368238e745664ab897e26b816af331585db5064) |

## Recovered intermediate run

The runner left no final report. Contract events revealed the wallet. The signatures and transactions are verifiable. The unlock input is unknown.

- Test payer `GCXYSW7V3X4TO5XOIF64FLAW3M2IMZ67ED37EFEWOQTHCC2Y7MINFBVE`
- Wallet `CCDPAQGDDCEWX7YAARDBPHN3I22OWCOTYOLUBG45F7R2NHATBJ7224FY`
- [Archived receipts](../deployments/intermediate.json)

| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |
| ---: | --- | ---: | --- | --- | ---: | --- |
| 15 | 2026-12-16 23:25:04 | 6287250 | Friendbot creates payer with 10000 test XLM | SUCCESS | 100 | [`322c706d79e2e7f2637752a9780af13894c89a91fce59ba9b8143c620ae36b25`](https://stellar.expert/explorer/testnet/tx/322c706d79e2e7f2637752a9780af13894c89a91fce59ba9b8143c620ae36b25) |
| 16 | 2026-12-16 23:25:19 | 6287253 | Create test wallet | SUCCESS | 1695106 | [`e444550dc895dd13c44a0a658b200ec7b722fb167bea5a15a87ce56461a7e6f8`](https://stellar.expert/explorer/testnet/tx/e444550dc895dd13c44a0a658b200ec7b722fb167bea5a15a87ce56461a7e6f8) |
| 17 | 2026-12-16 23:25:24 | 6287254 | Payer funds wallet with 2 test XLM | SUCCESS | 454363 | [`8969b4435e02fccd0cd06d4ffd957f8aef18e110a8bc552f8e126dafa43d2cde`](https://stellar.expert/explorer/testnet/tx/8969b4435e02fccd0cd06d4ffd957f8aef18e110a8bc552f8e126dafa43d2cde) |
| 18 | 2026-12-16 23:25:34 | 6287256 | Refresh presence for rule 1 | SUCCESS | 916751 | [`1eadcfcb39123c507f0602d3351f151a2dc3519b6c5d01f6b53d4de23ba6879a`](https://stellar.expert/explorer/testnet/tx/1eadcfcb39123c507f0602d3351f151a2dc3519b6c5d01f6b53d4de23ba6879a) |
| 19 | 2026-12-16 23:25:39 | 6287257 | Wallet returns 1 test XLM to payer | SUCCESS | 2255401 | [`55f84e95032a6469bb0d4b2f8f5ff0c529dfc581d63ab0174197d4b50a1ec59a`](https://stellar.expert/explorer/testnet/tx/55f84e95032a6469bb0d4b2f8f5ff0c529dfc581d63ab0174197d4b50a1ec59a) |
| 20 | 2026-12-16 23:25:44 | 6287258 | Attempt 1 test XLM with a damaged signature | FAILED | 21137 | [`c95c4eb7d9b1784eab479362ae0f9de06fbd409c3b0059ef132bc1492ac3310b`](https://stellar.expert/explorer/testnet/tx/c95c4eb7d9b1784eab479362ae0f9de06fbd409c3b0059ef132bc1492ac3310b) |

## Expiry and renewal

Synthetic embeddings. The expired payment carried a valid signature and arrived 100 seconds after the prior heartbeat. The policy window was 90 seconds.

- Test payer `GBGHKWPIKYXG2CVFLG5ENX4SS3PBOAMNZJKLR23OO6C5BGVG4UYVDDSA`
- Wallet `CD6ZWVJ5N4YVPRSC7YTYCVJBLXQL34PAR773T5BLLX4SFK6V6C2G2TL3`
- [Archived receipts](../deployments/expiry.json)

| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |
| ---: | --- | ---: | --- | --- | ---: | --- |
| 21 | 2026-12-16 23:28:44 | 6287294 | Friendbot creates payer with 10000 test XLM | SUCCESS | 100 | [`9e967260a7e0ce105e2f46bed9d154d8f2fd9048c3d7079a7e0578d8065fff8b`](https://stellar.expert/explorer/testnet/tx/9e967260a7e0ce105e2f46bed9d154d8f2fd9048c3d7079a7e0578d8065fff8b) |
| 22 | 2026-12-16 23:28:59 | 6287297 | Create test wallet | SUCCESS | 1696139 | [`01b31bd877af185570e3f1fb15bdc8d5202db07a9129c9bd914e46a891862b3a`](https://stellar.expert/explorer/testnet/tx/01b31bd877af185570e3f1fb15bdc8d5202db07a9129c9bd914e46a891862b3a) |
| 23 | 2026-12-16 23:29:04 | 6287298 | Payer funds wallet with 2 test XLM | SUCCESS | 454643 | [`b13e171d29f3cf139ca525d1c89446ca542655103dbb009bf38fc305dd4299ce`](https://stellar.expert/explorer/testnet/tx/b13e171d29f3cf139ca525d1c89446ca542655103dbb009bf38fc305dd4299ce) |
| 24 | 2026-12-16 23:29:09 | 6287299 | Refresh presence for rule 1 | SUCCESS | 917312 | [`052c30b1619017f92ec1aa265956e51d5b27d5f7a9f43d70b92f7a1d5985931b`](https://stellar.expert/explorer/testnet/tx/052c30b1619017f92ec1aa265956e51d5b27d5f7a9f43d70b92f7a1d5985931b) |
| 25 | 2026-12-16 23:29:14 | 6287300 | Wallet returns 1 test XLM to payer | SUCCESS | 2256789 | [`2c0cc878fb8a33847b231fb90fb9c5db712658d318d47261c9b370c0457e881c`](https://stellar.expert/explorer/testnet/tx/2c0cc878fb8a33847b231fb90fb9c5db712658d318d47261c9b370c0457e881c) |
| 26 | 2026-12-16 23:29:19 | 6287301 | Attempt 1 test XLM with a damaged signature | FAILED | 21136 | [`fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8`](https://stellar.expert/explorer/testnet/tx/fc96252e812c4f6205437f4ff1d04c57e2980bb9f2203ce76fe3ae5e3d21acb8) |
| 27 | 2026-12-16 23:30:49 | 6287319 | Attempt 1 test XLM after presence expired | FAILED | 21136 | [`15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910`](https://stellar.expert/explorer/testnet/tx/15b982b2060c589ca142a93350d6ae27bb9a74b5fdd78035496f8fa274a57910) |
| 28 | 2026-12-16 23:30:59 | 6287321 | Refresh expired presence | SUCCESS | 17435 | [`378d346547dddeca1fcf9ba14036118534509dba0c1da358d96f520131882dca`](https://stellar.expert/explorer/testnet/tx/378d346547dddeca1fcf9ba14036118534509dba0c1da358d96f520131882dca) |
| 29 | 2026-12-16 23:31:04 | 6287322 | Wallet returns final 1 test XLM to payer | SUCCESS | 23801 | [`8a8f235bd8dd772a403e187c4731302daf08e41a3c438768f4e36418c8c717ee`](https://stellar.expert/explorer/testnet/tx/8a8f235bd8dd772a403e187c4731302daf08e41a3c438768f4e36418c8c717ee) |

## EEG replay

Public PhysioNet recordings and simulated blink responses. Independent 20-second EEG probes unlocked the heartbeat and payment signatures five seconds apart. The chain cannot attest to the sensor or wearer.

- Test payer `GDJFRHZ4JZ66ZOLNQ764PGH5EKANNIOXWWHS5OIUUAOMIPLO3SLNHHRY`
- Wallet `CBDWRHIU6SJ663Q6AZWZZE4NHRQLSI4JAE2S4C4Q33NTFEIC6FSOZKEY`
- [Archived receipts](../deployments/eeg.json)

| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |
| ---: | --- | ---: | --- | --- | ---: | --- |
| 30 | 2026-12-17 00:47:59 | 6288245 | Friendbot creates payer with 10000 test XLM | SUCCESS | 100 | [`0eea84615273c6fdcd01f4327c20061408b7910a150dea7b87be1418d6e3eba0`](https://stellar.expert/explorer/testnet/tx/0eea84615273c6fdcd01f4327c20061408b7910a150dea7b87be1418d6e3eba0) |
| 31 | 2026-12-17 00:48:29 | 6288251 | Create test wallet | SUCCESS | 1709968 | [`f7f3da8e44af19ba3cf8fa508d065ee191a480eaf3ce96e5d0eb2570b0e57f12`](https://stellar.expert/explorer/testnet/tx/f7f3da8e44af19ba3cf8fa508d065ee191a480eaf3ce96e5d0eb2570b0e57f12) |
| 32 | 2026-12-17 00:48:34 | 6288252 | Payer funds wallet with 1 test XLM | SUCCESS | 458376 | [`06c08fe70b36a5b4758efa3acd205d275e7b19c24140a6b84da4ee6641b38f5b`](https://stellar.expert/explorer/testnet/tx/06c08fe70b36a5b4758efa3acd205d275e7b19c24140a6b84da4ee6641b38f5b) |
| 33 | 2026-12-17 00:48:44 | 6288254 | Refresh presence for rule 1 | SUCCESS | 924806 | [`14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac`](https://stellar.expert/explorer/testnet/tx/14d3c3da9ea0786b5c411917b945a5daa57dbeee97cb97bac7533f19073536ac) |
| 34 | 2026-12-17 00:48:49 | 6288255 | Wallet returns 1 test XLM to payer | SUCCESS | 2275399 | [`0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12`](https://stellar.expert/explorer/testnet/tx/0f7d8ca645328d93799b88c9613464ce5a3e3040a2737eff8645e64738195b12) |

## Browser payment with cross-day EEG

The landing page opened enrollment for OpenNeuro participant 46. After backup recovery, minute 4 of the return visit unlocked the vault and signed the heartbeat. Minute 5 signed the payment. The browser downloaded the four signed wallet envelopes. The local balance stayed at 500 simulated XLM and the vault locked.

- Test payer `GALS53RZSHJAXFDNE474XCFAGF4G2JFF4ZAWZLFCKSX4J6PRNV2VMHHR`
- Wallet `CDTJUCF7TBCRWH7QHHCMRYZEDLXQWGGCEH5UBMGKWC6OKZ245UP26NMV`
- [Archived receipts](../deployments/console.json)

| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |
| ---: | --- | ---: | --- | --- | ---: | --- |
| 35 | 2026-12-17 09:21:24 | 6294406 | Friendbot creates payer with 10000 test XLM | SUCCESS | 100 | [`1b70aaa749b941cb768a8fdda24cb48fd78c28682a0bda2ccefd69a93efa4a47`](https://stellar.expert/explorer/testnet/tx/1b70aaa749b941cb768a8fdda24cb48fd78c28682a0bda2ccefd69a93efa4a47) |
| 36 | 2026-12-17 09:21:29 | 6294407 | Create test wallet | SUCCESS | 1796021 | [`8300c53d960fb0aed6f3eb88f3607ac260bb07a66c25efd5dd1482830a5075dc`](https://stellar.expert/explorer/testnet/tx/8300c53d960fb0aed6f3eb88f3607ac260bb07a66c25efd5dd1482830a5075dc) |
| 37 | 2026-12-17 09:21:34 | 6294408 | Payer funds wallet with 1 test XLM | SUCCESS | 481616 | [`8bc8c2549eabd2bea84d534755a506fffacc3f1f85fde256da0f86b644713b80`](https://stellar.expert/explorer/testnet/tx/8bc8c2549eabd2bea84d534755a506fffacc3f1f85fde256da0f86b644713b80) |
| 38 | 2026-12-17 09:21:44 | 6294410 | Refresh presence for rule 1 | SUCCESS | 971459 | [`b8864e08fae43dc5af5733591d035586a3e73d5e6f4973d0be946cd62e1291a2`](https://stellar.expert/explorer/testnet/tx/b8864e08fae43dc5af5733591d035586a3e73d5e6f4973d0be946cd62e1291a2) |
| 39 | 2026-12-17 09:21:49 | 6294411 | Wallet returns 1 test XLM to payer | SUCCESS | 2391220 | [`a738906fff939f8465bda63bbeeacb6e4bf7519bdc837ec8e4fba970d3ececf4`](https://stellar.expert/explorer/testnet/tx/a738906fff939f8465bda63bbeeacb6e4bf7519bdc837ec8e4fba970d3ececf4) |

## Browser payment with Muse 2 recordings

Chrome replayed HEROIC participant 5. Visit 2 supplied the enrollment recordings. Visit 4 recording A unlocked the vault and signed the heartbeat. Recording B signed a 0.25 test XLM return to the fee payer. Both approvals used the same enrolled commitment.

- Test payer `GB6CT3EZONU3CIEJAIWKCP4NOTQEZNMPHHGS3NOAAUQ6NNR7Q46A6OZC`
- Wallet `CC32IWT6FTE6VGYNGDDC4A25CCNRSCXDV27NWGJYJTAHRTYUZGNLIHHO`
- [Archived receipts](../deployments/muse-console.json)

| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |
| ---: | --- | ---: | --- | --- | ---: | --- |
| 40 | 2026-12-17 13:46:44 | 6297590 | Friendbot creates payer with 10000 test XLM | SUCCESS | 100 | [`c67ead732d76905c03fcb6e3da8535709cc7715ca06bb251b4f3aeed7f87d7ed`](https://stellar.expert/explorer/testnet/tx/c67ead732d76905c03fcb6e3da8535709cc7715ca06bb251b4f3aeed7f87d7ed) |
| 41 | 2026-12-17 13:46:49 | 6297591 | Create test wallet | SUCCESS | 1866185 | [`e196f7c0e00a0b105c2565ef43f22c874efd95fc4c7cb2062bbd96fe70ea9fa8`](https://stellar.expert/explorer/testnet/tx/e196f7c0e00a0b105c2565ef43f22c874efd95fc4c7cb2062bbd96fe70ea9fa8) |
| 42 | 2026-12-17 13:46:54 | 6297592 | Payer funds wallet with 0.25 test XLM | SUCCESS | 500563 | [`2c42ef309a426d246a36da2d2f991dbdf9abcbb555e6d0c48457ddc3b43bb90c`](https://stellar.expert/explorer/testnet/tx/2c42ef309a426d246a36da2d2f991dbdf9abcbb555e6d0c48457ddc3b43bb90c) |
| 43 | 2026-12-17 13:47:04 | 6297594 | Refresh presence for rule 1 | SUCCESS | 1009492 | [`59fbdbc4681c95b15fba3600100223c01507d30ebdbe2d879236235682fbd1c7`](https://stellar.expert/explorer/testnet/tx/59fbdbc4681c95b15fba3600100223c01507d30ebdbe2d879236235682fbd1c7) |
| 44 | 2026-12-17 13:47:14 | 6297596 | Wallet returns 0.25 test XLM to payer | SUCCESS | 2485650 | [`0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc`](https://stellar.expert/explorer/testnet/tx/0c05eb66b854d778a7d8ce38ff5b58845b14f926ff1434021b39a67de9fa33dc) |

## Guarded account with delegated spending and revocation

A disposable agent paid the fee payer as its only merchant. A second payment crossed both spending thresholds and required the agent, a synthetic ML-DSA-44 signer and a software WebAuthn owner. The owner and guardian revoked the agent. A signed 0.10 test XLM escalation passed simulation before revocation and failed afterward. The owner and ML-DSA signer returned the remaining balance. This exercise used no EEG.

- Test payer `GAXWFO76YDU33A3ASHFALMQWFLPXS2PZB4X5P4VLXPKVEP6AT7VQJWHN`
- Wallet `CAFELZRAXMKS4PEJ46XBTH3B5XE42YBKNOD4JBHWWKVT6YOUIB2H7IUI`
- [Archived receipts](../deployments/guarded.json)

| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |
| ---: | --- | ---: | --- | --- | ---: | --- |
| 45 | 2026-12-17 13:48:24 | 6297610 | Friendbot creates payer with 10000 test XLM | SUCCESS | 100 | [`4b911e60d18057b1be48323f0e3763a484f28f2a8a4d3095bc7a0f2de1e2d7c4`](https://stellar.expert/explorer/testnet/tx/4b911e60d18057b1be48323f0e3763a484f28f2a8a4d3095bc7a0f2de1e2d7c4) |
| 46 | 2026-12-17 13:48:34 | 6297612 | Upload Guarded v2 Wasm | SUCCESS | 102819929 | [`89bddd3623382cd1167d810cdebc28e3674713ce82bc64adac1a5641b8ff234e`](https://stellar.expert/explorer/testnet/tx/89bddd3623382cd1167d810cdebc28e3674713ce82bc64adac1a5641b8ff234e) |
| 47 | 2026-12-17 13:48:39 | 6297613 | Create Guarded v2 account | SUCCESS | 521962 | [`5a108eff9c07fa80e874804ed9e5eace606d8cc9abebe5afdd7325a9ea6411bc`](https://stellar.expert/explorer/testnet/tx/5a108eff9c07fa80e874804ed9e5eace606d8cc9abebe5afdd7325a9ea6411bc) |
| 48 | 2026-12-17 13:48:44 | 6297614 | Payer funds wallet with 1 test XLM | SUCCESS | 500843 | [`f8f7be7e754a274f7fbffa58fe62f1fdba1d11ec68e960cfb75e5dc0d60e547e`](https://stellar.expert/explorer/testnet/tx/f8f7be7e754a274f7fbffa58fe62f1fdba1d11ec68e960cfb75e5dc0d60e547e) |
| 49 | 2026-12-17 13:48:54 | 6297616 | Agent pays 0.10 test XLM under rule 3 | SUCCESS | 11940 | [`61a55877a52e87d65021a96b657cc05aef17dafaf42786c80aa18f8046105913`](https://stellar.expert/explorer/testnet/tx/61a55877a52e87d65021a96b657cc05aef17dafaf42786c80aa18f8046105913) |
| 50 | 2026-12-17 13:49:04 | 6297618 | Refresh Guarded presence under rule 0 | SUCCESS | 20139 | [`5113b37d2a725e0bc25e2185b309b7e5ac37b5436a017571e5a04a44880cd714`](https://stellar.expert/explorer/testnet/tx/5113b37d2a725e0bc25e2185b309b7e5ac37b5436a017571e5a04a44880cd714) |
| 51 | 2026-12-17 13:49:09 | 6297619 | Three factors approve 0.50 test XLM under rule 4 | SUCCESS | 23073 | [`c303ce9f6cd4c1296f157eaabd6e0e0db769769ebb25e9307f0a330f0f87c4c6`](https://stellar.expert/explorer/testnet/tx/c303ce9f6cd4c1296f157eaabd6e0e0db769769ebb25e9307f0a330f0f87c4c6) |
| 52 | 2026-12-17 13:49:19 | 6297621 | Owner and guardian revoke agent under rule 8 | SUCCESS | 9166 | [`44018abb14325b7cf41e9b390db5ba9d7d761a2a351fbde20b6a997014696c5d`](https://stellar.expert/explorer/testnet/tx/44018abb14325b7cf41e9b390db5ba9d7d761a2a351fbde20b6a997014696c5d) |
| 53 | 2026-12-17 13:49:29 | 6297623 | Owner and ML-DSA signer return 0.40 test XLM under rule 2 | SUCCESS | 22688 | [`706fa1a7aa20929d72aae24f09fff7baa9fad35bd26b83b2440f69a640975080`](https://stellar.expert/explorer/testnet/tx/706fa1a7aa20929d72aae24f09fff7baa9fad35bd26b83b2440f69a640975080) |

## Browser payment with the single-date Muse v4 profile

Chrome replayed HEROIC participant 5. The model and vault used Visit 2 alone. After restore, Visit 4 A unlocked the vault and signed the heartbeat. Visit 4 B signed the return of 0.10 test XLM to the fee payer.

- Test payer `GAZ4OFVL23JBC7RCLLTEISQYK2D3RXDBV4SN27MBSC6D5FBOAPGBPBHK`
- Wallet `CDQ3PMX7JEWTJPTDILUOMX3PQW47FN4XPQYMRJMUDS7WN3SZ4QEGUHRB`
- [Archived receipts](../deployments/muse-v4-console.json)

| # | Lagos time (WAT) | Ledger | Operation | Result | Fee (stroops) | Transaction hash |
| ---: | --- | ---: | --- | --- | ---: | --- |
| 54 | 2026-12-17 14:08:14 | 6297848 | Friendbot creates payer with 10000 test XLM | SUCCESS | 100 | [`bd86853f8f3ef70c5c1fd43b8bfbcf51aa7e18fb5179961fd9eeece5e0a3141f`](https://stellar.expert/explorer/testnet/tx/bd86853f8f3ef70c5c1fd43b8bfbcf51aa7e18fb5179961fd9eeece5e0a3141f) |
| 55 | 2026-12-17 14:08:24 | 6297850 | Create test wallet | SUCCESS | 1871021 | [`bb593d13a409593b7350bba1d34e4b4cbf575cd642c14f81c361b9f392c8b39b`](https://stellar.expert/explorer/testnet/tx/bb593d13a409593b7350bba1d34e4b4cbf575cd642c14f81c361b9f392c8b39b) |
| 56 | 2026-12-17 14:08:29 | 6297851 | Payer funds wallet with 0.10 test XLM | SUCCESS | 501870 | [`49a8348b506999f33c40b079c3b8f80ca5c9c33590c6063b6f761602b45a0ffd`](https://stellar.expert/explorer/testnet/tx/49a8348b506999f33c40b079c3b8f80ca5c9c33590c6063b6f761602b45a0ffd) |
| 57 | 2026-12-17 14:08:39 | 6297853 | Refresh presence for rule 1 | SUCCESS | 1012116 | [`e9bf089563ce79d39f5dab9f330b8cb99f9789effa6f0d1e8a3355d5018adf4a`](https://stellar.expert/explorer/testnet/tx/e9bf089563ce79d39f5dab9f330b8cb99f9789effa6f0d1e8a3355d5018adf4a) |
| 58 | 2026-12-17 14:08:49 | 6297855 | Wallet returns 0.10 test XLM to payer | SUCCESS | 2492161 | [`61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f`](https://stellar.expert/explorer/testnet/tx/61b970e27a0a4e40cb508218e7b75220caf74db2fb2fc14dc54384e5d26e5a6f) |

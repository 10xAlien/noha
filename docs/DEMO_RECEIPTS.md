# Testnet verification · 17 December 2026

The connected browser run used the [release contracts](../deployments/testnet.json) and HEROIC participant 5. Each link below opened on Stellar Expert. A separate Stellar RPC read confirmed each result and ledger. The [earlier journal](TRANSACTIONS.md) covers a separate set of 58 transactions.

## Wallet

Account `CDNZ5N6STM3OTLKV3RAID2HQA4VSA2M7XEI2WJ3JYJX6JE5D5IQIY63L` returned 0.25 test XLM to its own fee payer. The local signer used Visit 4 A for heartbeats and Visit 4 B for payment. Ledger close times include confirmation delays. Verify the [downloaded proof](../deployments/demo-payment.json) with `make verify-console FILE=deployments/demo-payment.json`. This checks six signed envelopes, including four ML-DSA authorizations, without a network request.

| Action | UTC | Ledger | Status | Stellar Expert |
| --- | --- | --- | --- | --- |
| Deploy | 22:29:54 | 6304588 | SUCCESS | [`7054577b4cd735ce593477f207e12722d4fbeac870e7f139a1dfc228de1eff71`](https://stellar.expert/explorer/testnet/tx/7054577b4cd735ce593477f207e12722d4fbeac870e7f139a1dfc228de1eff71) |
| Fund | 22:30:14 | 6304592 | SUCCESS | [`1879920a29a155651ac0e108e02cb8e9e7f31e86ea93379747bbceebd15e582e`](https://stellar.expert/explorer/testnet/tx/1879920a29a155651ac0e108e02cb8e9e7f31e86ea93379747bbceebd15e582e) |
| Heartbeat | 22:31:14 | 6304604 | SUCCESS | [`2b87a03865bdff1eed000c7e2ad2888ac2b3f2ad734b027092505d31d5da4db5`](https://stellar.expert/explorer/testnet/tx/2b87a03865bdff1eed000c7e2ad2888ac2b3f2ad734b027092505d31d5da4db5) |
| Heartbeat | 22:31:44 | 6304610 | SUCCESS | [`0b2a406c39f409c1448c1ef3ed04c1b6b840464281d247e5ce25f90e07c7e8b8`](https://stellar.expert/explorer/testnet/tx/0b2a406c39f409c1448c1ef3ed04c1b6b840464281d247e5ce25f90e07c7e8b8) |
| Heartbeat | 22:31:59 | 6304613 | SUCCESS | [`d672646099192c3759ac037211e3c7ddb061b9dffc56e11acbb226d3c6fd5b4e`](https://stellar.expert/explorer/testnet/tx/d672646099192c3759ac037211e3c7ddb061b9dffc56e11acbb226d3c6fd5b4e) |
| Pay 0.25 XLM | 22:32:09 | 6304615 | SUCCESS | [`384d408b78b52108bb16db79ab904fb07a102a921a9e3919e2d02f3f86341176`](https://stellar.expert/explorer/testnet/tx/384d408b78b52108bb16db79ab904fb07a102a921a9e3919e2d02f3f86341176) |

## Attack Lab

Each row identifies the final attempted transfer on its own disposable account. The first six fixtures check local decisions, then submit transfers without wallet signatures. The remaining four exercise account authorization, nonce reuse, heartbeat expiry and a simulated compromised fee payer. The chain sees authorization data only. The edited-signal attempt timed out in the browser before the independent ledger check confirmed its refusal.

The table omits disposable account setup and positive controls. These receipts document the earlier disposable-account demo. Run `make demo` and then `BASE_URL=http://localhost:3000 make test-journey` from another terminal with the [test dependencies](../README.md#tests) to exercise the current Guarded wallet.

| Action | UTC | Ledger | Status | Stellar Expert |
| --- | --- | --- | --- | --- |
| Impostor | 22:16:04 | 6304422 | FAILED | [`c74593fd25dee32a3fad653ab5b167f11f90591cbc1cf108747d4c784a193b1e`](https://stellar.expert/explorer/testnet/tx/c74593fd25dee32a3fad653ab5b167f11f90591cbc1cf108747d4c784a193b1e) |
| Replayed EEG | 22:17:44 | 6304442 | FAILED | [`b7705fd7309fc7c044953393c3052d0327b952f4c18c33db0b71bab380623e2e`](https://stellar.expert/explorer/testnet/tx/b7705fd7309fc7c044953393c3052d0327b952f4c18c33db0b71bab380623e2e) |
| Synthetic EEG | 22:18:54 | 6304456 | FAILED | [`8b2fab3faa317b017179e4b04d4e7d7a72ca2a8034378737bc0e70f75e841a31`](https://stellar.expert/explorer/testnet/tx/8b2fab3faa317b017179e4b04d4e7d7a72ca2a8034378737bc0e70f75e841a31) |
| Edited signal | 22:31:24 | 6304606 | FAILED | [`79a1f84da64e998d94c21be89acf2e2e33c7514fa5dbe2b7f0d9b4485b46dc41`](https://stellar.expert/explorer/testnet/tx/79a1f84da64e998d94c21be89acf2e2e33c7514fa5dbe2b7f0d9b4485b46dc41) |
| Locked device | 22:33:04 | 6304626 | FAILED | [`efcbd6d8d7e839cd60377c5d4c3b796ec66af5ddaf780eba67f94362c32e2b59`](https://stellar.expert/explorer/testnet/tx/efcbd6d8d7e839cd60377c5d4c3b796ec66af5ddaf780eba67f94362c32e2b59) |
| Helper integrity | 22:35:04 | 6304650 | FAILED | [`67812ab2104aad71929a553547b7d40462b22b80dc9b72fa54059d2b780a79d8`](https://stellar.expert/explorer/testnet/tx/67812ab2104aad71929a553547b7d40462b22b80dc9b72fa54059d2b780a79d8) |
| Forged signature | 22:36:59 | 6304673 | FAILED | [`52ebfc31629482b29b33faead373faa21f37716abb8e0e43d007dd5b3f5edaff`](https://stellar.expert/explorer/testnet/tx/52ebfc31629482b29b33faead373faa21f37716abb8e0e43d007dd5b3f5edaff) |
| Signature replay | 22:21:54 | 6304492 | FAILED | [`378cafce7ac876e589ea5473e652b756e9a12a2701bae350f4bd4e14c1913f46`](https://stellar.expert/explorer/testnet/tx/378cafce7ac876e589ea5473e652b756e9a12a2701bae350f4bd4e14c1913f46) |
| Stale heartbeat | 22:24:19 | 6304521 | FAILED | [`bbff33239673d483e6ebdc67b37e8f3806631e5b93f79f543e367725b27ea1f2`](https://stellar.expert/explorer/testnet/tx/bbff33239673d483e6ebdc67b37e8f3806631e5b93f79f543e367725b27ea1f2) |
| Quantum break (simulated) | 22:25:29 | 6304535 | FAILED | [`ca1956404c135df934e3f0a9e32e6b3c5f20339085e3eaeb64229f2e7f6aca97`](https://stellar.expert/explorer/testnet/tx/ca1956404c135df934e3f0a9e32e6b3c5f20339085e3eaeb64229f2e7f6aca97) |

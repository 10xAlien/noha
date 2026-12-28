# Browser wallet receipts

Each link opens a transaction or contract on Stellar Expert. Testnet erases its history from time to time, so a link can stop working. Every run used public recordings and disposable accounts.

## Release account

On 28 December 2026 a local build of commit `d68feb6` ran in new Chrome profiles on macOS. Later commits in this release changed text and how **History** shows a receipt, not how the wallet signs or pays. The run enrolled participant 5 with Visit 2 and unlocked with Visit 4. The [independent RPC checks](../tests/journey-chain.ts) confirmed each amount, recipient, status and balance.

- **Smart account** [`CATVCCGTLBVWPKU354ANH3BCKLKXNZZQSK7SAF7TKMVYK3L3VUVEC5IY`](https://stellar.expert/explorer/testnet/contract/CATVCCGTLBVWPKU354ANH3BCKLKXNZZQSK7SAF7TKMVYK3L3VUVEC5IY)
- **Helper, fee payer and only merchant** [`GBSWG4UXVFBUZOVZIICQ36LPNWAPCTP757TEHQ7EVOU5IIAB264ZG54H`](https://stellar.expert/explorer/testnet/account/GBSWG4UXVFBUZOVZIICQ36LPNWAPCTP757TEHQ7EVOU5IIAB264ZG54H)

| Action | UTC | Ledger | Status | Balance after | Transaction |
| --- | --- | --- | --- | --- | --- |
| Create the smart account | 05:52:21 | 6482696 | `SUCCESS` | 0.00 | [`e6a72439…ad6253b4`](https://stellar.expert/explorer/testnet/tx/e6a72439f7871df247a82e261610aa9c093859a2faa230fdf2c572e3ad6253b4) |
| Deposit 10 XLM from the helper | 05:52:31 | 6482698 | `SUCCESS` | 10.00 | [`cdef0aef…ab27eab9`](https://stellar.expert/explorer/testnet/tx/cdef0aef8dfce9cd9e4401e6c4bcfa980aa19b19a428c314b62b40dbab27eab9) |
| Send a heartbeat | 05:52:46 | 6482701 | `SUCCESS` | 10.00 | [`e12e3370…c5fe7c56`](https://stellar.expert/explorer/testnet/tx/e12e3370984f85a9d95aeb29dd8752580fae1c23f6e520bada56d489c5fe7c56) |
| You send 0.25 XLM to the helper | 05:52:51 | 6482702 | `SUCCESS` | 9.75 | [`d57c3d77…936b7691`](https://stellar.expert/explorer/testnet/tx/d57c3d77c73a61e5cb0ec27182128f5ea8e773ac726fe8dc6dd126f4936b7691) |

The payment used the address under **Allowed merchant**, copied from the screen. It went to the wallet's own helper, so it shows an owner payment and not a deposit from outside. The same account [continues below](#compare-your-payment-with-the-agents) with an expired heartbeat and an agent payment.

## Compare your payment with the agent's

This shows what the heartbeat controls and what it doesn't. Use a new wallet with the default limit of 2.00 XLM a day. The merchant is your own helper. No shop is involved.

Before each step, write down the balance in **Wallet** and what the agent can still spend in **Agent guardrails**. **History** has the time and the ledger.

1. **Start.** Select **Create and fund**, then copy **Allowed merchant** in **Agent guardrails**. The balance is 10.00 XLM, the agent can spend 2.00, and **History** has no **Heartbeat**.
2. **You pay.** Send 0.25 XLM to that address and select **Approve with EEG**. **History** gets a **Heartbeat** and a **Sent**. The balance is 9.75. The agent can still spend 2.00.
3. **You pay too late.** In **Attack Lab**, run **Stale heartbeat**. It sends a heartbeat, waits until that is more than 90 seconds old and then tries to send one stroop, 0.0000001 XLM, to the same address. **Refused** opens the failed transaction. The balance and the allowance stay the same.
4. **The agent pays.** In **Agent guardrails**, select **Pay as agent** for 0.10 XLM. **History** gets a **Sent** and no new **Heartbeat**. The balance is 9.65, and the agent can still spend 1.90 today.

The [release account](#release-account) did this on 28 December 2026.

| Step | UTC | Ledger | Since the last heartbeat | Status | Balance | Agent can still spend | Transaction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| You send a heartbeat | 05:52:46 | 6482701 |  | `SUCCESS` | 10.00 | 2.00 | [`e12e3370…c5fe7c56`](https://stellar.expert/explorer/testnet/tx/e12e3370984f85a9d95aeb29dd8752580fae1c23f6e520bada56d489c5fe7c56) |
| You send 0.25 XLM | 05:52:51 | 6482702 | 5 s | `SUCCESS` | 9.75 | 2.00 | [`d57c3d77…936b7691`](https://stellar.expert/explorer/testnet/tx/d57c3d77c73a61e5cb0ec27182128f5ea8e773ac726fe8dc6dd126f4936b7691) |
| Attack Lab sends a heartbeat | 05:53:06 | 6482705 |  | `SUCCESS` | 9.75 | 2.00 | [`f08a48d9…1c4160d6`](https://stellar.expert/explorer/testnet/tx/f08a48d9791b318e387713b1a262304ad5e318174c62cb13539855ab1c4160d6) |
| You send one stroop | 05:54:46 | 6482725 | 100 s | `FAILED` | 9.75 | 2.00 | [`126ef442…dcb6f21d`](https://stellar.expert/explorer/testnet/tx/126ef4420e90514b6a1311f862b8dac92799ff48759c9a4cc5a0f271dcb6f21d) |
| The agent sends 0.10 XLM | 05:54:56 | 6482727 | 110 s | `SUCCESS` | 9.65 | 1.90 | [`168e4e18…79e09aee`](https://stellar.expert/explorer/testnet/tx/168e4e185f3fbe9db9e67b7a1e9bd4cb268d0cf25b4fa355ab96144a79e09aee) |

The last two steps have the same account, the same recipient and the same expired heartbeat. The owner's payment failed, and ten seconds later the agent's went through. The heartbeat limits what you approve. The agent is limited by its merchant, its daily allowance, its expiry and your power to revoke it.

A ledger closes about every five seconds, so this run can't show the exact second. `make proof-control` tests that on a simulated clock. The contract accepts a payment 90 seconds after the heartbeat and refuses it at 91.

Both [18 December runs](#confirmed-transactions) revoked an agent on testnet. They didn't try another agent payment afterwards. The [contract tests](../contracts/noha-guarded/src/test/lifecycle.rs) do.

## Two wallets

Two new browser profiles on the same day replayed the same recording. Each made its own signing key, so they got different accounts, [`CD3WV7DKG7UG5IWYXGC34OBUN27KLNA6B6OPQNRYWC5WPLL7SPE536AV`](https://stellar.expert/explorer/testnet/contract/CD3WV7DKG7UG5IWYXGC34OBUN27KLNA6B6OPQNRYWC5WPLL7SPE536AV) and [`CAVBCP2IHISHYC5RECOTDWYFVJOEF4SUT7KJKW5Y6S4UTH7PPHCABX6B`](https://stellar.expert/explorer/testnet/contract/CAVBCP2IHISHYC5RECOTDWYFVJOEF4SUT7KJKW5Y6S4UTH7PPHCABX6B).

| Action | UTC | Ledger | First wallet | Second wallet | Transaction |
| --- | --- | --- | --- | --- | --- |
| Both are created and funded | | | 10.00 | 10.00 | |
| The second wallet sends 1 XLM | 05:53:31 | 6482710 | 11.00 | 9.00 | [`80bc7c6d…2eb6c83d`](https://stellar.expert/explorer/testnet/tx/80bc7c6d742631c84022c95ee9092cfdd0d538012871e4b733e618b92eb6c83d) |
| The first wallet sends a heartbeat | 05:53:46 | 6482713 | 11.00 | 9.00 | [`3f58c970…e0827ccc`](https://stellar.expert/explorer/testnet/tx/3f58c9706cbdc9a72ea36a31a6a0882fb1c9c843f08a6f98a1e7f308e0827ccc) |
| The first wallet returns 0.25 XLM | 05:53:51 | 6482714 | 10.75 | 9.25 | [`9bc1f72d…70650e80`](https://stellar.expert/explorer/testnet/tx/9bc1f72dec32349af358bb1505f25ed0df72b4708f65cf20e2f41ffd70650e80) |

## Check a transaction without the explorer

Stellar Expert indexes testnet on its own schedule. It can show "Transaction not found" for a payment that a ledger already holds. In **History**, select a row's name to see its full hash, ledger and result. The wallet read all three from Stellar RPC. It lists a transaction only after a ledger has answered for it.

You can ask RPC yourself. Copy the hash from that row. This request only reads. It signs and sends nothing.

```sh
HASH=paste-the-hash-here
curl -s https://soroban-testnet.stellar.org -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"getTransaction","params":{"hash":"'"$HASH"'"}}' |
  grep -oE '"(status|ledger|createdAt|oldestLedger)":"?[A-Z_0-9]+"?'
```

| Answer | What it means |
| --- | --- |
| `SUCCESS` | That ledger holds the transaction and applied it. |
| `FAILED` | That ledger holds the transaction and undid it. No test XLM left your account. The helper still paid the network fee. |
| `NOT_FOUND` with ledger 0 | RPC doesn't know. The transaction may still be waiting, or it may be older than `oldestLedger`. This is not a failure, and a hash alone is not a success. |

Testnet RPC keeps about seven days. For older transactions ask Horizon, which answers with `"successful"` and the ledger.

```sh
curl -s "https://horizon-testnet.stellar.org/transactions/$HASH" |
  grep -oE '"(successful|ledger|created_at)": *("[^"]*"|[a-z0-9]+)'
```

If the wallet says that Stellar has not confirmed a payment yet, the payment can still go through. The wallet doesn't pay again by itself. Look in **History** before you send another, or ask RPC. The message ends in a link, and the hash is the last part of its address. A payment that no ledger included within four minutes has expired and can't go through any more.

On 28 December 2026 we compared **History** with RPC for one payment from [`CCD4WOGFJTOLLCE4VOQW4VD4756D5JKMO7PTCKEFOTLWVIZYEZLSEJQQ`](https://stellar.expert/explorer/testnet/contract/CCD4WOGFJTOLLCE4VOQW4VD4756D5JKMO7PTCKEFOTLWVIZYEZLSEJQQ), with a local build of this release.

| Transaction | **History** says | RPC says |
| --- | --- | --- |
| [`eee3c65f…6c894d27`](https://stellar.expert/explorer/testnet/tx/eee3c65fc6430a2e11087fb2515d01efa00cd58362c199ae02b7d5a26c894d27) | Heartbeat, succeeded in ledger 6,482,912 | `SUCCESS`, ledger 6482912 |
| [`96a78271…b9869294`](https://stellar.expert/explorer/testnet/tx/96a78271b5083376caf94d392b0212c0bd1ca96d73f9b98b9ea71fc4b9869294) | Sent, succeeded in ledger 6,482,914 | `SUCCESS`, ledger 6482914 |

## Restore in another browser

A backup holds the signing key, so it opens the same account somewhere else. You can check this with your own wallet.

1. In your first browser profile, make [your first payment](../README.md#your-first-payment). Note the address, and the **ML-DSA-44 commitment** in **Security**.
2. In **Security**, select **Export backup**. Keep the file and the recovery code private and apart from each other.
3. Open Noha in a second browser profile that never held this wallet. Select **Restore backup**, add the file, enter the code and select **Restore wallet**.
4. Choose **Visit 5** and select **Unlock**. The address, the commitment and the balance are the same as before.
5. Send another amount to the same recipient. **History** shows a new heartbeat and a new transfer.
6. Delete the file and destroy the code if you don't need them any more.

On 28 December 2026 this worked on Stellar testnet with the build that made the [release account](#release-account). The two browsers were separate Chrome processes on one Mac. The backup and its code were deleted afterwards.

- **Smart account in both browsers** [`CCLGDFNDZ7H25CNZIKIRMGYOBF5BYH76OZLGBWTN2JBZJSNDUGJHMPJU`](https://stellar.expert/explorer/testnet/contract/CCLGDFNDZ7H25CNZIKIRMGYOBF5BYH76OZLGBWTN2JBZJSNDUGJHMPJU)
- **Signer commitment in both browsers** `b8067c22a7a2e7bc2c2187f3a7cb070106af3c9f7a250ebdc5bc37e0b9455899`

| Action | Browser | UTC | Ledger | Balance after | Transaction |
| --- | --- | --- | --- | --- | --- |
| You send 0.25 XLM | First, unlocked with Visit 4 | 06:00:11 | 6482790 | 9.75 | [`e74b2f94…c0088e7a`](https://stellar.expert/explorer/testnet/tx/e74b2f94a766115bdfb521793967fdf387ab95a134780a6587ae00a5c0088e7a) |
| You send a heartbeat | Second, unlocked with Visit 5 | 06:00:41 | 6482796 | 9.75 | [`b73dd75b…f9b4c487`](https://stellar.expert/explorer/testnet/tx/b73dd75b5416ec7bbdca82bc111a6591241af050936552d7111284def9b4c487) |
| You send 0.50 XLM | Second | 06:00:46 | 6482797 | 9.25 | [`ed72b5e0…30fba8ad`](https://stellar.expert/explorer/testnet/tx/ed72b5e0831efa651489d37453bb4eabef79c8d800e4f3715850273630fba8ad) |

| Way back to a wallet | Tested |
| --- | --- |
| Sign out, reload and unlock with a later visit in the same browser | Yes |
| Restore in another browser on the same computer | Yes |
| Restore on another computer or a phone | No |

Restoring copies the key. The first browser can still sign, and so can anyone who has both the file and the code.

## How long it takes

One run of `make demo` from a new clone on 28 December 2026, on a Mac with an M4 chip and 16 GB of memory. Docker had four processors and 4 GB. The Node image and the installed packages were cached. The app itself was built again. Your times depend on your computer, your network and testnet.

| From | To | Seconds |
| --- | --- | --- |
| `make demo` | First page over HTTP | 21 |
| Opening the page | Controls ready to use | 0.4 |
| **Create and fund** | 10.00 XLM on screen | 26 |
| **Approve with EEG** | [`bff76772…93b73624`](https://stellar.expert/explorer/testnet/tx/bff7677228be175b39f2c4f8fd06acc1dc31c1889ccac161485b9c6793b73624) confirmed, after its heartbeat | 15 |

A first build also downloads the Node image and the packages. That was not timed.

## 18 December 2026

On 18 December 2026 the same [Playwright journey](../tests/journey.spec.ts) ran against [Vercel](https://noha-stellar.vercel.app) and a fresh clone started with `make demo`. Both used public recordings and Stellar testnet.

- **Vercel** [`CDWLNVCXA2ADLV5FFZBJ2YQQMXPMHIABUGJBLAMSBMLUQ3DQL3KRZVLN`](https://stellar.expert/explorer/testnet/contract/CDWLNVCXA2ADLV5FFZBJ2YQQMXPMHIABUGJBLAMSBMLUQ3DQL3KRZVLN)
- **Docker** [`CDUAEJ34C4WLZITXPA4E6YKSKQPP4GQFA4GZMZ7F56U36OFJ52YYBTHR`](https://stellar.expert/explorer/testnet/contract/CDUAEJ34C4WLZITXPA4E6YKSKQPP4GQFA4GZMZ7F56U36OFJ52YYBTHR)

### Confirmed transactions

The [independent RPC checks](../tests/journey-chain.ts) verified the payment amount, recipient, transaction status and account balance. The balance rose from 10 to 11.25 XLM, then fell to 11 after the owner payment. All ten refusal tests left it at 11. The agent payment brought it to 10.90 XLM.

| Action | Vercel | Docker |
| --- | --- | --- |
| Create the smart account | [`907c4fbc…38cd36d7`](https://stellar.expert/explorer/testnet/tx/907c4fbcd578f874a6344017c319901364f454bf9efb097be7e85a8f38cd36d7) | [`df5960f4…0faef389`](https://stellar.expert/explorer/testnet/tx/df5960f4ae54216e0fbf74b25a2f3ccc5b65470e2236483d15f9d2440faef389) |
| Deposit 10 XLM from the helper | [`a8f7d479…358d8e2b`](https://stellar.expert/explorer/testnet/tx/a8f7d47999ffb97ba10681d191abba45d7dbd42883b03fdac83c5723358d8e2b) | [`9138291d…6b9359db`](https://stellar.expert/explorer/testnet/tx/9138291d850aa0031d384c3ec0d470eba2bc83720621332d725f50a26b9359db) |
| Receive 1.25 XLM from another wallet | [`d5504cb8…96198d6e`](https://stellar.expert/explorer/testnet/tx/d5504cb8232509491e8485ea9081ce5e784423e01fa73f70294fe2c596198d6e) | [`76f8d17b…04448f26`](https://stellar.expert/explorer/testnet/tx/76f8d17b30e312c27b59dcdac98d3e233dd636058d59c6af28df2e7f04448f26) |
| Confirm presence | [`5e65f51c…78ceacc0`](https://stellar.expert/explorer/testnet/tx/5e65f51cdab72666c0584e05907f045da1f9937e475ea9badc7da93378ceacc0) | [`c7572268…61f2b458`](https://stellar.expert/explorer/testnet/tx/c7572268e613b7b76fc5d9489390d406ad4e48817aad1b6c2c54ff1261f2b458) |
| Return 0.25 XLM to the sender | [`25cfa297…8641f930`](https://stellar.expert/explorer/testnet/tx/25cfa297352ad88f31bd98be36ef3e3393feb5d0b86de0029fc7a6218641f930) | [`67fb2fdc…9fa5bf93`](https://stellar.expert/explorer/testnet/tx/67fb2fdc71be56ba5c4bd60a538f9d2853d91f8c46a6db64e45e86439fa5bf93) |
| Pay 0.10 XLM as the agent | [`6905c6df…71f094f1`](https://stellar.expert/explorer/testnet/tx/6905c6df8636a0aa2a419d80a9aaa2a67df75b26e3f6a83a1c83b19271f094f1) | [`8e026788…fbb147f0`](https://stellar.expert/explorer/testnet/tx/8e02678855823baa82946412dc5c16e1ac706c16c80b6e607b297b4efbb147f0) |
| Revoke the agent | [`72da45f0…53224286`](https://stellar.expert/explorer/testnet/tx/72da45f047c8cd6ff2ed533e956548c07231129175827253ba3dc07e53224286) | [`1980d662…75457d00`](https://stellar.expert/explorer/testnet/tx/1980d662abe5be8b6aa35e33477807f27d787243212101ada6e6232e75457d00) |

Each run enrolled participant 5 with visit 2, unlocked with visit 4 and reopened the same account with visit 5 after signing out and reloading. Both runs exported an encrypted backup, reset local data, restored the account and completed Judge Mode.

In a separate [20 XLM payment](https://stellar.expert/explorer/testnet/tx/e2507872b288348418f8262b42b76df3ad309dde828288d0ba2be67a04b34391), the hosted wallet sent its entire balance to another smart account. RPC returned zero stroops for the sender after confirmation.

### Attack Lab refusals

Each transaction below reached a ledger with status `FAILED`. For the first six scenarios the browser checks the local refusal, then submits a heartbeat without valid wallet authorization. The ledger confirms that authorization failed. It cannot attest to an EEG reading. See the [control descriptions](../README.md#attack-lab).

| Scenario | Vercel | Docker |
| --- | --- | --- |
| Other participant | [`987e740f…75731ed5`](https://stellar.expert/explorer/testnet/tx/987e740f839bb03d0c8c9913d854afe4960eecc8abeccffb5ffd067b75731ed5) | [`e36c3cb4…c7629b0a`](https://stellar.expert/explorer/testnet/tx/e36c3cb4f556980c7db1248cc49787b667515f590df0060f676377a5c7629b0a) |
| Enrollment replay | [`4c4907c1…9ad829d6`](https://stellar.expert/explorer/testnet/tx/4c4907c1404ae3e6e4a762e3eb79f626f96ae43d515b60bf4740b55e9ad829d6) | [`f78616df…c98dbe57`](https://stellar.expert/explorer/testnet/tx/f78616df19d829d3e9586385ddde6116b6f84d31917221a468b9d906c98dbe57) |
| Synthetic signal | [`4df4c069…72b7f4cb`](https://stellar.expert/explorer/testnet/tx/4df4c069b9db2d9938af703144a137def7fcd5f824db0a132f6efd8672b7f4cb) | [`136ce2db…8119b3dd`](https://stellar.expert/explorer/testnet/tx/136ce2db7285df1f9104fa404e19287159bb50a382707223c42bf6d88119b3dd) |
| Edited signal | [`37d8e73b…153bf873`](https://stellar.expert/explorer/testnet/tx/37d8e73ba0fd3c5e3f69512792658b83231d35572ed2534cfd35e9a1153bf873) | [`05060fa4…b4f785e7`](https://stellar.expert/explorer/testnet/tx/05060fa4e811929de8e983bdd1666b8f5aa7e71dfe9c1db69862d6f5b4f785e7) |
| Locked device | [`4d88a612…52c51951`](https://stellar.expert/explorer/testnet/tx/4d88a612c3590bc60cb182839dcfb40c34deb8ab9dbb063bc7f9994b52c51951) | [`b3a9f9ec…f03ddff2`](https://stellar.expert/explorer/testnet/tx/b3a9f9ec6963240288b3633babe8371f36c578e9ffbd19ffffd63743f03ddff2) |
| Changed encrypted record | [`e9323b27…6b9dbb9d`](https://stellar.expert/explorer/testnet/tx/e9323b276e03d9575af65b078fa1f66502909b7d709259e9ca031ffe6b9dbb9d) | [`b941b369…b14b6cba`](https://stellar.expert/explorer/testnet/tx/b941b3696ba815097bc725ef819ee9fa349e4957a67d69dbc65b58cbb14b6cba) |
| Altered ML-DSA signature | [`f6959dfa…cdc7faff`](https://stellar.expert/explorer/testnet/tx/f6959dfa4211e330643f38c81fea922db731a28b908b968b13c98935cdc7faff) | [`07940a1c…46c44ee3`](https://stellar.expert/explorer/testnet/tx/07940a1c53b5c09a27d1c6d65bd915dd75fc284059668214b0ac0f1146c44ee3) |
| Reused authorization | [`c1dde3ca…8394744f`](https://stellar.expert/explorer/testnet/tx/c1dde3caeffd5e9b456d8a4cdf633979180c91cf0ac13b4e4ddaa3f28394744f) | [`6f2412d7…629e808e`](https://stellar.expert/explorer/testnet/tx/6f2412d7911ea4e9a62e432c032d4daf1150c759daa34b70d94b7f69629e808e) |
| Expired heartbeat | [`e3d76af8…ec4dd131`](https://stellar.expert/explorer/testnet/tx/e3d76af8fc94c11574a3dbd249cde51c536ab88952b9f14e0ec3062fec4dd131) | [`ef87e523…d213d893`](https://stellar.expert/explorer/testnet/tx/ef87e5238a3dab81371737e991296321c08f93b8a37e650f7dac8302d213d893) |
| Fee payer alone (simulated compromise) | [`dd580928…164a0491`](https://stellar.expert/explorer/testnet/tx/dd580928d4e7a1bf6b6cd0d9d3e9b578ec7140d1e69aa868e87c7c0b164a0491) | [`91e99a0a…798222f1`](https://stellar.expert/explorer/testnet/tx/91e99a0a5361386512042ef88e6910ffbd8de369d755b36baf205bce798222f1) |

Testnet data can expire. Follow the [walkthrough](../README.md#try-it) or run the same journey again with a fresh browser context.

```sh
BASE_URL=http://localhost:3000 make test-journey
BASE_URL=https://noha.network make test-journey
```

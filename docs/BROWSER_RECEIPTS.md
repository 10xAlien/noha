# Browser wallet receipts

On 18 December 2026 the same [Playwright journey](../tests/journey.spec.ts) ran against [Vercel](https://noha-stellar.vercel.app) and a fresh clone started with `make demo`. Both used public recordings and Stellar testnet. Each link opens a transaction or contract on Stellar Expert.

- **Vercel** [`CDWLNVCXA2ADLV5FFZBJ2YQQMXPMHIABUGJBLAMSBMLUQ3DQL3KRZVLN`](https://stellar.expert/explorer/testnet/contract/CDWLNVCXA2ADLV5FFZBJ2YQQMXPMHIABUGJBLAMSBMLUQ3DQL3KRZVLN)
- **Docker** [`CDUAEJ34C4WLZITXPA4E6YKSKQPP4GQFA4GZMZ7F56U36OFJ52YYBTHR`](https://stellar.expert/explorer/testnet/contract/CDUAEJ34C4WLZITXPA4E6YKSKQPP4GQFA4GZMZ7F56U36OFJ52YYBTHR)

## Confirmed transactions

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

## Attack Lab refusals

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

Testnet data can expire. Follow the [walkthrough](../README.md#try-it-in-5-minutes) or run the same journey again with a fresh browser context.

```sh
BASE_URL=http://localhost:3000 make test-journey
BASE_URL=https://noha-stellar.vercel.app make test-journey
```

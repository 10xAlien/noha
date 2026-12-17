# @noha/sdk

The SDK constructs the OpenZeppelin authorization digest, external signer map and signature XDR, and signs direct address-bound testnet V2 entries through a callback. Run `corepack pnpm test` from the root. Rust tests compute the same digest independently. The SDK does not decide whether an intent is safe. Verify the intended invocation, expiration and registered commitment before requesting a signature. Never pass a private seed to the SDK.

## Console

The [engine](../../services/neuro/noha/testnet.py) starts `smoke.mts --console` with a private pipe for [browser approval](../../docs/INTENT.md#browser-approval). Docker stores separate local testnet payer keys for the wallet and Attack Lab in `.noha/`. The SDK handles the payer signatures and RPC connection. The engine checks the invocation digest and signs with the enrolled vault. Run `make verify-console FILE=proof.json` for a downloaded Docker proof or `make verify-console` for the archived example. The proof includes every signed heartbeat in order. Docker proofs use the local manifest in `.noha/testnet.json` when present.

## Public testnet integration

Run `make smoke-testnet` after setup to exercise [the recorded testnet deployment](../../deployments/testnet.json). This creates a fresh disposable wallet, uses a local Python child with synthetic gate inputs, and submits real testnet transactions. It waits for heartbeat expiry, renews presence and spends the remaining test balance. Only the public commitment and signatures leave the child. Closing the process discards the credential. There is no network signing endpoint.

`make verify-archive` checks the [archived signed envelopes](../../docs/INTENT.md) locally. `make verify-testnet` reads historical results from Stellar RPC without creating a wallet. See [on-chain evidence](../../docs/onchain.md) for retention limits and reproduction instructions.

Use `make auth-testnet` for the disposable [public EEG replay](../../docs/INTENT.md). The child process reconstructs the two approved digests and consumes disjoint 20-second verification blocks. A failed control, mismatched intent or missing signature stops the run. There is no synthetic fallback in this mode. All transferred assets are free testnet XLM. The historical [replay report](../../deployments/eeg.json) includes public transaction hashes.

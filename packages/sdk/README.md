# @noha/sdk

The SDK constructs the OpenZeppelin authorization digest, external signer map and signature XDR, and signs direct address-bound testnet V2 entries through a callback. Run `corepack pnpm test` from the root. Rust tests compute the same digest independently. The SDK does not decide whether an intent is safe. Verify the intended invocation, expiration and registered commitment before requesting a signature. Never pass a private seed to the SDK.

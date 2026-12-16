# Presence policy

A stateful OpenZeppelin policy for transfers. The smart account installs `PresenceParams { neural, window_seconds }` against a token-specific context rule. The account selects a trusted neural verifier and token. Use a 90-second window for the prototype. The policy pins the token and the complete ordered signer list, including the neural signer. Reinstall after any signer changes. Reinstallation clears prior heartbeats.

Only the smart account may authorize installation, enforcement, removal or `heartbeat(account, rule_id)`. The account must enforce a separate neural-only heartbeat rule, check the exact method and arguments and keep policy management off that path. Choose the **spending** rule ID when refreshing its heartbeat. The policy has no access to EEG and cannot establish the source of a signature.

Spending requires a positive `transfer` from the account, every configured signer in the order supplied by OpenZeppelin, and an age between zero and the configured window inclusive. Add a spending cap and other required policies separately. `last_heartbeat` returns the ledger timestamp or `None` for an installed rule with no heartbeat. Failed transfers discard events. Anyone can call `report_expiry` once per expired heartbeat to emit `presence_expired` without granting access.

From `contracts/` run the following commands.

```sh
cargo test --locked -p presence-policy
stellar contract build --locked --package presence-policy
```

Tests use local Soroban testutils. They mock successful account authorization and check that unauthenticated calls fail. They do not exercise a deployed account or the testnet.

# Spending limit policy

This contract wraps the [OpenZeppelin rolling spending limit](https://github.com/OpenZeppelin/stellar-contracts/blob/a3725b841f2209cb686e7597258b71e852c928f1/packages/accounts/src/policies/spending_limit.rs). The account installs a positive limit and period per token rule. The policy counts amounts in ledger buckets, so the period is approximate in elapsed seconds. `spent(account, rule_id)` reads the current usage. No public setter can raise the cap.

The account and presence policy independently constrain the target, operation, sender and authenticated signers. Keep those checks when integrating this wrapper. Run `cargo test --locked -p noha-account` from `contracts/` to exercise the full authorization path. Use `stellar contract build --locked --package spend-limit-policy` to build this Wasm separately.

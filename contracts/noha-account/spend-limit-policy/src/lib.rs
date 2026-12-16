#![no_std]

use soroban_sdk::{auth::Context, contract, contractimpl, Address, Env, Vec};
use stellar_accounts::{
    policies::{spending_limit as limit, Policy},
    smart_account::{ContextRule, Signer},
};

/// Expose the pinned OpenZeppelin rolling limit without a public cap setter.
#[contract]
pub struct SpendLimitPolicy;

#[contractimpl]
impl Policy for SpendLimitPolicy {
    type AccountParams = limit::SpendingLimitAccountParams;

    /// Each account and token rule has its own allowance.
    fn install(e: &Env, params: Self::AccountParams, rule: ContextRule, account: Address) {
        limit::install(e, &params, &rule, &account);
    }

    /// The account checks transfer scope. OpenZeppelin enforces cumulative spend.
    fn enforce(
        e: &Env,
        context: Context,
        matched: Vec<Signer>,
        rule: ContextRule,
        account: Address,
    ) {
        limit::enforce(e, &context, &matched, &rule, &account);
    }

    /// OpenZeppelin requires account authorization before deleting the allowance.
    fn uninstall(e: &Env, rule: ContextRule, account: Address) {
        limit::uninstall(e, &rule, &account);
    }
}

#[contractimpl]
impl SpendLimitPolicy {
    /// Show current usage without changing the rolling ledger buckets.
    pub fn spent(e: &Env, account: Address, rule_id: u32) -> i128 {
        limit::get_spent_in_period(e, rule_id, &account)
    }
}

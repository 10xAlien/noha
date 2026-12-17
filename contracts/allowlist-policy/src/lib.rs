#![no_std]

use soroban_sdk::{auth::Context, contract, contractimpl, Address, Env, MuxedAddress, Vec};
use stellar_accounts::{
    policies::{recipient_guard as guard, Policy},
    smart_account::{ContextRule, Signer},
};

/// Each rule has a separate list, installed and removed by its smart account.
#[contract]
pub struct AllowlistPolicy;

#[contractimpl]
impl Policy for AllowlistPolicy {
    type AccountParams = guard::RecipientGuardAccountParams;

    fn install(e: &Env, params: Self::AccountParams, rule: ContextRule, account: Address) {
        guard::install(e, &params, &rule, &account);
    }

    fn enforce(
        e: &Env,
        context: Context,
        matched: Vec<Signer>,
        rule: ContextRule,
        account: Address,
    ) {
        guard::enforce(e, &context, &matched, &rule, &account);
    }

    fn uninstall(e: &Env, rule: ContextRule, account: Address) {
        guard::uninstall(e, &rule, &account);
    }
}

#[contractimpl]
impl AllowlistPolicy {
    pub fn recipients(e: &Env, account: Address, rule_id: u32) -> Vec<MuxedAddress> {
        guard::get_recipients(e, rule_id, &account)
    }
}

#[cfg(test)]
mod test;

#![no_std]

use soroban_sdk::{
    auth::Context, contract, contracterror, contractevent, contractimpl, contracttype,
    panic_with_error, symbol_short, Address, Env, MuxedAddress, TryFromVal, Vec,
};
use stellar_accounts::{
    policies::Policy,
    smart_account::{ContextRule, ContextRuleType, Signer},
};

// Storage retention is measured in ledgers, independently of presence in seconds.
const RENEW_BELOW: u32 = 17_280;
const EXTEND_TO: u32 = 30 * RENEW_BELOW;

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq)]
#[repr(u32)]
pub enum PresenceError {
    MissingRule = 1,
    AlreadyInstalled = 2,
    InvalidRule = 3,
    MissingSigners = 4,
    InvalidTransfer = 5,
    NoHeartbeat = 6,
    Expired = 7,
}

#[contracttype]
#[derive(Clone)]
pub struct PresenceParams {
    pub neural: Signer,
    pub window_seconds: u32,
}

#[contracttype]
#[derive(Clone)]
struct State {
    token: Address,
    required: Vec<Signer>,
    window_seconds: u32,
    last: Option<u64>,
    expiry_reported: bool,
}

#[contractevent]
pub struct Heartbeat {
    #[topic]
    pub account: Address,
    #[topic]
    pub rule_id: u32,
    pub at: u64,
}

#[contractevent]
pub struct PresenceExpired {
    #[topic]
    pub account: Address,
    #[topic]
    pub rule_id: u32,
    pub last: u64,
}

#[contractevent]
pub struct PresenceInstalled {
    #[topic]
    pub account: Address,
    pub rule_id: u32,
    pub window_seconds: u32,
}

#[contractevent]
pub struct PresenceUninstalled {
    #[topic]
    pub account: Address,
    pub rule_id: u32,
}

#[contract]
pub struct PresencePolicy;

fn load(e: &Env, account: &Address, id: u32) -> State {
    e.storage()
        .persistent()
        .get(&(account, id))
        .unwrap_or_else(|| panic_with_error!(e, PresenceError::MissingRule))
}

fn save(e: &Env, account: &Address, id: u32, state: &State) {
    let storage = e.storage().persistent();
    storage.set(&(account, id), state);
    storage.extend_ttl(&(account, id), RENEW_BELOW, EXTEND_TO);
    e.storage().instance().extend_ttl(RENEW_BELOW, EXTEND_TO);
}

fn valid_transfer(e: &Env, context: Context, account: &Address, token: &Address) -> bool {
    let Context::Contract(call) = context else {
        return false;
    };
    call.contract == *token
        && call.fn_name == symbol_short!("transfer")
        && call.args.len() == 3
        && Address::try_from_val(e, &call.args.get_unchecked(0)).is_ok_and(|from| from == *account)
        && MuxedAddress::try_from_val(e, &call.args.get_unchecked(1)).is_ok()
        && i128::try_from_val(e, &call.args.get_unchecked(2)).is_ok_and(|amount| amount > 0)
}

#[contractimpl]
impl Policy for PresencePolicy {
    type AccountParams = PresenceParams;

    /// Pin the token and all required signers. Rotating signers requires a new install.
    fn install(
        e: &Env,
        install_params: PresenceParams,
        context_rule: ContextRule,
        smart_account: Address,
    ) {
        smart_account.require_auth();
        let id = context_rule.id;
        if e.storage().persistent().has(&(&smart_account, id)) {
            panic_with_error!(e, PresenceError::AlreadyInstalled);
        }
        let ContextRuleType::CallContract(token) = context_rule.context_type else {
            panic_with_error!(e, PresenceError::InvalidRule);
        };
        if install_params.window_seconds == 0
            || !matches!(&install_params.neural, Signer::External(_, key) if key.len() == 32)
            || !context_rule.signers.contains(&install_params.neural)
            || !context_rule.policies.contains(e.current_contract_address())
            || token == e.current_contract_address()
            || token == smart_account
        {
            panic_with_error!(e, PresenceError::InvalidRule);
        }
        let window_seconds = install_params.window_seconds;
        save(
            e,
            &smart_account,
            id,
            &State {
                token,
                required: context_rule.signers,
                window_seconds,
                last: None,
                expiry_reported: false,
            },
        );
        PresenceInstalled {
            account: smart_account,
            rule_id: id,
            window_seconds,
        }
        .publish(e);
    }

    /// A policy-bearing OpenZeppelin rule delegates signer requirements to its policies.
    fn enforce(
        e: &Env,
        context: Context,
        authenticated_signers: Vec<Signer>,
        context_rule: ContextRule,
        smart_account: Address,
    ) {
        smart_account.require_auth();
        let state = load(e, &smart_account, context_rule.id);
        if state.required != context_rule.signers || state.required != authenticated_signers {
            panic_with_error!(e, PresenceError::MissingSigners);
        }
        if context_rule.context_type != ContextRuleType::CallContract(state.token.clone())
            || !valid_transfer(e, context, &smart_account, &state.token)
        {
            panic_with_error!(e, PresenceError::InvalidTransfer);
        }
        let last = state
            .last
            .unwrap_or_else(|| panic_with_error!(e, PresenceError::NoHeartbeat));
        let age = e.ledger().timestamp().checked_sub(last);
        if !age.is_some_and(|seconds| seconds <= u64::from(state.window_seconds)) {
            panic_with_error!(e, PresenceError::Expired);
        }
    }

    /// Destroy prior timestamps so reinstall cannot reuse a heartbeat.
    fn uninstall(e: &Env, context_rule: ContextRule, smart_account: Address) {
        smart_account.require_auth();
        let id = context_rule.id;
        load(e, &smart_account, id);
        e.storage().persistent().remove(&(&smart_account, id));
        PresenceUninstalled {
            account: smart_account,
            rule_id: id,
        }
        .publish(e);
    }
}

#[contractimpl]
impl PresencePolicy {
    /// The account must restrict this call to a dedicated neural-only rule.
    pub fn heartbeat(e: &Env, account: Address, rule_id: u32) {
        account.require_auth();
        let mut state = load(e, &account, rule_id);
        let at = e.ledger().timestamp();
        state.last = Some(at);
        state.expiry_reported = false;
        save(e, &account, rule_id, &state);
        Heartbeat {
            account,
            rule_id,
            at,
        }
        .publish(e);
    }

    /// A missing timestamp means the installed rule has never been activated.
    pub fn last_heartbeat(e: &Env, account: Address, rule_id: u32) -> Option<u64> {
        load(e, &account, rule_id).last
    }

    /// Failed transactions discard events. Anyone may report an observed expiry
    /// once per heartbeat, without changing the timestamp or spend authorization.
    pub fn report_expiry(e: &Env, account: Address, rule_id: u32) -> bool {
        let mut state = load(e, &account, rule_id);
        let Some(last) = state.last else {
            return false;
        };
        if state.expiry_reported
            || e.ledger().timestamp().saturating_sub(last) <= u64::from(state.window_seconds)
        {
            return false;
        }
        state.expiry_reported = true;
        save(e, &account, rule_id, &state);
        PresenceExpired {
            account,
            rule_id,
            last,
        }
        .publish(e);
        true
    }
}

#[cfg(test)]
mod test;

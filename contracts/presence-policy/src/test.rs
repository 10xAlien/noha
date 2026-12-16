use super::*;
use soroban_sdk::{
    auth::ContractContext,
    testutils::{Address as _, Events, Ledger},
    vec, Bytes, IntoVal, String,
};

struct Fixture<'a> {
    account: Address,
    token: Address,
    params: PresenceParams,
    rule: ContextRule,
    client: PresencePolicyClient<'a>,
}

impl<'a> Fixture<'a> {
    fn new(e: &'a Env) -> Self {
        e.ledger().set_timestamp(100);
        let account = Address::generate(e);
        let token = Address::generate(e);
        let policy = e.register(PresencePolicy, ());
        let neural = Signer::External(Address::generate(e), Bytes::from_slice(e, &[1; 32]));
        let rule = ContextRule {
            id: 1,
            context_type: ContextRuleType::CallContract(token.clone()),
            name: String::from_str(e, "everyday"),
            signers: vec![e, neural.clone()],
            signer_ids: vec![e, 0],
            policies: vec![e, policy.clone()],
            policy_ids: vec![e, 0],
            valid_until: None,
        };
        Self {
            account,
            token,
            params: PresenceParams {
                neural,
                window_seconds: 90,
            },
            rule,
            client: PresencePolicyClient::new(e, &policy),
        }
    }

    fn transfer(&self, e: &Env) -> ContractContext {
        ContractContext {
            contract: self.token.clone(),
            fn_name: symbol_short!("transfer"),
            args: (self.account.clone(), Address::generate(e), 50i128).into_val(e),
        }
    }

    fn activate(&self, e: &Env) {
        e.mock_all_auths();
        self.client.install(&self.params, &self.rule, &self.account);
        self.client.heartbeat(&self.account, &self.rule.id);
    }
}

#[test]
fn freshness_includes_boundary_and_lockout_recovers() {
    let e = Env::default();
    let f = Fixture::new(&e);
    let c = &f.client;
    let transfer = Context::Contract(f.transfer(&e));
    e.mock_all_auths();
    c.install(&f.params, &f.rule, &f.account);
    assert_eq!(c.last_heartbeat(&f.account, &1), None);
    assert!(!c.report_expiry(&f.account, &1));
    assert!(c
        .try_enforce(&transfer, &f.rule.signers, &f.rule, &f.account)
        .is_err());
    c.heartbeat(&f.account, &1);
    assert_eq!(e.events().all().events().len(), 1);
    assert_eq!(c.last_heartbeat(&f.account, &1), Some(100));
    for now in [100, 190] {
        e.ledger().set_timestamp(now);
        c.enforce(&transfer, &f.rule.signers, &f.rule, &f.account);
        assert!(!c.report_expiry(&f.account, &1));
    }
    for now in [99, 191] {
        e.ledger().set_timestamp(now);
        assert!(c
            .try_enforce(&transfer, &f.rule.signers, &f.rule, &f.account)
            .is_err());
    }
    assert!(c.report_expiry(&f.account, &1));
    assert_eq!(e.events().all().events().len(), 1);
    assert!(!c.report_expiry(&f.account, &1));
    assert_eq!(c.last_heartbeat(&f.account, &1), Some(100));
    c.heartbeat(&f.account, &1);
    c.enforce(&transfer, &f.rule.signers, &f.rule, &f.account);
    assert_eq!(c.last_heartbeat(&f.account, &1), Some(191));
}

#[test]
fn isolates_accounts_rules_and_reinstallations() {
    let e = Env::default();
    let f = Fixture::new(&e);
    f.activate(&e);
    let c = &f.client;
    let other = Address::generate(&e);
    let mut rule = f.rule.clone();
    rule.id = 2;
    assert!(c.try_heartbeat(&f.account, &2).is_err());
    c.install(&f.params, &rule, &f.account);
    c.install(&f.params, &f.rule, &other);
    assert_eq!(c.last_heartbeat(&f.account, &2), None);
    assert_eq!(c.last_heartbeat(&other, &1), None);
    assert!(c.try_install(&f.params, &f.rule, &f.account).is_err());
    assert_eq!(c.last_heartbeat(&f.account, &1), Some(100));
    c.uninstall(&f.rule, &f.account);
    assert!(c.try_last_heartbeat(&f.account, &1).is_err());
    assert!(c.try_uninstall(&f.rule, &f.account).is_err());
    c.install(&f.params, &f.rule, &f.account);
    assert_eq!(c.last_heartbeat(&f.account, &1), None);
}

#[test]
fn account_authorization_required_for_every_privileged_entry() {
    let e = Env::default();
    let f = Fixture::new(&e);
    let c = &f.client;
    assert!(c.try_install(&f.params, &f.rule, &f.account).is_err());
    f.activate(&e);
    e.set_auths(&[]);
    e.ledger().set_timestamp(101);
    assert!(c.try_heartbeat(&f.account, &1).is_err());
    assert!(c
        .try_enforce(
            &Context::Contract(f.transfer(&e)),
            &f.rule.signers,
            &f.rule,
            &f.account
        )
        .is_err());
    assert!(c.try_uninstall(&f.rule, &f.account).is_err());
    assert_eq!(c.last_heartbeat(&f.account, &1), Some(100));
}

#[test]
fn require_the_neural_signer_and_all_cosigners() {
    let e = Env::default();
    let mut f = Fixture::new(&e);
    let agent = Signer::Delegated(Address::generate(&e));
    f.rule.signers.push_back(agent.clone());
    f.rule.signer_ids.push_back(1);
    f.activate(&e);
    let transfer = Context::Contract(f.transfer(&e));
    for signers in [
        Vec::new(&e),
        vec![&e, agent],
        vec![&e, f.params.neural.clone()],
    ] {
        assert!(f
            .client
            .try_enforce(&transfer, &signers, &f.rule, &f.account)
            .is_err());
    }
    f.client
        .enforce(&transfer, &f.rule.signers, &f.rule, &f.account);
    f.rule.signers.pop_front();
    assert!(f
        .client
        .try_enforce(&transfer, &f.rule.signers, &f.rule, &f.account)
        .is_err());
}

#[test]
fn invalid_configurations_fail_closed() {
    let e = Env::default();
    let mut f = Fixture::new(&e);
    e.mock_all_auths();
    let mut zero = f.params.clone();
    zero.window_seconds = 0;
    assert!(f.client.try_install(&zero, &f.rule, &f.account).is_err());
    let mut wrong_signer = f.params.clone();
    wrong_signer.neural = Signer::External(Address::generate(&e), Bytes::from_slice(&e, &[2; 32]));
    assert!(f
        .client
        .try_install(&wrong_signer, &f.rule, &f.account)
        .is_err());
    f.rule.context_type = ContextRuleType::Default;
    assert!(f
        .client
        .try_install(&f.params, &f.rule, &f.account)
        .is_err());
}

#[test]
fn only_positive_token_transfers_from_the_account() {
    let e = Env::default();
    let f = Fixture::new(&e);
    f.activate(&e);
    let reject = |call| {
        assert!(f
            .client
            .try_enforce(
                &Context::Contract(call),
                &f.rule.signers,
                &f.rule,
                &f.account
            )
            .is_err());
    };
    let mut call = f.transfer(&e);
    call.contract = Address::generate(&e);
    reject(call);
    let mut call = f.transfer(&e);
    call.fn_name = symbol_short!("approve");
    reject(call);
    let mut call = f.transfer(&e);
    call.args.set(0, Address::generate(&e).into_val(&e));
    reject(call);
    let mut call = f.transfer(&e);
    call.args.set(1, 0u32.into_val(&e));
    reject(call);
    for amount in [0i128, -5] {
        let mut call = f.transfer(&e);
        call.args.set(2, amount.into_val(&e));
        reject(call);
    }
}

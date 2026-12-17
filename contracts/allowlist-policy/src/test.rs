use super::*;
use soroban_sdk::{
    auth::ContractContext, symbol_short, testutils::Address as _, vec, IntoVal, String,
};
use stellar_accounts::smart_account::ContextRuleType;

#[test]
fn exact_merchant_positive_amount_token_and_authenticated_account_only() {
    let e = Env::default();
    let policy = e.register(AllowlistPolicy, ());
    let c = AllowlistPolicyClient::new(&e, &policy);
    let account = Address::generate(&e);
    let merchant = Address::generate(&e);
    let other = Address::generate(&e);
    let token = Address::generate(&e);
    let rule = ContextRule {
        id: 3,
        context_type: ContextRuleType::CallContract(token.clone()),
        name: String::from_str(&e, "agent"),
        signers: vec![&e, Signer::Delegated(Address::generate(&e))],
        signer_ids: vec![&e, 0],
        policies: vec![&e, policy],
        policy_ids: vec![&e, 0],
        valid_until: None,
    };
    let params = guard::RecipientGuardAccountParams {
        recipients: vec![&e, MuxedAddress::from(merchant.clone())],
    };
    assert!(c.try_install(&params, &rule, &account).is_err());
    e.mock_all_auths();
    c.install(&params, &rule, &account);
    assert_eq!(c.recipients(&account, &rule.id), params.recipients);
    assert!(c.try_recipients(&other, &rule.id).is_err());
    assert!(c.try_recipients(&account, &4).is_err());
    assert!(c.try_install(&params, &rule, &account).is_err());
    let transfer = |asset: &Address, from: &Address, to: &Address, amount: i128| {
        Context::Contract(ContractContext {
            contract: asset.clone(),
            fn_name: symbol_short!("transfer"),
            args: (from, to, amount).into_val(&e),
        })
    };
    let valid = transfer(&token, &account, &merchant, 1);
    c.enforce(&valid, &rule.signers, &rule, &account);
    for invalid in [
        transfer(&token, &account, &other, 1),
        transfer(&token, &other, &merchant, 1),
        transfer(&other, &account, &merchant, 1),
        transfer(&token, &account, &merchant, 0),
        transfer(&token, &account, &merchant, -1),
    ] {
        assert!(c
            .try_enforce(&invalid, &rule.signers, &rule, &account)
            .is_err());
    }
    assert!(c
        .try_enforce(&valid, &Vec::new(&e), &rule, &account)
        .is_err());
    e.set_auths(&[]);
    assert!(c.try_uninstall(&rule, &account).is_err());
    assert!(c
        .try_enforce(&valid, &rule.signers, &rule, &account)
        .is_err());
    e.mock_all_auths();
    c.uninstall(&rule, &account);
    assert!(c
        .try_enforce(&valid, &rule.signers, &rule, &account)
        .is_err());
}

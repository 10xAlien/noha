use super::*;
use noha_account::NohaAccountClient;
use soroban_sdk::{testutils::Address as _, vec};
use stellar_accounts::smart_account::{ContextRuleType, Signer};

#[test]
fn release_factory_creates_the_predicted_account_and_binds_its_signer() {
    let e = Env::default();
    let template = Template {
        account_hash: e
            .deployer()
            .upload_contract_wasm(include_bytes!("../../release/noha_account.wasm").as_slice()),
        verifier: e.register(
            include_bytes!("../../release/mldsa_verifier.wasm").as_slice(),
            (),
        ),
        presence: e.register(
            include_bytes!("../../release/presence_policy.wasm").as_slice(),
            (),
        ),
        spending: e.register(
            include_bytes!("../../release/spend_limit_policy.wasm").as_slice(),
            (),
        ),
        token: e
            .register_stellar_asset_contract_v2(Address::generate(&e))
            .address(),
    };
    let id = e.register(
        include_bytes!("../../release/noha_factory.wasm").as_slice(),
        (template.clone(),),
    );
    let factory = NohaFactoryClient::new(&e, &id);
    assert_eq!(factory.template().account_hash, template.account_hash);
    let salt = BytesN::from_array(&e, &[1; 32]);
    let commitment = BytesN::from_array(&e, &[2; 32]);
    let predicted = factory.predict(&salt, &commitment);
    assert_ne!(predicted, factory.predict(&salt, &salt));
    assert_ne!(predicted, factory.predict(&commitment, &commitment));
    assert!(factory
        .try_create(&salt, &BytesN::from_array(&e, &[0; 32]))
        .is_err());
    assert_eq!(factory.create(&salt, &commitment), predicted);
    assert!(factory.try_create(&salt, &commitment).is_err());
    let wallet = NohaAccountClient::new(&e, &predicted);
    let rule = wallet.get_context_rule(&1);
    assert_eq!(
        rule.signers,
        vec![&e, Signer::External(template.verifier, commitment.into())]
    );
    assert_eq!(
        rule.context_type,
        ContextRuleType::CallContract(template.token)
    );
    assert!(rule.policies.contains(template.presence));
    assert!(rule.policies.contains(template.spending));
}

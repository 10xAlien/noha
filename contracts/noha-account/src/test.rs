extern crate std;

use super::*;
use ml_dsa::{Keypair, MlDsa44, SigningKey};
use mldsa_verifier::{MlDsaVerifier, SignatureData};
use presence_policy::{PresencePolicy, PresencePolicyClient};
use soroban_sdk::{
    testutils::{Address as _, Ledger},
    token::StellarAssetClient,
    xdr::{self, ToXdr},
    Bytes, Val,
};
use spend_limit_policy::{SpendLimitPolicy, SpendLimitPolicyClient};

struct Wallet<'a> {
    e: &'a Env,
    key: SigningKey<MlDsa44>,
    signer: Signer,
    account: Address,
    recipient: Address,
    pulse: PresencePolicyClient<'a>,
    budget: SpendLimitPolicyClient<'a>,
    asset: StellarAssetClient<'a>,
}

impl<'a> Wallet<'a> {
    fn new(e: &'a Env) -> Self {
        Self::register(e, false)
    }

    fn register(e: &'a Env, wasm: bool) -> Self {
        fn load(name: &str) -> std::vec::Vec<u8> {
            let release = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
                .join("../target/wasm32v1-none/release");
            std::fs::read(release.join(name))
                .expect("build the workspace with stellar contract build first")
        }
        e.ledger().set_timestamp(100);
        let mut seed = [0u8; 32];
        getrandom::fill(&mut seed).unwrap();
        let key = SigningKey::from_seed(&seed.into());
        let public = Bytes::from_slice(e, &key.verifying_key().encode());
        let commitment = e.crypto().sha256(&public).to_bytes();
        let verifier = if wasm {
            e.register(load("mldsa_verifier.wasm").as_slice(), ())
        } else {
            e.register(MlDsaVerifier, ())
        };
        let signer = Signer::External(verifier.clone(), commitment.to_bytes());
        let presence = if wasm {
            e.register(load("presence_policy.wasm").as_slice(), ())
        } else {
            e.register(PresencePolicy, ())
        };
        let spending = if wasm {
            e.register(load("spend_limit_policy.wasm").as_slice(), ())
        } else {
            e.register(SpendLimitPolicy, ())
        };
        let token = e
            .register_stellar_asset_contract_v2(Address::generate(e))
            .address();
        let config = AccountConfig {
            verifier,
            commitment,
            presence: presence.clone(),
            spending: spending.clone(),
            token: token.clone(),
            limit: 100,
            period_ledgers: 20,
        };
        let account = if wasm {
            e.register(load("noha_account.wasm").as_slice(), (config,))
        } else {
            e.register(NohaAccount, (config,))
        };
        let asset = StellarAssetClient::new(e, &token);
        // Only the test asset issuer is mocked. Every wallet call uses real auth.
        asset.mock_all_auths().mint(&account, &500);
        e.set_auths(&[]);
        Self {
            e,
            key,
            signer,
            account,
            asset,
            recipient: Address::generate(e),
            pulse: PresencePolicyClient::new(e, &presence),
            budget: SpendLimitPolicyClient::new(e, &spending),
        }
    }

    fn entry(
        &self,
        contract: &Address,
        method: &str,
        args: Vec<Val>,
        rule_id: u32,
        nonce: i64,
    ) -> xdr::SorobanAuthorizationEntry {
        let e = self.e;
        let root_invocation = xdr::SorobanAuthorizedInvocation {
            function: xdr::SorobanAuthorizedFunction::ContractFn(xdr::InvokeContractArgs {
                contract_address: contract.into(),
                function_name: method.try_into().unwrap(),
                args: args
                    .iter()
                    .map(|arg| xdr::ScVal::try_from_val(e, &arg).unwrap())
                    .collect::<std::vec::Vec<_>>()
                    .try_into()
                    .unwrap(),
            }),
            sub_invocations: Default::default(),
        };
        let signature_expiration_ledger = e.ledger().sequence() + 100;
        let preimage = xdr::HashIdPreimage::SorobanAuthorizationWithAddress(
            xdr::HashIdPreimageSorobanAuthorizationWithAddress {
                network_id: xdr::Hash(e.ledger().get().network_id),
                address: (&self.account).into(),
                nonce,
                signature_expiration_ledger,
                invocation: root_invocation.clone(),
            },
        );
        let wire = xdr::WriteXdr::to_xdr(&preimage, xdr::Limits::none()).unwrap();
        let bound = AuthDigestPreimage {
            account: self.account.clone(),
            signature_payload: e.crypto().sha256(&Bytes::from_slice(e, &wire)).to_bytes(),
            context_rule_ids: vec![e, rule_id],
        };
        let digest = bound.digest(e);
        let signature = self
            .key
            .expanded_key()
            .sign_deterministic(&digest.to_array(), b"noha:auth:v1")
            .unwrap();
        let data = SignatureData {
            public_key: Bytes::from_slice(e, &self.key.verifying_key().encode()),
            signature: Bytes::from_slice(e, &signature.encode()),
        };
        let payload = AuthPayload {
            context_rule_ids: bound.context_rule_ids,
            signers: map![e, (self.signer.clone(), data.to_xdr(e))],
        };
        let value: Val = payload.into_val(e);
        xdr::SorobanAuthorizationEntry {
            credentials: xdr::SorobanCredentials::AddressV2(xdr::SorobanAddressCredentials {
                address: (&self.account).into(),
                nonce,
                signature_expiration_ledger,
                signature: xdr::ScVal::try_from_val(e, &value).unwrap(),
            }),
            root_invocation,
        }
    }

    fn heartbeat(&self, nonce: i64) {
        let args = (&self.account, EVERYDAY).into_val(self.e);
        let entry = self.entry(&self.pulse.address, "heartbeat", args, HEARTBEAT, nonce);
        self.pulse
            .set_auths(&[entry])
            .heartbeat(&self.account, &EVERYDAY);
    }

    fn transfer(&self, amount: i128, nonce: i64) -> bool {
        let args = (&self.account, &self.recipient, amount).into_val(self.e);
        let entry = self.entry(&self.asset.address, "transfer", args, EVERYDAY, nonce);
        self.asset
            .set_auths(&[entry])
            .try_transfer(&self.account, &self.recipient, &amount)
            .is_ok()
    }
}

#[test]
fn signed_heartbeat_unlocks_only_recent_transfers() {
    let e = Env::default();
    let w = Wallet::new(&e);
    assert!(!w.transfer(10, 1));
    assert_eq!(w.asset.balance(&w.recipient), 0);
    w.heartbeat(2);
    e.ledger().set_timestamp(190);
    assert!(w.transfer(10, 3));
    assert_eq!(w.asset.balance(&w.recipient), 10);
    assert!(!w.transfer(10, 3));
    e.ledger().set_timestamp(191);
    assert!(!w.transfer(10, 4));
    assert_eq!(w.budget.spent(&w.account, &EVERYDAY), 10);
    w.heartbeat(5);
    assert!(w.transfer(10, 6));
    assert_eq!(w.asset.balance(&w.account), 480);
    assert_eq!(w.asset.balance(&w.recipient), 20);
}

#[test]
fn rolling_limit_survives_heartbeat_refresh() {
    let e = Env::default();
    let w = Wallet::new(&e);
    w.heartbeat(1);
    assert!(w.transfer(60, 2));
    w.heartbeat(3);
    assert!(!w.transfer(41, 4));
    assert!(w.transfer(40, 5));
    assert_eq!(w.budget.spent(&w.account, &EVERYDAY), 100);
    e.ledger().set_sequence_number(e.ledger().sequence() + 21);
    w.heartbeat(6);
    assert!(w.transfer(100, 7));
    assert_eq!(w.asset.balance(&w.recipient), 200);
}

#[test]
fn fixed_rules_reject_wrong_asset_method_and_policy_changes() {
    let e = Env::default();
    let w = Wallet::new(&e);
    let account = NohaAccountClient::new(&e, &w.account);
    let rule = account.get_context_rule(&EVERYDAY);
    assert_eq!(rule.signers, vec![&e, w.signer.clone()]);
    assert_eq!(rule.policies.len(), 2);
    assert!(account.get_context_rule(&HEARTBEAT).policies.is_empty());
    assert!(account.try_get_context_rule(&2).is_err());
    let preimage = AuthDigestPreimage {
        account: w.account.clone(),
        signature_payload: BytesN::from_array(&e, &[5; 32]),
        context_rule_ids: vec![&e, EVERYDAY],
    };
    assert_eq!(account.auth_digest(&preimage), preimage.digest(&e));

    w.heartbeat(1);
    let other = e
        .register_stellar_asset_contract_v2(Address::generate(&e))
        .address();
    let other_asset = StellarAssetClient::new(&e, &other);
    other_asset.mock_all_auths().mint(&w.account, &500);
    e.set_auths(&[]);
    let args = (&w.account, &w.recipient, 10i128).into_val(&e);
    let entry = w.entry(&other, "transfer", args, EVERYDAY, 2);
    assert!(other_asset
        .set_auths(&[entry])
        .try_transfer(&w.account, &w.recipient, &10)
        .is_err());
    assert_eq!(other_asset.balance(&w.account), 500);

    let args = (&w.account, 10i128).into_val(&e);
    let entry = w.entry(&w.asset.address, "burn", args, EVERYDAY, 3);
    assert!(w
        .asset
        .set_auths(&[entry])
        .try_burn(&w.account, &10)
        .is_err());
    let args = (&rule, &w.account).into_val(&e);
    let entry = w.entry(&w.pulse.address, "uninstall", args, HEARTBEAT, 4);
    assert!(w
        .pulse
        .set_auths(&[entry])
        .try_uninstall(&rule, &w.account)
        .is_err());
    assert!(w.budget.try_uninstall(&rule, &w.account).is_err());
    assert!(!w.transfer(0, 5));
    assert!(w.transfer(10, 6));
    assert_eq!(w.asset.balance(&w.account), 490);
}

#[test]
fn wrong_rule_signer_and_signature_cannot_authorize() {
    let e = Env::default();
    let mut w = Wallet::new(&e);
    assert!(w.pulse.try_heartbeat(&w.account, &EVERYDAY).is_err());
    let args = (&w.account, EVERYDAY).into_val(&e);
    let wrong = w.entry(&w.pulse.address, "heartbeat", args, EVERYDAY, 1);
    assert!(w
        .pulse
        .set_auths(&[wrong])
        .try_heartbeat(&w.account, &EVERYDAY)
        .is_err());
    assert_eq!(w.pulse.last_heartbeat(&w.account, &EVERYDAY), None);
    w.heartbeat(2);
    let args = (&w.account, &w.recipient, 10i128).into_val(&e);
    let mut altered = w.entry(&w.asset.address, "transfer", args, EVERYDAY, 3);
    let xdr::SorobanCredentials::AddressV2(creds) = &mut altered.credentials else {
        unreachable!()
    };
    creds.nonce += 1;
    assert!(w
        .asset
        .set_auths(&[altered])
        .try_transfer(&w.account, &w.recipient, &10)
        .is_err());
    w.signer = Signer::Delegated(w.recipient.clone());
    assert!(!w.transfer(10, 5));
    assert_eq!(w.asset.balance(&w.account), 500);
    assert_eq!(w.budget.spent(&w.account, &EVERYDAY), 0);
}

#[test]
#[ignore = "build all four Wasm contracts first with stellar contract build --locked"]
fn wasm_account_authorizes_real_sac_calls_locally() {
    let e = Env::default();
    let w = Wallet::register(&e, true);
    w.heartbeat(1);
    assert!(w.transfer(80, 2));
    assert!(!w.transfer(21, 3));
    e.ledger().set_timestamp(191);
    assert!(!w.transfer(10, 4));
    w.heartbeat(5);
    assert!(w.transfer(10, 6));
    assert_eq!(w.asset.balance(&w.recipient), 90);
}

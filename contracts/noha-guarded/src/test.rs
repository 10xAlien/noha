extern crate std;

use super::*;
use ed25519_dalek::{Signer as _, SigningKey as EdKey};
use ml_dsa::{Keypair, MlDsa44, SigningKey};
use mldsa_verifier::{MlDsaVerifier, SignatureData};
use p256::ecdsa::SigningKey as DeviceKey;
use soroban_sdk::{
    testutils::{Address as _, Ledger},
    token::StellarAssetClient,
    xdr::{self, ToXdr},
    Val,
};

const NEURAL: u8 = 1;
const BOT: u8 = 2;
const DEVICE: u8 = 4;
const GUARDIAN: u8 = 8;
const BOTH: u8 = DEVICE | GUARDIAN;
const START: u64 = 100;
const EXPIRES: u64 = DAY * 2 + 500;

fn seed() -> [u8; 32] {
    let mut bytes = [0; 32];
    getrandom::fill(&mut bytes).unwrap();
    bytes
}

fn device() -> DeviceKey {
    loop {
        if let Ok(key) = DeviceKey::from_slice(&seed()) {
            return key;
        }
    }
}

fn commitment(e: &Env, key: &SigningKey<MlDsa44>) -> BytesN<32> {
    e.crypto()
        .sha256(&Bytes::from_slice(e, &key.verifying_key().encode()))
        .to_bytes()
}

fn load(name: &str) -> std::vec::Vec<u8> {
    std::fs::read(
        std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../target/wasm32v1-none/release")
            .join(name),
    )
    .expect("build noha-guarded and mldsa-verifier first")
}

struct Wallet<'a> {
    e: &'a Env,
    key: SigningKey<MlDsa44>,
    agent: EdKey,
    owner: DeviceKey,
    guardian: EdKey,
    account: NohaGuardedClient<'a>,
    merchant: Address,
    recipient: Address,
    asset: StellarAssetClient<'a>,
}

impl<'a> Wallet<'a> {
    fn new(e: &'a Env) -> Self {
        Self::register(e, false)
    }

    fn register(e: &'a Env, wasm: bool) -> Self {
        e.ledger().set_timestamp(START);
        let key = SigningKey::from_seed(&seed().into());
        let agent = EdKey::from_bytes(&seed());
        let owner = device();
        let guardian = EdKey::from_bytes(&seed());
        let public = |k: &EdKey| BytesN::from_array(e, k.verifying_key().as_bytes());
        let verifier = if wasm {
            e.register(load("mldsa_verifier.wasm").as_slice(), ())
        } else {
            e.register(MlDsaVerifier, ())
        };
        let token = e
            .register_stellar_asset_contract_v2(Address::generate(e))
            .address();
        let merchant = Address::generate(e);
        let config = GuardedConfig {
            verifier,
            commitment: commitment(e, &key),
            token: token.clone(),
            merchant: merchant.clone(),
            agent: public(&agent),
            owner: passkey::public(e, &owner),
            guardian: public(&guardian),
            agent_until: EXPIRES,
            agent_limit: 30,
            everyday_limit: 100,
            daily_limit: 200,
        };
        let account = if wasm {
            e.register(load("noha_guarded.wasm").as_slice(), (config,))
        } else {
            e.register(NohaGuarded, (config,))
        };
        let asset = StellarAssetClient::new(e, &token);
        // Only test-asset issuance is mocked. The account never authorizes via a mock.
        asset.mock_all_auths().mint(&account, &500);
        e.set_auths(&[]);
        Self {
            e,
            key,
            agent,
            owner,
            guardian,
            account: NohaGuardedClient::new(e, &account),
            merchant,
            recipient: Address::generate(e),
            asset,
        }
    }

    fn proof(&self, rule: u32, roles: u8, payload: BytesN<32>) -> Proof {
        let e = self.e;
        let digest = AuthDigestPreimage {
            account: self.account.address.clone(),
            signature_payload: payload,
            context_rule_ids: vec![e, rule],
        }
        .digest(e)
        .to_array();
        let sign = |key: &EdKey| BytesN::from_array(e, &key.sign(&digest).to_bytes());
        let neural = (roles & NEURAL != 0).then(|| {
            let sig = self
                .key
                .expanded_key()
                .sign_deterministic(&digest, b"noha:auth:v1")
                .unwrap();
            SignatureData {
                public_key: Bytes::from_slice(e, &self.key.verifying_key().encode()),
                signature: Bytes::from_slice(e, &sig.encode()),
            }
            .to_xdr(e)
        });
        Proof {
            rule,
            neural,
            agent: (roles & BOT != 0).then(|| sign(&self.agent)),
            owner: (roles & DEVICE != 0).then(|| passkey::sign(e, &self.owner, &digest)),
            guardian: (roles & GUARDIAN != 0).then(|| sign(&self.guardian)),
        }
    }

    fn entry(
        &self,
        contract: &Address,
        name: &str,
        args: Vec<Val>,
        rule: u32,
        roles: u8,
        nonce: i64,
    ) -> xdr::SorobanAuthorizationEntry {
        let e = self.e;
        let root_invocation = xdr::SorobanAuthorizedInvocation {
            function: xdr::SorobanAuthorizedFunction::ContractFn(xdr::InvokeContractArgs {
                contract_address: contract.into(),
                function_name: name.try_into().unwrap(),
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
        let address = &self.account.address;
        let preimage = xdr::HashIdPreimage::SorobanAuthorizationWithAddress(
            xdr::HashIdPreimageSorobanAuthorizationWithAddress {
                network_id: xdr::Hash(e.ledger().get().network_id),
                address: address.into(),
                nonce,
                signature_expiration_ledger,
                invocation: root_invocation.clone(),
            },
        );
        let wire = xdr::WriteXdr::to_xdr(&preimage, xdr::Limits::none()).unwrap();
        let payload = e.crypto().sha256(&Bytes::from_slice(e, &wire)).to_bytes();
        let proof: Val = self.proof(rule, roles, payload).into_val(e);
        xdr::SorobanAuthorizationEntry {
            credentials: xdr::SorobanCredentials::AddressV2(xdr::SorobanAddressCredentials {
                address: address.into(),
                nonce,
                signature_expiration_ledger,
                signature: xdr::ScVal::try_from_val(e, &proof).unwrap(),
            }),
            root_invocation,
        }
    }

    fn pulse(&self, roles: u8, nonce: i64) -> bool {
        let auth = self.entry(
            &self.account.address,
            "heartbeat",
            vec![self.e],
            HEARTBEAT,
            roles,
            nonce,
        );
        self.account.set_auths(&[auth]).try_heartbeat().is_ok()
    }

    fn payment(
        &self,
        to: &Address,
        amount: i128,
        rule: u32,
        roles: u8,
        nonce: i64,
    ) -> xdr::SorobanAuthorizationEntry {
        let args = (&self.account.address, to, amount).into_val(self.e);
        self.entry(&self.asset.address, "transfer", args, rule, roles, nonce)
    }

    fn spend(&self, to: &Address, amount: i128, rule: u32, roles: u8, nonce: i64) -> bool {
        let auth = self.payment(to, amount, rule, roles, nonce);
        self.asset
            .set_auths(&[auth])
            .try_transfer(&self.account.address, to, &amount)
            .is_ok()
    }

    fn admin(&self, rule: u32, next: &BytesN<32>, revision: u32, roles: u8, nonce: i64) -> bool {
        let name = match rule {
            PROPOSE => "propose",
            CANCEL => "cancel",
            RECOVER => "recover",
            _ => unreachable!(),
        };
        let auth = self.entry(
            &self.account.address,
            name,
            (next, revision).into_val(self.e),
            rule,
            roles,
            nonce,
        );
        let auths = [auth];
        let client = self.account.set_auths(&auths);
        match rule {
            PROPOSE => client.try_propose(next, &revision).is_ok(),
            CANCEL => client.try_cancel(next, &revision).is_ok(),
            RECOVER => client.try_recover(next, &revision).is_ok(),
            _ => unreachable!(),
        }
    }
}

#[test]
fn revocation_requires_both_admin_factors_and_survives_rollover() {
    let e = Env::default();
    let w = Wallet::new(&e);
    let revoke = |roles, nonce| {
        let auth = w.entry(&w.account.address, "revoke", vec![&e], REVOKE, roles, nonce);
        w.account.set_auths(&[auth]).try_revoke().is_ok()
    };
    assert!(!revoke(DEVICE, 1));
    assert!(!revoke(GUARDIAN, 2));
    assert!(!revoke(BOT, 3));
    assert!(w.spend(&w.merchant, 5, AGENT, BOT, 4));
    assert!(w.pulse(NEURAL, 5));
    assert!(revoke(BOTH, 6));
    assert!(!revoke(BOTH, 7));
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 8));
    assert!(!w.spend(&w.merchant, 30, ESCALATE, BOT | NEURAL, 9));
    assert!(w.spend(&w.recipient, 10, EVERYDAY, NEURAL, 10));
    assert_eq!(w.account.state().spent, 15);
    assert_eq!(w.account.state().agent_spent, 5);
    e.ledger().set_timestamp(START + DAY);
    assert!(w.account.state().revoked);
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 11));
    assert_eq!(w.asset.balance(&w.account.address), 485);
}

#[test]
fn agent_budget_requires_fresh_cosign_and_preserves_balances() {
    let e = Env::default();
    let w = Wallet::new(&e);
    assert!(!w.spend(&w.recipient, 1, AGENT, BOT, 1));
    assert!(!w.spend(&w.merchant, 1, AGENT, DEVICE, 2));
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT | NEURAL, 3));
    assert!(w.spend(&w.merchant, 10, AGENT, BOT, 4));
    assert!(w.spend(&w.merchant, 20, AGENT, BOT, 5));
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 6));
    assert!(!w.spend(&w.merchant, 1, ESCALATE, BOT | NEURAL, 7));
    assert!(!w.pulse(BOT, 8));
    assert!(w.pulse(NEURAL, 9));
    assert!(!w.spend(&w.recipient, 1, ESCALATE, BOT | NEURAL, 10));
    assert!(!w.spend(&w.merchant, 1, ESCALATE, BOT, 11));
    assert!(!w.spend(&w.merchant, 1, ESCALATE, NEURAL, 12));
    e.ledger().set_timestamp(START + 90);
    assert!(w.spend(&w.merchant, 5, ESCALATE, BOT | NEURAL, 13));
    e.ledger().set_timestamp(START + 91);
    assert!(!w.spend(&w.merchant, 5, ESCALATE, BOT | NEURAL, 14));
    assert_eq!(w.asset.balance(&w.merchant), 35);
    assert_eq!(w.asset.balance(&w.account.address), 465);
    assert_eq!(w.account.state().agent_spent, 35);
    assert_eq!(w.account.state().spent, 35);
}

#[test]
fn direct_and_agent_transfers_share_high_value_and_daily_limits() {
    let e = Env::default();
    let w = Wallet::new(&e);
    assert!(!w.spend(&w.recipient, 70, EVERYDAY, NEURAL, 1));
    assert!(w.pulse(NEURAL, 2));
    assert!(w.spend(&w.recipient, 90, EVERYDAY, NEURAL, 3));
    assert!(w.spend(&w.merchant, 10, AGENT, BOT, 4));
    // Under the agent budget, but the shared everyday allowance is exhausted.
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 5));
    assert!(!w.spend(&w.merchant, 1, ESCALATE, BOT | NEURAL, 6));
    assert!(w.spend(&w.merchant, 1, ESCALATE, BOT | NEURAL | DEVICE, 7));
    assert!(!w.spend(&w.recipient, 1, EVERYDAY, NEURAL, 8));
    assert!(!w.spend(&w.recipient, 1, HIGH, NEURAL, 9));
    assert!(!w.spend(&w.recipient, 1, HIGH, DEVICE, 10));
    assert!(w.spend(&w.recipient, 99, HIGH, NEURAL | DEVICE, 11));
    assert!(w.pulse(NEURAL, 12));
    assert!(!w.spend(&w.recipient, 1, HIGH, NEURAL | DEVICE, 13));
    assert!(!w.spend(&w.merchant, 1, ESCALATE, BOT | NEURAL | DEVICE, 14));
    assert_eq!(w.account.state().spent, 200);
    assert_eq!(w.asset.balance(&w.account.address), 300);
}

#[test]
fn wrong_passkey_and_raw_ed25519_cannot_replace_owner_assertion() {
    let e = Env::default();
    let mut w = Wallet::new(&e);
    assert!(w.pulse(NEURAL, 1));
    let payload = BytesN::from_array(&e, &[7; 32]);
    let context = Context::Contract(ContractContext {
        contract: w.asset.address.clone(),
        fn_name: symbol_short!("transfer"),
        args: (&w.account.address, &w.recipient, 150i128).into_val(&e),
    });
    let mut proof = w.proof(HIGH, NEURAL | DEVICE, payload.clone());
    let digest = AuthDigestPreimage {
        account: w.account.address.clone(),
        signature_payload: payload.clone(),
        context_rule_ids: vec![&e, HIGH],
    }
    .digest(&e);
    // Even a valid guardian signature on this digest cannot replace WebAuthn.
    let ed = w.guardian.sign(&digest.to_array());
    proof.owner = Some(Bytes::from_array(&e, &ed.to_bytes()));
    assert_eq!(
        e.try_invoke_contract_check_auth::<Error>(
            &w.account.address,
            &payload,
            proof.into_val(&e),
            &vec![&e, context],
        ),
        Err(Ok(Error::Factors))
    );
    let enrolled = core::mem::replace(&mut w.owner, device());
    assert!(!w.spend(&w.recipient, 150, HIGH, NEURAL | DEVICE, 2));
    assert!(!w.spend(&w.merchant, 150, ESCALATE, NEURAL | DEVICE | BOT, 3));
    let candidate = BytesN::from_array(&e, &[8; 32]);
    assert!(!w.admin(PROPOSE, &candidate, 0, BOTH, 4));
    assert_eq!(w.account.state().pending, None);
    assert_eq!(w.account.state().spent, 0);
    w.owner = enrolled;
    assert!(w.spend(&w.recipient, 150, HIGH, NEURAL | DEVICE, 5));
}

#[test]
fn ledger_day_rolls_over_without_extending_agent_or_presence() {
    let e = Env::default();
    let w = Wallet::new(&e);
    assert!(w.pulse(NEURAL, 1));
    assert!(w.spend(&w.merchant, 30, AGENT, BOT, 2));
    e.ledger().set_timestamp(DAY - 1);
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 3));
    e.ledger().set_timestamp(DAY);
    assert_eq!(w.account.state().spent, 0);
    assert!(!w.spend(&w.merchant, 31, ESCALATE, BOT | NEURAL, 4));
    assert!(w.spend(&w.merchant, 30, AGENT, BOT, 5));
    e.ledger().set_timestamp(EXPIRES - 1);
    assert!(w.spend(&w.merchant, 10, AGENT, BOT, 6));
    e.ledger().set_timestamp(EXPIRES);
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 7));
    assert!(w.pulse(NEURAL, 8));
    assert!(!w.spend(&w.merchant, 31, ESCALATE, BOT | NEURAL, 9));
    e.ledger().set_timestamp(DAY * 3);
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 10));
    assert_eq!(w.asset.balance(&w.merchant), 70);
}

#[test]
fn host_rejects_reuse_expiry_nonce_tampering_and_wrong_keys() {
    let e = Env::default();
    let mut w = Wallet::new(&e);
    assert!(w.account.try_heartbeat().is_err());
    let submit = |entry| {
        w.asset
            .set_auths(&[entry])
            .try_transfer(&w.account.address, &w.merchant, &5)
            .is_ok()
    };
    let good = w.payment(&w.merchant, 5, AGENT, BOT, 1);
    assert!(submit(good.clone()));
    assert!(!submit(good));
    let mut tampered = w.payment(&w.merchant, 5, AGENT, BOT, 2);
    let xdr::SorobanCredentials::AddressV2(creds) = &mut tampered.credentials else {
        unreachable!()
    };
    creds.nonce += 1;
    assert!(!submit(tampered));
    let late = w.payment(&w.merchant, 5, AGENT, BOT, 4);
    e.ledger().set_sequence_number(e.ledger().sequence() + 101);
    assert!(!submit(late));
    let not_agent = EdKey::from_bytes(&seed());
    w.agent = not_agent;
    assert!(!w.spend(&w.merchant, 5, AGENT, BOT, 5));
    w.key = SigningKey::from_seed(&seed().into());
    assert!(!w.pulse(NEURAL, 6));
    assert_eq!(w.account.state().heartbeat, None);
    assert_eq!(w.asset.balance(&w.merchant), 5);
    assert_eq!(w.account.state().spent, 5);
}

#[test]
fn no_other_assets_methods_or_mixed_contexts() {
    let e = Env::default();
    let w = Wallet::new(&e);
    let other = e
        .register_stellar_asset_contract_v2(Address::generate(&e))
        .address();
    let token = StellarAssetClient::new(&e, &other);
    token.mock_all_auths().mint(&w.account.address, &100);
    e.set_auths(&[]);
    let args: Vec<Val> = (&w.account.address, &w.merchant, 10i128).into_val(&e);
    let auth = w.entry(&other, "transfer", args.clone(), AGENT, BOT, 1);
    assert!(token
        .set_auths(&[auth])
        .try_transfer(&w.account.address, &w.merchant, &10)
        .is_err());
    assert_eq!(token.balance(&w.account.address), 100);
    let burn = w.entry(
        &w.asset.address,
        "burn",
        (&w.account.address, 10i128).into_val(&e),
        AGENT,
        BOT,
        2,
    );
    assert!(w
        .asset
        .set_auths(&[burn])
        .try_burn(&w.account.address, &10)
        .is_err());
    let call = Context::Contract(ContractContext {
        contract: w.asset.address.clone(),
        fn_name: symbol_short!("transfer"),
        args,
    });
    let payload = BytesN::from_array(&e, &[3; 32]);
    let proof = w.proof(AGENT, BOT, payload.clone());
    let check = |contexts| {
        e.try_invoke_contract_check_auth::<Error>(
            &w.account.address,
            &payload,
            proof.clone().into_val(&e),
            &contexts,
        )
    };
    assert_eq!(check(vec![&e]), Err(Ok(Error::Route)));
    assert_eq!(check(vec![&e, call.clone(), call]), Err(Ok(Error::Route)));
    assert!(!w.spend(&w.merchant, 0, AGENT, BOT, 3));
    assert!(!w.spend(&w.merchant, -1, AGENT, BOT, 4));
    assert!(!w.spend(&w.merchant, 1, 99, BOT, 5));
    assert_eq!(w.account.state().spent, 0);
    assert_eq!(w.asset.balance(&w.account.address), 500);
}

#[test]
fn failed_asset_transfer_rolls_back_authorized_spending() {
    let e = Env::default();
    let w = Wallet::new(&e);
    for day in 0..2 {
        e.ledger().set_timestamp(START + DAY * day);
        assert!(w.pulse(NEURAL, 10 * day as i64 + 1));
        assert!(w.spend(
            &w.recipient,
            200,
            HIGH,
            NEURAL | DEVICE,
            10 * day as i64 + 2
        ));
    }
    e.ledger().set_timestamp(START + 2 * DAY);
    assert!(w.pulse(NEURAL, 21));
    // Within the policy limit, but only 100 units remain.
    assert!(!w.spend(&w.recipient, 150, HIGH, NEURAL | DEVICE, 22));
    assert_eq!(w.account.state().spent, 0);
    assert!(w.spend(&w.recipient, 100, EVERYDAY, NEURAL, 23));
    assert_eq!(w.asset.balance(&w.account.address), 0);
    assert_eq!(w.account.state().spent, 100);
}

#[test]
fn recovery_requires_two_approvals_delay_exact_replacement_and_fresh_heartbeat() {
    let e = Env::default();
    let mut w = Wallet::new(&e);
    let replacement = SigningKey::from_seed(&seed().into());
    let next = commitment(&e, &replacement);
    let unrelated = BytesN::from_array(&e, &[8; 32]);
    assert!(w.pulse(NEURAL, 1));
    assert!(!w.admin(PROPOSE, &next, 0, DEVICE, 2));
    assert!(!w.admin(PROPOSE, &next, 0, GUARDIAN, 3));
    assert!(!w.admin(PROPOSE, &next, 0, NEURAL | GUARDIAN, 4));
    assert!(w.admin(PROPOSE, &next, 0, BOTH, 5));
    assert_eq!(w.account.state().heartbeat, None);
    assert_eq!(w.account.state().ready_at, START + DAY);
    assert!(!w.admin(PROPOSE, &unrelated, 0, BOTH, 6));
    assert!(!w.pulse(NEURAL, 7));
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 8));
    e.ledger().set_timestamp(START + DAY - 1);
    assert!(!w.admin(RECOVER, &next, 0, BOTH, 9));
    e.ledger().set_timestamp(START + DAY);
    assert!(!w.admin(RECOVER, &unrelated, 0, BOTH, 10));
    assert!(!w.admin(RECOVER, &next, 1, BOTH, 11));
    assert!(!w.admin(RECOVER, &next, 0, DEVICE, 12));
    assert!(w.admin(RECOVER, &next, 0, BOTH, 13));
    assert_eq!(w.account.state().revision, 1);
    assert_eq!(w.account.state().pending, None);
    assert_eq!(w.account.config().commitment, next);
    assert!(!w.pulse(NEURAL, 14));
    w.key = replacement;
    assert!(!w.spend(&w.recipient, 1, EVERYDAY, NEURAL, 15));
    assert!(w.pulse(NEURAL, 16));
    assert!(w.spend(&w.recipient, 1, EVERYDAY, NEURAL, 17));
}

#[test]
fn cancellation_invalidates_stale_proposals_and_keeps_day_totals() {
    let e = Env::default();
    let w = Wallet::new(&e);
    let next = BytesN::from_array(&e, &[4; 32]);
    let original = w.account.config().commitment;
    assert!(w.spend(&w.merchant, 30, AGENT, BOT, 1));
    assert!(!w.admin(PROPOSE, &original, 0, BOTH, 2));
    assert!(w.admin(PROPOSE, &next, 0, BOTH, 3));
    assert!(!w.admin(CANCEL, &next, 0, GUARDIAN, 4));
    assert!(!w.admin(CANCEL, &original, 0, BOTH, 5));
    assert!(w.admin(CANCEL, &next, 0, BOTH, 6));
    assert_eq!(w.account.config().commitment, original);
    assert_eq!(w.account.state().revision, 1);
    assert!(!w.admin(PROPOSE, &next, 0, BOTH, 7));
    assert!(!w.admin(RECOVER, &next, 0, BOTH, 8));
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 9));
    assert_eq!(w.account.state().agent_spent, 30);
}

#[test]
#[ignore = "build mldsa-verifier and noha-guarded Wasm first"]
fn local_wasm_enforces_two_and_three_factor_escalation_and_recovery() {
    let e = Env::default();
    let mut w = Wallet::register(&e, true);
    assert!(w.spend(&w.merchant, 30, AGENT, BOT, 1));
    assert!(!w.spend(&w.merchant, 1, AGENT, BOT, 2));
    assert!(w.pulse(NEURAL, 3));
    assert!(w.spend(&w.merchant, 70, ESCALATE, BOT | NEURAL, 4));
    assert!(!w.spend(&w.merchant, 10, ESCALATE, BOT | NEURAL, 5));
    assert!(w.spend(&w.merchant, 10, ESCALATE, BOT | NEURAL | DEVICE, 6));
    assert_eq!(w.asset.balance(&w.merchant), 110);
    let replacement = SigningKey::from_seed(&seed().into());
    let next = commitment(&e, &replacement);
    assert!(w.admin(PROPOSE, &next, 0, BOTH, 7));
    assert!(!w.admin(RECOVER, &next, 0, BOTH, 8));
    e.ledger().set_timestamp(START + DAY);
    assert!(w.admin(RECOVER, &next, 0, BOTH, 9));
    assert!(!w.pulse(NEURAL, 10));
    w.key = replacement;
    assert!(w.pulse(NEURAL, 11));
    assert!(w.spend(&w.recipient, 1, EVERYDAY, NEURAL, 12));
}

mod lifecycle;

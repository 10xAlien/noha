//! Fork one local ledger at ages 90 and 91. In --paced mode acknowledge the public
//! heartbeat before waiting for an optional payment and also check age 40. No RPC.
use mldsa_verifier::SignatureData;
use noha_account::AccountConfig;
use presence_policy::PresencePolicyClient;
use soroban_sdk::{
    map,
    testutils::{EnvTestConfig, Ledger},
    token::StellarAssetClient,
    vec,
    xdr::{self, ToXdr},
    Address, Bytes, BytesN, Env, IntoVal, TryFromVal, Val, Vec,
};
use spend_limit_policy::SpendLimitPolicyClient;
use std::{
    io::{Read, Write},
    path::Path,
};
use stellar_accounts::smart_account::{AuthPayload, Signer};

const NETWORK: &[u8] = b"Noha isolated local proof v1";
const TOKEN: &str = "CCMQ7TB6V3DJWSJWCKC366V2HCCTKVVOP5M4E7QFOZTJF5YAY7SVCSXP";
const START: u64 = 10_000;
const PUBLIC: usize = 1312;
const SIG: usize = 2420;

fn id(e: &Env, n: u8) -> Address {
    let addr = xdr::ScAddress::Contract(xdr::ContractId(xdr::Hash([n; 32])));
    Address::try_from_val(e, &addr).unwrap()
}

fn wasm(file: &str) -> std::vec::Vec<u8> {
    std::fs::read(
        Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../target/wasm32v1-none/release")
            .join(file),
    )
    .expect("build the four Noha Wasm contracts first")
}

fn install(e: &Env, commitment: BytesN<32>) {
    let ledger = e.ledger();
    ledger.set_sequence_number(1000);
    ledger.set_timestamp(START);
    ledger.set_network_id(e.crypto().sha256(&Bytes::from_slice(e, NETWORK)).to_array());
    // SDK 30.0.0 creates asset 'aaa', issuer generator index 1, on our private network.
    let token = e.register_stellar_asset_contract_v2(id(e, 6)).address();
    assert_eq!(token, Address::from_str(e, TOKEN));
    let verifier = e.register_at(&id(e, 1), wasm("mldsa_verifier.wasm").as_slice(), ());
    let presence = e.register_at(&id(e, 2), wasm("presence_policy.wasm").as_slice(), ());
    let spending = e.register_at(&id(e, 3), wasm("spend_limit_policy.wasm").as_slice(), ());
    let config = AccountConfig {
        verifier,
        commitment,
        presence,
        spending,
        token: token.clone(),
        limit: 100,
        period_ledgers: 20,
    };
    let wallet = e.register_at(&id(e, 4), wasm("noha_account.wasm").as_slice(), (config,));
    // Mock the issuer once to fund the fixture. No account authorization uses mocks.
    StellarAssetClient::new(e, &token)
        .mock_all_auths()
        .mint(&wallet, &500);
    e.set_auths(&[]);
}

fn entry(e: &Env, public: &[u8], signature: &[u8], rule: u32) -> xdr::SorobanAuthorizationEntry {
    let account = id(e, 4);
    let (target, method, args): (Address, &str, Vec<Val>) = match rule {
        0 => (id(e, 2), "heartbeat", (&account, 1u32).into_val(e)),
        1 => (
            Address::from_str(e, TOKEN),
            "transfer",
            (&account, id(e, 5), 10i128).into_val(e),
        ),
        _ => unreachable!(),
    };
    let data = SignatureData {
        public_key: Bytes::from_slice(e, public),
        signature: Bytes::from_slice(e, signature),
    };
    let signer = Signer::External(
        id(e, 1),
        e.crypto().sha256(&data.public_key).to_bytes().to_bytes(),
    );
    let payload: Val = AuthPayload {
        context_rule_ids: vec![e, rule],
        signers: map![e, (signer, data.to_xdr(e))],
    }
    .into_val(e);
    xdr::SorobanAuthorizationEntry {
        credentials: xdr::SorobanCredentials::AddressV2(xdr::SorobanAddressCredentials {
            address: (&account).into(),
            nonce: 101 + i64::from(rule),
            signature_expiration_ledger: 1100,
            signature: xdr::ScVal::try_from_val(e, &payload).unwrap(),
        }),
        root_invocation: xdr::SorobanAuthorizedInvocation {
            function: xdr::SorobanAuthorizedFunction::ContractFn(xdr::InvokeContractArgs {
                contract_address: (&target).into(),
                function_name: method.try_into().unwrap(),
                args: args
                    .iter()
                    .map(|v| xdr::ScVal::try_from_val(e, &v).unwrap())
                    .collect::<std::vec::Vec<_>>()
                    .try_into()
                    .unwrap(),
            }),
            sub_invocations: Default::default(),
        },
    }
}

fn assert_ready(e: &Env) {
    let wallet = id(e, 4);
    let receiver = id(e, 5);
    let token = StellarAssetClient::new(e, &Address::from_str(e, TOKEN));
    let presence = PresencePolicyClient::new(e, &id(e, 2));
    let budget = SpendLimitPolicyClient::new(e, &id(e, 3));
    assert_eq!(presence.last_heartbeat(&wallet, &1), Some(START));
    assert_eq!(token.balance(&wallet), 500);
    assert_eq!(token.balance(&receiver), 0);
    assert_eq!(budget.spent(&wallet, &1), 0);
}

fn branch(e: &Env, age: u64, payment: &xdr::SorobanAuthorizationEntry) {
    e.ledger().set_timestamp(START + age);
    assert_ready(e);
    let wallet = id(e, 4);
    let receiver = id(e, 5);
    let token = StellarAssetClient::new(e, &Address::from_str(e, TOKEN));
    let presence = PresencePolicyClient::new(e, &id(e, 2));
    let budget = SpendLimitPolicyClient::new(e, &id(e, 3));
    let send = || match token
        .set_auths(std::slice::from_ref(payment))
        .try_transfer(&wallet, &receiver, &10)
    {
        Ok(Ok(())) => true,
        Ok(Err(_)) => panic!("unexpected transfer result"),
        Err(_) => false,
    };
    let paid = send();
    assert_eq!(paid, age <= 90);
    if paid {
        assert!(!send(), "a nonce must not authorize two payments");
    }
    let expected = if paid { 10 } else { 0 };
    assert_eq!(token.balance(&wallet), 500 - expected);
    assert_eq!(token.balance(&receiver), expected);
    assert_eq!(budget.spent(&wallet, &1), expected);
    assert_eq!(presence.report_expiry(&wallet, &1), !paid);
    println!("branch {age} {expected} {}", 500 - expected);
}

fn read_payment(reader: &mut impl Read) -> std::vec::Vec<u8> {
    let mut bytes = std::vec::Vec::with_capacity(SIG + 1);
    reader
        .take((SIG + 1) as u64)
        .read_to_end(&mut bytes)
        .expect("failed to read payment");
    assert!(
        bytes.is_empty() || bytes.len() == SIG,
        "invalid payment length"
    );
    bytes
}

fn main() {
    let args: std::vec::Vec<_> = std::env::args().skip(1).collect();
    let paced = args == ["--paced"];
    assert!(args.is_empty() || paced, "unexpected mode");
    let mut input = [0u8; 32 + PUBLIC + SIG];
    let mut reader = std::io::stdin().lock();
    reader
        .read_exact(&mut input)
        .expect("incomplete public proof");
    // In default mode require the complete frame before running the fixture.
    let upfront = (!paced).then(|| {
        let signature = read_payment(&mut reader);
        assert_eq!(signature.len(), SIG, "incomplete public proof");
        signature
    });
    let (digest, proof) = input.split_at(32);
    let (public, beat) = proof.split_at(PUBLIC);
    let config = EnvTestConfig {
        capture_snapshot_at_drop: false,
    };
    let e = Env::new_with_config(config.clone());
    let commitment = BytesN::from_array(&e, digest.try_into().unwrap());
    assert_eq!(
        e.crypto().sha256(&Bytes::from_slice(&e, public)).to_bytes(),
        commitment
    );
    install(&e, commitment);
    let heartbeat = entry(&e, public, beat, 0);
    PresencePolicyClient::new(&e, &id(&e, 2))
        .set_auths(&[heartbeat])
        .heartbeat(&id(&e, 4), &1);
    let pay = upfront.unwrap_or_else(|| {
        assert_ready(&e);
        println!("heartbeat verified");
        std::io::stdout()
            .flush()
            .expect("heartbeat acknowledgement");
        read_payment(&mut reader)
    });
    if pay.is_empty() {
        assert_ready(&e);
        println!("payment absent");
        println!("verified");
        return;
    }
    let payment = entry(&e, public, &pay, 1);
    let snapshot = e.to_ledger_snapshot();
    let ages: &[u64] = if paced { &[40, 90, 91] } else { &[90, 91] };
    for &age in ages {
        let mut fork = Env::from_ledger_snapshot(snapshot.clone());
        fork.set_config(config.clone());
        branch(&fork, age, &payment);
    }
    println!("verified");
}

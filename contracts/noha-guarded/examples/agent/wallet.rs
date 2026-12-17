//! One reviewed local XLM instruction in a fresh ledger. Only the ledger
//! fixtures are initialized by the host. Guarded and the verifier run in Wasm.
use super::{browser, ephemeral, ephemeral_owner, id, wasm, Host, START};
use noha_guarded::{GuardedConfig, NohaGuardedClient};
use sha2::{Digest, Sha256};
use soroban_sdk::{
    contracttype,
    testutils::{EnvTestConfig, Ledger},
    token::StellarAssetClient,
    xdr, Address, Bytes, BytesN, Env, TryFromVal,
};
use std::{io::Read, rc::Rc};

const UNIT: i128 = 10_000_000;
const RESERVE: i128 = 10 * UNIT;
const LIMIT: i128 = 200 * UNIT;

fn field<const N: usize>(input: &mut impl Read) -> [u8; N] {
    let mut raw = [0; N];
    input.read_exact(&mut raw).expect("missing wallet field");
    raw
}

fn amount(input: &mut impl Read) -> i128 {
    u64::from_be_bytes(field(input)).into()
}

// A pre-funded account fixture so the real native SAC can transfer to a G address.
fn classic(e: &Env, key: [u8; 32], balance: i128) -> Address {
    let account_id = xdr::AccountId(xdr::PublicKey::PublicKeyTypeEd25519(xdr::Uint256(key)));
    let address = Address::try_from_val(e, &xdr::ScAddress::Account(account_id.clone())).unwrap();
    let key = xdr::LedgerKey::Account(xdr::LedgerKeyAccount {
        account_id: account_id.clone(),
    });
    let entry = xdr::LedgerEntry {
        data: xdr::LedgerEntryData::Account(xdr::AccountEntry {
            account_id,
            balance: balance.try_into().unwrap(),
            flags: 0,
            home_domain: Default::default(),
            inflation_dest: None,
            num_sub_entries: 0,
            seq_num: xdr::SequenceNumber(0),
            thresholds: xdr::Thresholds([1; 4]),
            signers: xdr::VecM::default(),
            ext: xdr::AccountEntryExt::V0,
        }),
        last_modified_ledger_seq: 0,
        ext: xdr::LedgerEntryExt::V0,
    };
    e.host()
        .add_ledger_entry(&Rc::new(key), &Rc::new(entry), None)
        .unwrap();
    address
}

// Match the stored key of Guarded V2 only for initializing a fresh local snapshot.
#[contracttype]
enum FixtureKey {
    State,
}

fn check_expiry(host: &Host, request: &xdr::SorobanAuthorizationEntry, value: i128) {
    // The exact same authorized call must fail on a fork at +91 s, before
    // its nonce has been consumed. Both forks retain the same ledger height.
    let mut late = Env::from_ledger_snapshot(host.e.to_ledger_snapshot());
    late.set_config(EnvTestConfig {
        capture_snapshot_at_drop: false,
    });
    late.ledger().set_timestamp(START + 91);
    let address = |a: &Address| Address::try_from_val(&late, &xdr::ScAddress::from(a)).unwrap();
    let wallet = address(&host.wallet);
    let merchant = address(&host.merchant);
    let token = StellarAssetClient::new(&late, &address(&host.token.address));
    let account = NohaGuardedClient::new(&late, &wallet);
    assert_eq!(account.state().heartbeat, Some(START));
    assert!(token
        .set_auths(std::slice::from_ref(request))
        .try_transfer(&wallet, &merchant, &value)
        .is_err());
    assert_eq!(token.balance(&merchant), RESERVE);
    assert_eq!(token.balance(&wallet), host.token.balance(&host.wallet));
    assert_eq!(
        account.state().spent,
        NohaGuardedClient::new(host.e, &host.wallet).state().spent
    );
    println!("expired_91s denied");
}

pub(super) fn check(
    e: &Env,
    commitment: BytesN<32>,
    heartbeat: Bytes,
    payment: Bytes,
    input: &mut impl Read,
) {
    let review: [u8; 32] = field(input);
    let destination: [u8; 32] = field(input);
    let balance = amount(input);
    let spent = amount(input);
    let delegated = amount(input);
    let value = amount(input);
    let age = u32::from_be_bytes(field(input)) as u64;
    let [rule] = field(input);
    assert!(matches!(rule, 1 | 2 | 4));
    assert!(balance <= 500 * UNIT && delegated <= spent && spent <= LIMIT);
    assert!(value > 0 && value <= balance);
    let owner = if spent + value > 100 * UNIT {
        Some(browser::Assertion::read(e, input))
    } else {
        None
    };
    assert_eq!(input.read(&mut [0]).unwrap(), 0);

    // Isolate signatures per instruction, binding the outer receipt and nonce.
    let mut network = Sha256::new();
    network.update(b"Noha local Guarded V2: ");
    for byte in review {
        network.update(format!("{byte:02x}").as_bytes());
    }
    e.ledger().set_network_id(network.finalize().into());
    e.ledger().set_sequence_number(1000);
    e.ledger().set_timestamp(START);
    let native = e
        .host()
        .invoke_function(xdr::HostFunction::CreateContract(xdr::CreateContractArgs {
            contract_id_preimage: xdr::ContractIdPreimage::Asset(xdr::Asset::Native),
            executable: xdr::ContractExecutable::StellarAsset,
        }))
        .unwrap();
    let token_id = Address::try_from_val(e, &native).unwrap();
    let token = StellarAssetClient::new(e, &token_id);
    let merchant = classic(e, destination, RESERVE);
    let verifier = e.register_at(&id(e, 1), wasm("mldsa_verifier.wasm").as_slice(), ());
    let agent = ephemeral();
    let config = GuardedConfig {
        verifier,
        commitment,
        token: token_id,
        merchant: merchant.clone(),
        agent: BytesN::from_array(e, agent.verifying_key().as_bytes()),
        owner: owner
            .as_ref()
            .map_or_else(|| ephemeral_owner(e), |a| a.key.clone()),
        guardian: BytesN::from_array(e, ephemeral().verifying_key().as_bytes()),
        agent_until: START + 3600,
        agent_limit: 50 * UNIT,
        everyday_limit: 100 * UNIT,
        daily_limit: LIMIT,
    };
    let wallet = e.register_at(&id(e, 4), wasm("noha_guarded.wasm").as_slice(), (config,));
    let account = NohaGuardedClient::new(e, &wallet);
    let mut initial = account.state();
    initial.spent = spent;
    initial.agent_spent = delegated;
    e.as_contract(&wallet, || {
        e.storage().instance().set(&FixtureKey::State, &initial)
    });
    assert_eq!(account.state().spent, spent);
    assert_eq!(account.state().agent_spent, delegated);

    let issuer = classic(e, ephemeral().verifying_key().to_bytes(), balance + RESERVE);
    token.mock_all_auths().transfer(&issuer, &wallet, &balance);
    e.set_auths(&[]);
    let host = Host {
        e,
        wallet,
        merchant,
        token,
        agent,
    };
    let to = &host.merchant;
    let unchanged = || {
        assert_eq!(host.token.balance(&host.wallet), balance);
        assert_eq!(host.token.balance(to), RESERVE);
        assert_eq!(account.state().spent, spent);
        assert_eq!(account.state().agent_spent, delegated);
    };
    unchanged();
    println!("fund {balance} {spent} {delegated}");
    let (nonce, assertion) = owner.map_or((104, None), |a| (a.nonce, Some(a.proof)));
    assert_eq!(nonce, 104);
    let request = host.signed_entry(
        rule.into(),
        nonce,
        Some((to, value)),
        Some(payment.clone()),
        assertion.clone(),
    );
    assert!(!host.pay(to, value, &request));
    unchanged();
    println!("missing_heartbeat denied");

    let pulse = host.entry(0, 103, None, Some(heartbeat));
    account.set_auths(&[pulse]).heartbeat();
    assert_eq!(account.state().heartbeat, Some(START));
    println!("heartbeat verified");
    check_expiry(&host, &request, value);
    e.ledger().set_timestamp(START + age);
    // Keep the original neural signature when the amount changes by one stroop.
    let edited = if value == 1 { 2 } else { value - 1 };
    let changed = host.signed_entry(
        rule.into(),
        nonce,
        Some((to, edited)),
        Some(payment),
        assertion,
    );
    assert!(!host.pay(to, edited, &changed));
    unchanged();
    println!("amount_edit {edited} denied");
    if !host.pay(to, value, &request) {
        unchanged();
        println!("transfer denied");
        return;
    }
    assert!(age <= 90);
    let updated = || {
        assert_eq!(host.token.balance(&host.wallet), balance - value);
        assert_eq!(host.token.balance(to), RESERVE + value);
        assert_eq!(account.state().spent, spent + value);
        assert_eq!(
            account.state().agent_spent,
            delegated + if rule == 4 { value } else { 0 }
        );
    };
    updated();
    println!(
        "transfer {rule} {value} {} {}",
        balance - value,
        spent + value
    );
    assert!(!host.pay(to, value, &request));
    updated();
    println!("repeat denied");
    println!("verified");
}

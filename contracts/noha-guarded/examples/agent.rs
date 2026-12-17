//! Local Wasm proof. Input carries public proof bytes including an optional owner assertion.
//! No RPC connection, user signing keys, transaction submission or ledger persistence.
#[path = "agent/browser.rs"]
mod browser;
#[path = "agent/wallet.rs"]
mod wallet;

use ed25519_dalek::{Signer as _, SigningKey};
use mldsa_verifier::SignatureData;
use noha_guarded::{GuardedConfig, NohaGuardedClient, Proof};
use soroban_sdk::{
    testutils::{EnvTestConfig, Ledger},
    token::StellarAssetClient,
    vec,
    xdr::{self, ToXdr},
    Address, Bytes, BytesN, Env, IntoVal, TryFromVal, Val, Vec,
};
use std::{io::Read, path::Path};
use stellar_accounts::smart_account::AuthDigestPreimage;

const NETWORK: &[u8] = b"Noha isolated agent v1";
const TOKEN: &str = "CAOXQG4CWBRP2JBEWS2VY4EIBN7QOAHEIHHEDA5BTU4A7BXKY3WB4GWU";
const START: u64 = 10_000;
const PUBLIC: usize = 1312;
const SIG: usize = 2420;
const EXPIRY: u32 = 1100;

fn id(e: &Env, n: u8) -> Address {
    let address = xdr::ScAddress::Contract(xdr::ContractId(xdr::Hash([n; 32])));
    Address::try_from_val(e, &address).unwrap()
}

fn wasm(name: &str) -> std::vec::Vec<u8> {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    let built = root.join("target/wasm32v1-none/release").join(name);
    let path = if built.exists() {
        built
    } else {
        root.join("release").join(name)
    };
    std::fs::read(path).expect("restore contracts/release or rebuild with make contracts")
}

fn ephemeral() -> SigningKey {
    let mut seed = [0; 32];
    getrandom::fill(&mut seed).expect("ephemeral key generation failed");
    SigningKey::from_bytes(&seed)
}

fn ephemeral_owner(e: &Env) -> BytesN<65> {
    loop {
        let mut seed = [0; 32];
        getrandom::fill(&mut seed).expect("ephemeral key generation failed");
        if let Ok(key) = p256::ecdsa::SigningKey::from_slice(&seed) {
            let public = key.verifying_key().to_encoded_point(false);
            return BytesN::from_array(e, public.as_bytes().try_into().unwrap());
        }
    }
}

struct Host<'a> {
    e: &'a Env,
    wallet: Address,
    merchant: Address,
    token: StellarAssetClient<'a>,
    agent: SigningKey,
}

impl<'a> Host<'a> {
    fn new(e: &'a Env, commitment: BytesN<32>, owner: BytesN<65>) -> Self {
        e.ledger().set_sequence_number(1000);
        e.ledger().set_timestamp(START);
        e.ledger()
            .set_network_id(e.crypto().sha256(&Bytes::from_slice(e, NETWORK)).to_array());
        let token = e.register_stellar_asset_contract_v2(id(e, 6)).address();
        assert_eq!(token, Address::from_str(e, TOKEN));
        let verifier = e.register_at(&id(e, 1), wasm("mldsa_verifier.wasm").as_slice(), ());
        let merchant = id(e, 5);
        let agent = ephemeral();
        let public = |key: &SigningKey| BytesN::from_array(e, key.verifying_key().as_bytes());
        let config = GuardedConfig {
            verifier,
            commitment,
            token: token.clone(),
            merchant: merchant.clone(),
            agent: public(&agent),
            owner,
            guardian: public(&ephemeral()),
            agent_until: START + 3600,
            agent_limit: 10,
            everyday_limit: 100,
            // A repeated 150-unit payment must still fit the cap to isolate nonce use.
            daily_limit: 300,
        };
        let wallet = e.register_at(&id(e, 4), wasm("noha_guarded.wasm").as_slice(), (config,));
        let token = StellarAssetClient::new(e, &token);
        // Only the isolated issuer is mocked for fixture funding.
        token.mock_all_auths().mint(&wallet, &500);
        e.set_auths(&[]);
        Self {
            e,
            wallet,
            merchant,
            token,
            agent,
        }
    }

    fn entry(
        &self,
        rule: u32,
        nonce: i64,
        purchase: Option<(&Address, i128)>,
        neural: Option<Bytes>,
    ) -> xdr::SorobanAuthorizationEntry {
        self.signed_entry(rule, nonce, purchase, neural, None)
    }

    fn signed_entry(
        &self,
        rule: u32,
        nonce: i64,
        purchase: Option<(&Address, i128)>,
        neural: Option<Bytes>,
        owner: Option<Bytes>,
    ) -> xdr::SorobanAuthorizationEntry {
        let e = self.e;
        let (target, name, args): (&Address, &str, Vec<Val>) = match purchase {
            None => (&self.wallet, "heartbeat", vec![e]),
            Some((to, amount)) => (
                &self.token.address,
                "transfer",
                (&self.wallet, to, amount).into_val(e),
            ),
        };
        let root_invocation = xdr::SorobanAuthorizedInvocation {
            function: xdr::SorobanAuthorizedFunction::ContractFn(xdr::InvokeContractArgs {
                contract_address: target.into(),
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
        let agent = purchase.filter(|_| matches!(rule, 3 | 4)).map(|_| {
            let preimage = xdr::HashIdPreimage::SorobanAuthorizationWithAddress(
                xdr::HashIdPreimageSorobanAuthorizationWithAddress {
                    network_id: xdr::Hash(e.ledger().get().network_id),
                    address: (&self.wallet).into(),
                    nonce,
                    signature_expiration_ledger: EXPIRY,
                    invocation: root_invocation.clone(),
                },
            );
            let wire = xdr::WriteXdr::to_xdr(&preimage, xdr::Limits::none()).unwrap();
            let digest = AuthDigestPreimage {
                account: self.wallet.clone(),
                signature_payload: e.crypto().sha256(&Bytes::from_slice(e, &wire)).to_bytes(),
                context_rule_ids: vec![e, rule],
            }
            .digest(e);
            BytesN::from_array(e, &self.agent.sign(&digest.to_array()).to_bytes())
        });
        let proof: Val = Proof {
            rule,
            agent,
            neural,
            owner,
            guardian: None,
        }
        .into_val(e);
        xdr::SorobanAuthorizationEntry {
            credentials: xdr::SorobanCredentials::AddressV2(xdr::SorobanAddressCredentials {
                address: (&self.wallet).into(),
                nonce,
                signature_expiration_ledger: EXPIRY,
                signature: xdr::ScVal::try_from_val(e, &proof).unwrap(),
            }),
            root_invocation,
        }
    }

    fn pay(&self, to: &Address, amount: i128, auth: &xdr::SorobanAuthorizationEntry) -> bool {
        match self
            .token
            .set_auths(std::slice::from_ref(auth))
            .try_transfer(&self.wallet, to, &amount)
        {
            Ok(Ok(())) => true,
            Ok(Err(_)) => panic!("unexpected transfer result"),
            Err(_) => false,
        }
    }
}

fn main() {
    let mut raw = [0u8; 32 + PUBLIC + 2 * SIG];
    let mut input = std::io::stdin().lock();
    input.read_exact(&mut raw).expect("incomplete public proof");

    let (commitment, rest) = raw.split_at(32);
    let (public, signatures) = rest.split_at(PUBLIC);
    let (heartbeat, payment) = signatures.split_at(SIG);
    let e = Env::new_with_config(EnvTestConfig {
        capture_snapshot_at_drop: false,
    });
    let public_key = Bytes::from_slice(&e, public);
    let expected = BytesN::from_array(&e, commitment.try_into().unwrap());
    assert_eq!(e.crypto().sha256(&public_key).to_bytes(), expected);
    let data = |sig: &[u8]| {
        SignatureData {
            public_key: public_key.clone(),
            signature: Bytes::from_slice(&e, sig),
        }
        .to_xdr(&e)
    };
    let options: std::vec::Vec<_> = std::env::args().skip(1).collect();
    if options == ["--wallet"] {
        wallet::check(&e, expected, data(heartbeat), data(payment), &mut input);
        return;
    }
    let browser = if options == ["--passkey"] {
        Some(browser::Assertion::read(&e, &mut input))
    } else {
        assert!(options.is_empty(), "Unexpected mode");
        None
    };
    assert_eq!(input.read(&mut [0]).unwrap(), 0);
    let owner = browser
        .as_ref()
        .map(|a| a.key.clone())
        .unwrap_or_else(|| ephemeral_owner(&e));
    let host = Host::new(&e, expected, owner);
    let account = NohaGuardedClient::new(&e, &host.wallet);
    let merchant = &host.merchant;
    assert_eq!(host.token.balance(&host.wallet), 500);
    assert_eq!(host.token.balance(merchant), 0);
    println!("fund 500");
    if let Some(assertion) = browser {
        assertion.check(&host, data(heartbeat), data(payment));
        return;
    }
    let ordinary = host.entry(3, 91, Some((merchant, 5)), None);
    assert!(host.pay(merchant, 5, &ordinary));
    assert_eq!(host.token.balance(&host.wallet), 495);
    assert_eq!(host.token.balance(merchant), 5);
    println!("agent 5 495");

    let other = id(&e, 7);
    let off_list = host.entry(3, 92, Some((&other, 1)), None);
    assert!(!host.pay(&other, 1, &off_list));
    assert_eq!(host.token.balance(&other), 0);
    println!("wrong_merchant denied");
    let over = host.entry(3, 93, Some((merchant, 15)), None);
    assert!(!host.pay(merchant, 15, &over));
    let escalated = host.entry(4, 102, Some((merchant, 15)), Some(data(payment)));
    assert!(!host.pay(merchant, 15, &escalated)); // Missing presence, despite both signatures.
    assert_eq!(account.state().spent, 5);
    println!("over_budget denied");

    let pulse = host.entry(0, 101, None, Some(data(heartbeat)));
    account.set_auths(&[pulse]).heartbeat();
    assert_eq!(account.state().heartbeat, Some(START));
    println!("heartbeat verified");

    let unsigned = host.entry(4, 102, Some((merchant, 15)), None);
    assert!(!host.pay(merchant, 15, &unsigned));
    assert!(host.pay(merchant, 15, &escalated));
    assert_eq!(host.token.balance(&host.wallet), 480);
    assert_eq!(host.token.balance(merchant), 20);
    println!("escalation 15 480");
    assert!(!host.pay(merchant, 15, &escalated));
    assert_eq!(host.token.balance(&host.wallet), 480);
    assert_eq!(host.token.balance(merchant), 20);
    println!("replay denied");
    assert_eq!(account.state().spent, 20);
    assert_eq!(account.state().agent_spent, 20);
    println!("totals 20 20");
    println!("verified");
}

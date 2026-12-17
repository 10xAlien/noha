//! Host-side, bounded transport for a disposable browser assertion.
use super::Host;
use noha_guarded::NohaGuardedClient;
use soroban_sdk::{xdr::ToXdr, Bytes, BytesN, Env};
use std::io::Read;
use stellar_accounts::verifiers::webauthn::{WebAuthnSigData, CLIENT_DATA_MAX_LEN};

pub(super) struct Assertion {
    pub key: BytesN<65>,
    pub(super) nonce: i64,
    pub(super) proof: Bytes,
}

fn read_exact<const N: usize>(input: &mut impl Read) -> [u8; N] {
    let mut bytes = [0; N];
    input.read_exact(&mut bytes).expect("truncated assertion");
    bytes
}

impl Assertion {
    pub fn read(e: &Env, input: &mut impl Read) -> Self {
        let nonce = i64::from_be_bytes(read_exact(input));
        assert!(nonce > 102);
        let key = BytesN::from_array(e, &read_exact(input));
        let signature = BytesN::from_array(e, &read_exact(input));
        let authenticator_data = Bytes::from_array(e, &read_exact::<37>(input));
        let len = u16::from_be_bytes(read_exact(input)) as usize;
        assert!((1..=CLIENT_DATA_MAX_LEN).contains(&len));
        let mut buffer = [0; CLIENT_DATA_MAX_LEN];
        input.read_exact(&mut buffer[..len]).unwrap();
        let client_data = Bytes::from_slice(e, &buffer[..len]);
        let proof = WebAuthnSigData {
            signature,
            authenticator_data,
            client_data,
        }
        .to_xdr(e);
        Self { key, nonce, proof }
    }

    pub fn check(self, host: &Host, heartbeat: Bytes, payment: Bytes) {
        let account = NohaGuardedClient::new(host.e, &host.wallet);
        let pulse = host.entry(0, 101, None, Some(heartbeat));
        account.set_auths(&[pulse]).heartbeat();
        println!("heartbeat verified");
        let pay = |neural, owner| {
            let entry =
                host.signed_entry(2, self.nonce, Some((&host.merchant, 150)), neural, owner);
            host.pay(&host.merchant, 150, &entry)
        };
        assert!(!pay(Some(payment.clone()), None));
        assert!(!pay(None, Some(self.proof.clone())));
        assert_eq!(host.token.balance(&host.wallet), 500);
        assert_eq!(account.state().spent, 0);
        println!("single_factor denied");
        assert!(pay(Some(payment.clone()), Some(self.proof.clone())));
        assert_eq!(host.token.balance(&host.wallet), 350);
        assert_eq!(host.token.balance(&host.merchant), 150);
        assert_eq!(account.state().spent, 150);
        assert!(account.config().daily_limit >= 300);
        assert!(!pay(Some(payment), Some(self.proof)));
        assert_eq!(host.token.balance(&host.wallet), 350);
        assert_eq!(host.token.balance(&host.merchant), 150);
        assert_eq!(account.state().spent, 150);
        assert_eq!(account.state().agent_spent, 0);
        println!("passkey 150 350");
        println!("replay denied");
        println!("verified");
    }
}

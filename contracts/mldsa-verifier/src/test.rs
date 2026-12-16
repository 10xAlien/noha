extern crate std;

use super::*;
use ed25519_dalek::{Signer as _, SigningKey};
use soroban_sdk::{bytesn, vec, xdr::ToXdr, Address, IntoVal};
use stellar_accounts::{smart_account::AuthDigestPreimage, verifiers::VerifierClient};

const SMALL: &[u8; 32 + 1312 + 2420] = include_bytes!("../../../services/neuro/tests/mldsa44.bin");
const OTHER_DOMAIN: &[u8; 32 + 1312 + 2420] =
    include_bytes!("../../../services/neuro/tests/mldsa44-v2.bin");
const LARGE: &[u8; 32 + 1952 + 3309] = include_bytes!("../../../services/neuro/tests/mldsa65.bin");

fn fixture(e: &Env, bytes: &[u8], pk_len: usize) -> (Bytes, BytesN<32>, SignatureData) {
    let data = SignatureData {
        public_key: Bytes::from_slice(e, &bytes[32..32 + pk_len]),
        signature: Bytes::from_slice(e, &bytes[32 + pk_len..]),
    };
    let key = e.crypto().sha256(&data.public_key).to_bytes();
    (Bytes::from_slice(e, &bytes[..32]), key, data)
}

#[test]
fn python_signatures_verify_through_openzeppelin_client() {
    let e = Env::default();
    let contract = e.register(MlDsaVerifier, ());
    let client = VerifierClient::new(&e, &contract);
    for (raw, key_size, xdr_size) in [
        (SMALL.as_slice(), 1312, 3800),
        (LARGE.as_slice(), 1952, 5332),
    ] {
        let (digest, key, data) = fixture(&e, raw, key_size);
        let encoded = data.to_xdr(&e);
        assert_eq!(encoded.len(), xdr_size);
        assert!(client.verify(&digest, &key.into_val(&e), &encoded.into_val(&e)));
    }
}

#[test]
fn altered_digest_signature_and_context_trap_in_host() {
    let e = Env::default();
    let client = MlDsaVerifierClient::new(&e, &e.register(MlDsaVerifier, ()));
    let (digest, key, data) = fixture(&e, SMALL, 1312);
    let (other_digest, other_key, other) = fixture(&e, OTHER_DOMAIN, 1312);
    assert_eq!(digest, other_digest);
    assert_eq!(key, other_key);
    assert!(client.try_verify(&digest, &key, &other.to_xdr(&e)).is_err());
    let mut altered = digest.clone();
    altered.set(0, digest.get(0).unwrap() ^ 1);
    assert!(client
        .try_verify(&altered, &key, &data.clone().to_xdr(&e))
        .is_err());
    let mut changed = data;
    changed
        .signature
        .set(0, changed.signature.get(0).unwrap() ^ 1);
    assert!(client
        .try_verify(&digest, &key, &changed.to_xdr(&e))
        .is_err());
}

#[test]
fn reject_wrong_commitment_lengths_and_mixed_levels() {
    let e = Env::default();
    let client = MlDsaVerifierClient::new(&e, &e.register(MlDsaVerifier, ()));
    let (digest, key, mut data) = fixture(&e, SMALL, 1312);
    let (_, other_key, large) = fixture(&e, LARGE, 1952);
    let encoded = data.clone().to_xdr(&e);
    assert!(!client.verify(&digest, &other_key, &encoded));
    assert!(!client.verify(&digest.slice(..31), &key, &encoded));
    assert!(!client.verify(&digest, &key, &digest.clone().to_xdr(&e)));
    assert!(client
        .try_verify(&digest, &key, &encoded.slice(..16))
        .is_err());
    data.signature = data.signature.slice(..2419);
    assert!(!client.verify(&digest, &key, &data.clone().to_xdr(&e)));
    data.signature = large.signature;
    assert!(!client.verify(&digest, &key, &data.clone().to_xdr(&e)));
    data.public_key = data.public_key.slice(..1311);
    let short_key = e.crypto().sha256(&data.public_key).to_bytes();
    assert!(!client.verify(&digest, &short_key, &data.to_xdr(&e)));
}

#[test]
fn canonicalization_preserves_order_and_duplicates() {
    let e = Env::default();
    let client = MlDsaVerifierClient::new(&e, &e.register(MlDsaVerifier, ()));
    let (_, a, _) = fixture(&e, SMALL, 1312);
    let (_, b, _) = fixture(&e, LARGE, 1952);
    assert_eq!(client.canonicalize_key(&a), a.to_bytes());
    let keys = vec![&e, b.clone(), a.clone(), b.clone()];
    assert_eq!(
        client.batch_canonicalize_key(&keys),
        vec![&e, b.to_bytes(), a.to_bytes(), b.to_bytes()]
    );
    assert!(client.batch_canonicalize_key(&Vec::new(&e)).is_empty());
}

#[test]
fn account_digest_vector() {
    let e = Env::default();
    let preimage = AuthDigestPreimage {
        account: Address::from_str(
            &e,
            "CAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABSC4",
        ),
        signature_payload: BytesN::from_array(&e, &core::array::from_fn(|i| i as u8)),
        context_rule_ids: vec![&e, 1, 3],
    };
    assert_eq!(
        preimage.digest(&e),
        bytesn!(
            &e,
            0xe1c1063e66da84ed66e4a5da3addd20845322c6bc662e4540691fd9f799a18d3
        )
    );
}

#[test]
fn host_accepts_nist_acvp_siggen_case_6() {
    // ACVP v1.1.0.44 group 1 case 6 has its own message and context.
    let raw: &[u8; 3970] = include_bytes!("../../../services/neuro/tests/acvp-mldsa44.bin");
    let e = Env::default();
    e.crypto().ml_dsa_44_verify(
        &Bytes::from_slice(&e, &raw[..1312]).try_into().unwrap(),
        &Bytes::from_slice(&e, &raw[1312..1313]),
        &Bytes::from_slice(&e, &raw[1550..]).try_into().unwrap(),
        &Bytes::from_slice(&e, &raw[1313..1550]),
    );
}

#[test]
fn host_metering() {
    let e = Env::default();
    let (digest, _, data) = fixture(&e, SMALL, 1312);
    let pk = data.public_key.try_into().unwrap();
    let sig = data.signature.try_into().unwrap();
    let ctx = Bytes::from_slice(&e, CONTEXT);
    let mut seed = [0u8; 32];
    getrandom::fill(&mut seed).unwrap();
    let ed_key = SigningKey::from_bytes(&seed);
    let ed_pk = BytesN::from_array(&e, ed_key.verifying_key().as_bytes());
    let ed_sig = BytesN::from_array(&e, &ed_key.sign(&SMALL[..32]).to_bytes());

    let mut budget = e.cost_estimate().budget();
    budget.reset_default();
    e.crypto().ml_dsa_44_verify(&pk, &digest, &sig, &ctx);
    let ml = budget.cpu_instruction_cost();
    budget.reset_default();
    e.crypto().ed25519_verify(&ed_pk, &digest, &ed_sig);
    let ed = budget.cpu_instruction_cost();
    assert!(ml > 0 && ed > 0);
    std::println!("Local Soroban host CPU instructions: ML-DSA-44={ml}, Ed25519={ed}");
}

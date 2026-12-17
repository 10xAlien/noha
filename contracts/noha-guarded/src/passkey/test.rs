//! Disposable software authenticator. Uses independent encoders, SHA-256 and P-256.
extern crate std;

use super::*;
use base64::{engine::general_purpose::URL_SAFE_NO_PAD, Engine as _};
use p256::ecdsa::{signature::Signer as _, Signature, SigningKey};
use sha2::{Digest as _, Sha256};
use soroban_sdk::{
    contract, contractimpl,
    testutils::{Address as _, EnvTestConfig},
    Address,
};
use std::{format, string::String};
use stellar_accounts::smart_account::AuthDigestPreimage;

pub(crate) fn public(e: &Env, owner: &SigningKey) -> BytesN<65> {
    let point = owner.verifying_key().to_encoded_point(false);
    BytesN::from_array(e, point.as_bytes().try_into().unwrap())
}

fn authenticator(rp: &[u8], flags: u8) -> [u8; 37] {
    let mut auth = [0u8; 37];
    auth[..32].copy_from_slice(&Sha256::digest(rp));
    auth[32] = flags;
    auth[36] = 1;
    auth
}

fn client(digest: &[u8; 32]) -> String {
    format!(
        r#"{{"type":"webauthn.get","challenge":"{}","origin":"http://localhost:3000","crossOrigin":false}}"#,
        URL_SAFE_NO_PAD.encode(digest)
    )
}

fn assertion(e: &Env, key: &SigningKey, auth: &[u8], json: &str) -> WebAuthnSigData {
    let mut message = auth.to_vec();
    message.extend_from_slice(&Sha256::digest(json.as_bytes()));
    let sig: Signature = key.sign(&message);
    let normalized = sig.normalize_s().unwrap_or(sig);
    WebAuthnSigData {
        signature: BytesN::from_array(e, &normalized.to_bytes().into()),
        authenticator_data: Bytes::from_slice(e, auth),
        client_data: Bytes::from_slice(e, json.as_bytes()),
    }
}

pub(crate) fn sign(e: &Env, owner: &SigningKey, digest: &[u8; 32]) -> Bytes {
    assertion(e, owner, &authenticator(b"localhost", 5), &client(digest)).to_xdr(e)
}

fn key() -> SigningKey {
    loop {
        let mut seed = [0; 32];
        getrandom::fill(&mut seed).unwrap();
        if let Ok(key) = SigningKey::from_slice(&seed) {
            return key;
        }
    }
}

fn env() -> Env {
    Env::new_with_config(EnvTestConfig {
        capture_snapshot_at_drop: false,
    })
}

#[test]
fn accepts_only_the_supported_rp_and_flag_combinations() {
    let e = env();
    let owner = key();
    let public = public(&e, &owner);
    let raw = [0xfa; 32];
    let digest = Bytes::from_array(&e, &raw);
    let json = client(&raw);
    let accepts = |auth: &[u8]| {
        let encoded = assertion(&e, &owner, auth, &json).to_xdr(&e);
        verify(&e, &public, &digest, &encoded)
    };
    for flags in [0x05, 0x0d, 0x1d] {
        assert!(accepts(&authenticator(b"localhost", flags)));
    }
    for flags in [0, 1, 4, 7, 0x15, 0x25, 0x45, 0x85] {
        assert!(!accepts(&authenticator(b"localhost", flags)));
    }
    assert!(!accepts(&authenticator(b"localhost:3000", 5)));
    assert!(!accepts(&authenticator(b"127.0.0.1", 5)));
    let mut auth = authenticator(b"localhost", 5).to_vec();
    assert!(!accepts(&auth[..36]));
    auth.push(0);
    assert!(!accepts(&auth));
}

#[test]
fn enforces_origin_ceremony_cross_origin_and_unique_unescaped_members() {
    let e = env();
    let owner = key();
    let public = public(&e, &owner);
    let raw = [0xff; 32];
    let digest = Bytes::from_array(&e, &raw);
    let json = client(&raw);
    let auth = authenticator(b"localhost", 5);
    let accepts = |data: &str| {
        let encoded = assertion(&e, &owner, &auth, data).to_xdr(&e);
        verify(&e, &public, &digest, &encoded)
    };
    assert!(accepts(
        &json.replace('}', r#","other_keys_can_be_added_here":"example"}"#)
    ));
    let reordered = format!(
        r#"{{"crossOrigin":false, "origin":"http://localhost:3000","challenge":"{}","type":"webauthn.get"}}"#,
        URL_SAFE_NO_PAD.encode(raw)
    );
    assert!(accepts(&reordered));
    let exact_limit = format!("{json}{}", " ".repeat(CLIENT_DATA_MAX_LEN - json.len()));
    assert!(accepts(&exact_limit));
    for wrong in [
        json.replace("webauthn.get", "webauthn.create"),
        json.replace("localhost", "localhost.example"),
        json.replace("3000", "3001"),
        json.replace("http://", "https://"),
        json.replace(r#"","origin""#, r#"=","origin""#),
        json.replace("false", "true"),
        json.replace("false", r#""false""#),
        json.replace(r#","crossOrigin":false"#, ""),
        json.replace('}', r#","topOrigin":"http://localhost:3000"}"#),
        json.replace('}', r#","origin":"http://localhost:3000"}"#),
        json.replace('}', r#","challenge":"ignored"}"#),
        json.replace('}', r#","crossOrigin":false}"#),
        json.replace('}', r#","\u006frigin":"ignored"}"#),
        json.replace('}', r#","unknown":true}"#),
        json.replace('}', ",}"),
        format!("{json} {{}}"),
        format!("{exact_limit} "),
    ] {
        assert!(!accepts(&wrong));
    }
}

#[test]
fn challenge_is_exactly_32_bytes() {
    let e = env();
    let owner = key();
    let public = public(&e, &owner);
    let raw = [0xfe; 32];
    let encoded = sign(&e, &owner, &raw);
    let digest = Bytes::from_array(&e, &raw);
    assert!(verify(&e, &public, &digest, &encoded));
    for wrong in [[0xfe; 31].as_slice(), &[0xfd; 32], &[0xfe; 33]] {
        assert!(!verify(
            &e,
            &public,
            &Bytes::from_slice(&e, wrong),
            &encoded
        ));
    }
    assert!(!verify(
        &e,
        &public,
        &digest,
        &Bytes::from_array(&e, &[0; 64])
    ));
    assert!(!verify(
        &e,
        &BytesN::from_array(&e, &[0; 65]),
        &digest,
        &encoded
    ));
}

#[test]
fn another_account_rule_or_host_payload_invalidates_the_challenge() {
    let e = env();
    let owner = key();
    let public = public(&e, &owner);
    let account = Address::generate(&e);
    let digest = |address: &Address, rule: u32, payload: u8| {
        AuthDigestPreimage {
            account: address.clone(),
            context_rule_ids: soroban_sdk::vec![&e, rule],
            signature_payload: BytesN::from_array(&e, &[payload; 32]),
        }
        .digest(&e)
    };
    let expected = digest(&account, 2, 7);
    let encoded = sign(&e, &owner, &expected.to_array());
    assert!(verify(&e, &public, &expected.into(), &encoded));
    for different in [
        digest(&Address::generate(&e), 2, 7),
        digest(&account, 5, 7),
        digest(&account, 2, 8),
    ] {
        assert!(!verify(&e, &public, &different.into(), &encoded));
    }
}

// Receive expected host errors at a contract boundary, never as successful assertions.
#[contract]
struct Boundary;

#[contractimpl]
impl Boundary {
    pub fn check(e: &Env, owner: BytesN<65>, digest: Bytes, encoded: Bytes) -> bool {
        verify(e, &owner, &digest, &encoded)
    }
}

#[test]
fn host_rejects_wrong_key_high_s_modified_signature_and_malformed_xdr() {
    let e = env();
    let contract = BoundaryClient::new(&e, &e.register(Boundary, ()));
    let owner = key();
    let public_key = public(&e, &owner);
    let raw = [0x4a; 32];
    let digest = Bytes::from_array(&e, &raw);
    let data = assertion(&e, &owner, &authenticator(b"localhost", 5), &client(&raw));
    let encoded = data.clone().to_xdr(&e);
    assert!(contract.check(&public_key, &digest, &encoded));
    let denied = |key: &BytesN<65>, value: &Bytes| {
        assert!(!matches!(
            contract.try_check(key, &digest, value),
            Ok(Ok(true))
        ));
    };
    denied(&public(&e, &key()), &encoded);
    let sig = Signature::from_slice(&data.signature.to_array()).unwrap();
    let (r, s) = sig.split_scalars();
    let high = Signature::from_scalars(r.to_bytes(), (-s).to_bytes()).unwrap();
    assert_eq!(high.normalize_s(), Some(sig));
    let mut changed = data.clone();
    changed.signature = BytesN::from_array(&e, &high.to_bytes().into());
    denied(&public_key, &changed.to_xdr(&e));
    let mut changed = data.clone();
    changed.signature = BytesN::from_array(&e, &[0; 64]);
    denied(&public_key, &changed.to_xdr(&e));
    let mut changed = data;
    changed.authenticator_data.set(36, 2);
    denied(&public_key, &changed.to_xdr(&e));
    denied(&public_key, &Bytes::from_array(&e, &[0; 300]));
}

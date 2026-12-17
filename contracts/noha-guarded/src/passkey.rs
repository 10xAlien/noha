//! Local V2 assertion policy on top of the pinned OpenZeppelin ES256 verifier.
use soroban_sdk::{
    xdr::{FromXdr, ToXdr},
    Bytes, BytesN, Env,
};
use stellar_accounts::verifiers::{
    utils::base64_url_encode,
    webauthn::{self, WebAuthnSigData, CLIENT_DATA_MAX_LEN},
};

const RP_ID: &[u8] = b"localhost";
const ORIGIN: &str = "http://localhost:3000";
// ScVal map, three symbol keys and the padded data fields, excluding client JSON.
const ENVELOPE: u32 = 208;

#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct ClientData<'a> {
    #[serde(rename = "type")]
    ceremony: &'a str,
    challenge: &'a str,
    origin: &'a str,
    #[serde(rename = "crossOrigin")]
    cross_origin: bool,
    // Chromium occasionally adds this string to discourage brittle byte templates.
    #[serde(default, rename = "other_keys_can_be_added_here")]
    _extra: &'a str,
}

fn matches_client(data: &Bytes, digest: &Bytes) -> bool {
    if data.len() > CLIENT_DATA_MAX_LEN as u32 {
        return false;
    }
    let buffer = data.to_buffer::<CLIENT_DATA_MAX_LEN>();
    let json = buffer.as_slice();
    // This local profile accepts direct, unescaped strings. serde-json-core returns
    // escaped strings verbatim, which could otherwise hide alternate spellings.
    if json.iter().any(|b| b.is_ascii_control() || *b == b'\\') {
        return false;
    }
    let Ok((client, consumed)) = serde_json_core::from_slice::<ClientData>(json) else {
        return false;
    };
    let mut challenge = [0; 43];
    base64_url_encode(&mut challenge, digest.to_buffer::<32>().as_slice());
    consumed == json.len()
        && client.ceremony == "webauthn.get"
        && client.origin == ORIGIN
        && !client.cross_origin
        && client.challenge.as_bytes() == challenge
}

/// The caller supplies the account-bound and rule-bound digest. Soroban enforces
/// nonce use and expiry. Invalid XDR or ES256 signatures may abort in the host.
pub fn verify(e: &Env, owner: &BytesN<65>, digest: &Bytes, encoded: &Bytes) -> bool {
    if owner.get(0) != Some(4)
        || digest.len() != 32
        || !(ENVELOPE..=ENVELOPE + CLIENT_DATA_MAX_LEN as u32).contains(&encoded.len())
    {
        return false;
    }
    let Ok(assertion) = WebAuthnSigData::from_xdr(e, encoded) else {
        return false;
    };
    let auth = &assertion.authenticator_data;
    // Exactly rpIdHash, flags and signCount. No extensions or attested data.
    if auth.len() != 37
        || !matches!(auth.get(32), Some(0x05 | 0x0d | 0x1d))
        || auth.slice(0..32)
            != Bytes::from_array(
                e,
                &e.crypto().sha256(&Bytes::from_slice(e, RP_ID)).to_array(),
            )
        || !matches_client(&assertion.client_data, digest)
        || assertion.clone().to_xdr(e) != *encoded
    {
        return false;
    }
    webauthn::verify(e, digest, owner, &assertion)
}

#[cfg(test)]
mod test;
#[cfg(test)]
pub(crate) use test::{public, sign};

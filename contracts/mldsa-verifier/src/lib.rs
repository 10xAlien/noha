#![no_std]

use soroban_sdk::{contract, contractimpl, contracttype, xdr::FromXdr, Bytes, BytesN, Env, Vec};
use stellar_accounts::verifiers::Verifier;

const CONTEXT: &[u8] = b"noha:auth:v1";

/// The account forwards an opaque byte string containing this XDR-encoded map.
#[contracttype]
#[derive(Clone)]
pub struct SignatureData {
    pub public_key: Bytes,
    pub signature: Bytes,
}

/// Immutable external verifier. A signer registers the SHA-256 of a raw key.
#[contract]
pub struct MlDsaVerifier;

#[contractimpl]
impl Verifier for MlDsaVerifier {
    type KeyData = BytesN<32>;
    type SigData = Bytes;

    /// OpenZeppelin signs the account-bound digest as a pure ML-DSA message.
    /// Invalid signatures trap in the host. A false return also denies auth.
    fn verify(e: &Env, hash: Bytes, key_data: Self::KeyData, sig_data: Self::SigData) -> bool {
        if hash.len() != 32 {
            return false;
        }
        let Ok(SignatureData {
            public_key,
            signature,
        }) = SignatureData::from_xdr(e, &sig_data)
        else {
            return false;
        };
        if e.crypto().sha256(&public_key).to_bytes() != key_data {
            return false;
        }
        let context = Bytes::from_slice(e, CONTEXT);
        // Paired length checks make the fixed-size conversions infallible.
        match (public_key.len(), signature.len()) {
            (1312, 2420) => e.crypto().ml_dsa_44_verify(
                &public_key.try_into().unwrap(),
                &hash,
                &signature.try_into().unwrap(),
                &context,
            ),
            (1952, 3309) => e.crypto().ml_dsa_65_verify(
                &public_key.try_into().unwrap(),
                &hash,
                &signature.try_into().unwrap(),
                &context,
            ),
            _ => return false,
        }
        true
    }

    /// The fixed-length commitment already uniquely identifies the signing key.
    fn canonicalize_key(_e: &Env, key_data: Self::KeyData) -> Bytes {
        key_data.into()
    }

    /// Preserve input order and duplicates for the account's uniqueness check.
    fn batch_canonicalize_key(e: &Env, key_data: Vec<Self::KeyData>) -> Vec<Bytes> {
        let mut keys = Vec::new(e);
        for key in key_data {
            keys.push_back(Self::canonicalize_key(e, key));
        }
        keys
    }
}

#[cfg(test)]
mod test;

#![no_std]

use soroban_sdk::{
    contract, contractimpl, contracttype, symbol_short, xdr::ToXdr, Address, BytesN,
    ContractExecutable, Env,
};

/// The factory pins one immutable account release and its rule dependencies.
#[contracttype]
#[derive(Clone)]
pub struct Template {
    pub account_hash: BytesN<32>,
    pub verifier: Address,
    pub presence: Address,
    pub spending: Address,
    pub token: Address,
}

// Mirror the constructor XDR without linking the account's public entry points.
#[contracttype]
struct AccountConfig {
    verifier: Address,
    commitment: BytesN<32>,
    presence: Address,
    spending: Address,
    token: Address,
    limit: i128,
    period_ledgers: u32,
}

#[contract]
pub struct NohaFactory;

fn derived_salt(e: &Env, salt: &BytesN<32>, commitment: &BytesN<32>) -> BytesN<32> {
    // A third party using the same salt and a different signer gets a different wallet.
    e.crypto().sha256(&(salt, commitment).to_xdr(e)).to_bytes()
}

#[contractimpl]
impl NohaFactory {
    pub fn __constructor(e: &Env, template: Template) {
        e.storage()
            .instance()
            .set(&symbol_short!("template"), &template);
    }

    pub fn template(e: &Env) -> Template {
        e.storage()
            .instance()
            .get(&symbol_short!("template"))
            .unwrap()
    }

    pub fn predict(e: &Env, salt: BytesN<32>, commitment: BytesN<32>) -> Address {
        e.deployer()
            .with_current_contract(derived_salt(e, &salt, &commitment))
            .deployed_address()
    }

    /// Anyone can sponsor creation. Only the committed signer can authorize the wallet.
    pub fn create(e: &Env, salt: BytesN<32>, commitment: BytesN<32>) -> Address {
        assert_ne!(commitment, BytesN::from_array(e, &[0; 32]));
        let template = Self::template(e);
        let deployer = e
            .deployer()
            .with_current_contract(derived_salt(e, &salt, &commitment));
        let config = AccountConfig {
            verifier: template.verifier,
            commitment,
            presence: template.presence,
            spending: template.spending,
            token: template.token,
            limit: 50_000_000,
            period_ledgers: 100,
        };
        deployer.deploy_contract(ContractExecutable::Wasm(template.account_hash), (config,))
    }
}

#[cfg(test)]
mod test;

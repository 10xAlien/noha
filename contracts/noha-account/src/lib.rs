#![no_std]

use soroban_sdk::{
    auth::{Context, ContractContext, CustomAccountInterface},
    contract, contractimpl, contracttype,
    crypto::Hash,
    map, symbol_short, vec, Address, BytesN, Env, Executable, IntoVal, Map, MuxedAddress, String,
    TryFromVal, Vec,
};
use stellar_accounts::{
    policies::spending_limit::SpendingLimitAccountParams,
    smart_account::{
        self, AuthDigestPreimage, AuthPayload, ContextRule, ContextRuleType, Signer,
        SmartAccountError,
    },
};

const HEARTBEAT: u32 = 0;
const EVERYDAY: u32 = 1;
const WINDOW_SECONDS: u32 = 90;

#[contracttype]
#[derive(Clone)]
pub struct AccountConfig {
    pub verifier: Address,
    pub commitment: BytesN<32>,
    pub presence: Address,
    pub spending: Address,
    pub token: Address,
    pub limit: i128,
    pub period_ledgers: u32,
}

// The policy receives a named XDR map. Keep deployable contract crates out of
// each other's Wasm binaries to avoid exporting unintended entry points.
#[contracttype]
struct PresenceInstall {
    neural: Signer,
    window_seconds: u32,
}

/// Two fixed rules. Changes require deploying a new testnet account.
#[contract]
pub struct NohaAccount;

#[contractimpl]
impl NohaAccount {
    /// Bind the account to one asset, one signer and two independent policies.
    pub fn __constructor(e: &Env, config: AccountConfig) {
        assert!(matches!(
            config.token.executable(),
            Some(Executable::StellarAsset)
        ));
        assert!(config.limit > 0 && config.period_ledgers > 0);
        assert!(
            config.presence != config.spending
                && config.verifier != config.presence
                && config.verifier != config.spending
        );

        let neural = Signer::External(config.verifier, config.commitment.into());
        let signers = vec![e, neural.clone()];
        let pulse = smart_account::add_context_rule(
            e,
            &ContextRuleType::CallContract(config.presence.clone()),
            &String::from_str(e, "presence"),
            None,
            &signers,
            &Map::new(e),
        );
        assert_eq!(pulse.id, HEARTBEAT);
        let policies = map![
            e,
            (
                config.presence,
                PresenceInstall {
                    neural,
                    window_seconds: WINDOW_SECONDS
                }
                .into_val(e)
            ),
            (
                config.spending,
                SpendingLimitAccountParams {
                    spending_limit: config.limit,
                    period_ledgers: config.period_ledgers
                }
                .into_val(e)
            )
        ];
        let transfer = smart_account::add_context_rule(
            e,
            &ContextRuleType::CallContract(config.token),
            &String::from_str(e, "everyday"),
            None,
            &signers,
            &policies,
        );
        assert_eq!(transfer.id, EVERYDAY);
    }

    /// Clients can verify the configured destinations and signers before funding.
    pub fn get_context_rule(e: &Env, context_rule_id: u32) -> ContextRule {
        smart_account::get_context_rule(e, context_rule_id)
    }

    /// Allow clients to compare their XDR encoding to OpenZeppelin's.
    pub fn auth_digest(e: &Env, preimage: AuthDigestPreimage) -> BytesN<32> {
        preimage.digest(e)
    }
}

// OpenZeppelin checks the target contract. Narrow its CallContract match to the
// method and argument shape allowed by each of the two immutable routes.
fn in_scope(e: &Env, rule: u32, call: &ContractContext) -> bool {
    let args = &call.args;
    if args.is_empty()
        || !Address::try_from_val(e, &args.get_unchecked(0))
            .is_ok_and(|sender| sender == e.current_contract_address())
    {
        return false;
    }
    match rule {
        HEARTBEAT => {
            call.fn_name == symbol_short!("heartbeat")
                && args.len() == 2
                && u32::try_from_val(e, &args.get_unchecked(1)) == Ok(EVERYDAY)
        }
        EVERYDAY => {
            call.fn_name == symbol_short!("transfer")
                && args.len() == 3
                && MuxedAddress::try_from_val(e, &args.get_unchecked(1)).is_ok()
                && i128::try_from_val(e, &args.get_unchecked(2)).is_ok_and(|amount| amount > 0)
        }
        _ => false,
    }
}

#[contractimpl]
impl CustomAccountInterface for NohaAccount {
    type Signature = AuthPayload;
    type Error = SmartAccountError;

    /// Reject mixed contexts and unsigned requests before policy dispatch.
    fn __check_auth(
        e: Env,
        signature_payload: Hash<32>,
        signatures: AuthPayload,
        auth_contexts: Vec<Context>,
    ) -> Result<(), Self::Error> {
        if signatures.signers.len() != 1 {
            return Err(SmartAccountError::UnauthorizedSigner);
        }
        if auth_contexts.len() != 1 || signatures.context_rule_ids.len() != 1 {
            return Err(SmartAccountError::ContextRuleIdsLengthMismatch);
        }
        let rule = signatures.context_rule_ids.get_unchecked(0);
        match auth_contexts.get_unchecked(0) {
            Context::Contract(call) if in_scope(&e, rule, &call) => {
                smart_account::do_check_auth(&e, &signature_payload, &signatures, &auth_contexts)
            }
            _ => Err(SmartAccountError::UnvalidatedContext),
        }
    }
}

#[cfg(test)]
mod test;

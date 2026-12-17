#![no_std]

//! Each authorization binds a single exact call and one rule.
use soroban_sdk::{
    auth::{Context, ContractContext, CustomAccountInterface},
    contract, contracterror, contractimpl, contracttype,
    crypto::Hash,
    symbol_short, vec, Address, Bytes, BytesN, Env, Executable, IntoVal, TryFromVal, Vec,
};
use stellar_accounts::{smart_account::AuthDigestPreimage, verifiers::VerifierClient};

mod passkey;

const DAY: u64 = 86_400;
const FRESH: u64 = 90;
const HEARTBEAT: u32 = 0;
const EVERYDAY: u32 = 1;
const HIGH: u32 = 2;
const AGENT: u32 = 3;
const ESCALATE: u32 = 4;
const PROPOSE: u32 = 5;
const CANCEL: u32 = 6;
const RECOVER: u32 = 7;
const REVOKE: u32 = 8;

#[contracterror]
#[derive(Copy, Clone, Debug, Eq, PartialEq, PartialOrd, Ord)]
#[repr(u32)]
pub enum Error {
    Config = 1,
    Route = 2,
    Factors = 3,
    Stale = 4,
    Limit = 5,
    Expired = 6,
    Pending = 7,
    Proposal = 8,
    TooEarly = 9,
}

#[contracttype]
#[derive(Clone)]
pub struct GuardedConfig {
    pub verifier: Address,
    pub commitment: BytesN<32>,
    pub token: Address,
    pub merchant: Address,
    pub agent: BytesN<32>,
    pub owner: BytesN<65>,
    pub guardian: BytesN<32>,
    pub agent_until: u64,
    pub agent_limit: i128,
    pub everyday_limit: i128,
    pub daily_limit: i128,
}

#[contracttype]
#[derive(Clone)]
pub struct Proof {
    pub rule: u32,
    pub neural: Option<Bytes>,
    pub agent: Option<BytesN<64>>,
    pub owner: Option<Bytes>,
    pub guardian: Option<BytesN<64>>,
}

#[contracttype]
#[derive(Clone)]
pub struct GuardState {
    pub day: u64,
    pub spent: i128,
    pub agent_spent: i128,
    pub revoked: bool,
    pub heartbeat: Option<u64>,
    pub revision: u32,
    pub pending: Option<BytesN<32>>,
    pub ready_at: u64,
}

#[contracttype]
enum Key {
    Config,
    State,
}

#[contract]
pub struct NohaGuarded;

fn save(e: &Env, state: &GuardState) {
    e.storage().instance().set(&Key::State, state);
}

#[contractimpl]
impl NohaGuarded {
    pub fn __constructor(e: &Env, config: GuardedConfig) -> Result<(), Error> {
        let zero = BytesN::from_array(e, &[0; 32]);
        let owner = config.owner.to_array();
        if !matches!(config.token.executable(), Some(Executable::StellarAsset))
            || !matches!(config.verifier.executable(), Some(Executable::Wasm(_)))
            || config.merchant == e.current_contract_address()
            || config.agent == config.guardian
            || config.agent == zero
            || owner[0] != 4
            || owner[1..].iter().all(|byte| *byte == 0)
            || config.guardian == zero
            || config.commitment == zero
            || config.agent_until <= e.ledger().timestamp()
            || config.agent_limit <= 0
            || config.agent_limit >= config.everyday_limit
            || config.everyday_limit >= config.daily_limit
        {
            return Err(Error::Config);
        }
        e.storage().instance().set(&Key::Config, &config);
        save(
            e,
            &GuardState {
                day: e.ledger().timestamp() / DAY,
                spent: 0,
                agent_spent: 0,
                revoked: false,
                heartbeat: None,
                revision: 0,
                pending: None,
                ready_at: 0,
            },
        );
        Ok(())
    }

    pub fn config(e: &Env) -> GuardedConfig {
        e.storage().instance().get(&Key::Config).unwrap()
    }

    /// Read the effective UTC bucket. Rollover never renews the agent or the heartbeat.
    pub fn state(e: &Env) -> GuardState {
        let mut state: GuardState = e.storage().instance().get(&Key::State).unwrap();
        let day = e.ledger().timestamp() / DAY;
        if day > state.day {
            state.day = day;
            state.spent = 0;
            state.agent_spent = 0;
        }
        state
    }

    pub fn auth_digest(e: &Env, preimage: AuthDigestPreimage) -> BytesN<32> {
        preimage.digest(e)
    }

    pub fn heartbeat(e: &Env) -> Result<(), Error> {
        e.current_contract_address().require_auth();
        let mut state = Self::state(e);
        if state.pending.is_some() {
            return Err(Error::Pending);
        }
        state.heartbeat = Some(e.ledger().timestamp());
        save(e, &state);
        Ok(())
    }

    /// Freeze spending immediately. A second approval is needed to rotate after one day.
    pub fn propose(e: &Env, next: BytesN<32>, revision: u32) -> Result<(), Error> {
        e.current_contract_address().require_auth();
        let mut state = Self::state(e);
        if state.pending.is_some()
            || state.revision != revision
            || next == Self::config(e).commitment
            || next == BytesN::from_array(e, &[0; 32])
        {
            return Err(Error::Proposal);
        }
        state.pending = Some(next);
        state.ready_at = e
            .ledger()
            .timestamp()
            .checked_add(DAY)
            .ok_or(Error::Proposal)?;
        state.heartbeat = None;
        save(e, &state);
        Ok(())
    }

    pub fn cancel(e: &Env, next: BytesN<32>, revision: u32) -> Result<(), Error> {
        e.current_contract_address().require_auth();
        resolve(e, next, revision, false)
    }

    pub fn recover(e: &Env, next: BytesN<32>, revision: u32) -> Result<(), Error> {
        e.current_contract_address().require_auth();
        resolve(e, next, revision, true)
    }

    /// Permanently disable both agent paths without changing user allowances.
    pub fn revoke(e: &Env) -> Result<(), Error> {
        e.current_contract_address().require_auth();
        let mut state = Self::state(e);
        if state.revoked {
            return Err(Error::Expired);
        }
        state.revoked = true;
        save(e, &state);
        Ok(())
    }
}

fn resolve(e: &Env, next: BytesN<32>, revision: u32, rotate: bool) -> Result<(), Error> {
    let mut state = NohaGuarded::state(e);
    if state.revision != revision || state.pending.as_ref() != Some(&next) {
        return Err(Error::Proposal);
    }
    if rotate {
        if e.ledger().timestamp() < state.ready_at {
            return Err(Error::TooEarly);
        }
        let mut config = NohaGuarded::config(e);
        config.commitment = next;
        e.storage().instance().set(&Key::Config, &config);
    }
    state.pending = None;
    state.ready_at = 0;
    state.revision = state.revision.checked_add(1).ok_or(Error::Proposal)?;
    save(e, &state);
    Ok(())
}

#[derive(Clone, Copy, PartialEq, Eq)]
struct Factors {
    neural: bool,
    agent: bool,
    owner: bool,
    guardian: bool,
}

const PULSE: Factors = Factors {
    neural: true,
    agent: false,
    owner: false,
    guardian: false,
};
const ADMIN: Factors = Factors {
    neural: false,
    agent: false,
    owner: true,
    guardian: true,
};

fn self_call(e: &Env, rule: u32, call: &ContractContext) -> Result<Factors, Error> {
    let method = match rule {
        HEARTBEAT if call.args.is_empty() && call.fn_name == symbol_short!("heartbeat") => {
            return Ok(PULSE)
        }
        REVOKE if call.args.is_empty() && call.fn_name == symbol_short!("revoke") => {
            return Ok(ADMIN)
        }
        PROPOSE => symbol_short!("propose"),
        CANCEL => symbol_short!("cancel"),
        RECOVER => symbol_short!("recover"),
        _ => return Err(Error::Route),
    };
    if call.fn_name != method
        || call.args.len() != 2
        || BytesN::<32>::try_from_val(e, &call.args.get_unchecked(0)).is_err()
        || u32::try_from_val(e, &call.args.get_unchecked(1)).is_err()
    {
        return Err(Error::Route);
    }
    Ok(ADMIN)
}

fn transfer(
    e: &Env,
    rule: u32,
    call: &ContractContext,
    config: &GuardedConfig,
    state: &mut GuardState,
) -> Result<Factors, Error> {
    if call.contract != config.token
        || call.fn_name != symbol_short!("transfer")
        || call.args.len() != 3
    {
        return Err(Error::Route);
    }
    let from = Address::try_from_val(e, &call.args.get_unchecked(0)).map_err(|_| Error::Route)?;
    let to = Address::try_from_val(e, &call.args.get_unchecked(1)).map_err(|_| Error::Route)?;
    let amount = i128::try_from_val(e, &call.args.get_unchecked(2)).map_err(|_| Error::Route)?;
    if from != e.current_contract_address() || to == from || amount <= 0 {
        return Err(Error::Route);
    }
    if state.pending.is_some() {
        return Err(Error::Pending);
    }

    let now = e.ledger().timestamp();
    state.spent = state.spent.checked_add(amount).ok_or(Error::Limit)?;
    if state.spent > config.daily_limit {
        return Err(Error::Limit);
    }
    let high = state.spent > config.everyday_limit;
    let delegated = matches!(rule, AGENT | ESCALATE);
    if delegated {
        if to != config.merchant {
            return Err(Error::Route);
        }
        if state.revoked || now >= config.agent_until {
            return Err(Error::Expired);
        }
        state.agent_spent = state.agent_spent.checked_add(amount).ok_or(Error::Limit)?;
    }
    let expected = if delegated {
        if state.agent_spent > config.agent_limit || high {
            ESCALATE
        } else {
            AGENT
        }
    } else if high {
        HIGH
    } else {
        EVERYDAY
    };
    if rule != expected {
        return Err(Error::Route);
    }
    let neural = rule != AGENT;
    if neural
        && !state
            .heartbeat
            .and_then(|last| now.checked_sub(last))
            .is_some_and(|age| age <= FRESH)
    {
        return Err(Error::Stale);
    }
    Ok(Factors {
        neural,
        agent: delegated,
        owner: high,
        guardian: false,
    })
}

fn verify(
    e: &Env,
    config: &GuardedConfig,
    digest: Bytes,
    proof: Proof,
    required: Factors,
) -> Result<(), Error> {
    let supplied = Factors {
        neural: proof.neural.is_some(),
        agent: proof.agent.is_some(),
        owner: proof.owner.is_some(),
        guardian: proof.guardian.is_some(),
    };
    if supplied != required {
        return Err(Error::Factors);
    }
    for (key, signature) in [
        (&config.agent, proof.agent),
        (&config.guardian, proof.guardian),
    ] {
        if let Some(signature) = signature {
            e.crypto().ed25519_verify(key, &digest, &signature);
        }
    }
    if let Some(assertion) = proof.owner {
        if !passkey::verify(e, &config.owner, &digest, &assertion) {
            return Err(Error::Factors);
        }
    }
    if let Some(neural) = proof.neural {
        if !VerifierClient::new(e, &config.verifier).verify(
            &digest,
            &config.commitment.clone().into_val(e),
            &neural.into_val(e),
        ) {
            return Err(Error::Factors);
        }
    }
    Ok(())
}

#[contractimpl]
impl CustomAccountInterface for NohaGuarded {
    type Signature = Proof;
    type Error = Error;

    fn __check_auth(
        e: Env,
        signature_payload: Hash<32>,
        signatures: Proof,
        auth_contexts: Vec<Context>,
    ) -> Result<(), Error> {
        if auth_contexts.len() != 1 {
            return Err(Error::Route);
        }
        let Context::Contract(call) = auth_contexts.get_unchecked(0) else {
            return Err(Error::Route);
        };
        let config = Self::config(&e);
        let account = e.current_contract_address();
        let rule = signatures.rule;
        let mut state = Self::state(&e);
        let is_self = call.contract == account;
        let required = if is_self {
            self_call(&e, rule, &call)?
        } else {
            transfer(&e, rule, &call, &config, &mut state)?
        };
        let digest = AuthDigestPreimage {
            account,
            signature_payload: signature_payload.to_bytes(),
            context_rule_ids: vec![&e, rule],
        }
        .digest(&e);
        verify(&e, &config, digest.into(), signatures, required)?;
        if !is_self {
            save(&e, &state);
        }
        Ok(())
    }
}

#[cfg(test)]
mod test;

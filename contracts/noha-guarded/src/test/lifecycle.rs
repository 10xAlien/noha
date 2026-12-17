//! Run a complete account lifecycle against both compiled contracts.
//! All keys are disposable software factors. Only fixture issuance is mocked.
use super::*;
use std::{
    fs::{create_dir_all, File},
    io::Write,
    path::Path,
    time::{SystemTime, UNIX_EPOCH},
};

fn revoke(w: &Wallet, roles: u8, nonce: i64) -> bool {
    let auth = w.entry(
        &w.account.address,
        "revoke",
        vec![w.e],
        REVOKE,
        roles,
        nonce,
    );
    w.account.set_auths(&[auth]).try_revoke().is_ok()
}

struct Journal {
    file: File,
    nonce: i64,
}

impl Journal {
    fn start() -> Self {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../.cache/guarded");
        create_dir_all(&root).unwrap();
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let path = root.join(std::format!("lifecycle-{stamp}.md"));
        let mut file = File::create_new(&path).unwrap();
        std::println!("Local drill journal {}", path.display());
        writeln!(file, "# Guarded V2 lifecycle\n\nIsolated Wasm ledger, simulated seconds, disposable software factors and test asset units. The final completion line confirms all checks.\n").unwrap();
        writeln!(file, "| Nonce | Age (s) | Call | Result | Balance | Merchant | Recipient | Daily | Agent | Revision | Frozen | Revoked |").unwrap();
        writeln!(
            file,
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"
        )
        .unwrap();
        Self { file, nonce: 0 }
    }

    fn observe(&mut self, w: &Wallet, call: &str, accepted: bool) {
        let state = w.account.state();
        let balance = w.asset.balance(&w.account.address);
        let merchant = w.asset.balance(&w.merchant);
        let recipient = w.asset.balance(&w.recipient);
        let age = w.e.ledger().timestamp() - START;
        let result = if accepted { "Accepted" } else { "Denied" };
        writeln!(self.file,
            "| {} | {age} | {call} | {result} | {balance} | {merchant} | {recipient} | {} | {} | {} | {} | {} |",
            self.nonce, state.spent, state.agent_spent, state.revision, state.pending.is_some(), state.revoked,
        ).unwrap();
        assert_eq!(balance + merchant + recipient, 500);
        assert!(state.agent_spent <= state.spent && state.spent <= 200);
        if state.pending.is_some() {
            assert!(state.heartbeat.is_none());
        }
    }

    fn step(&mut self, w: &Wallet, label: &str, expected: bool, call: impl FnOnce(i64) -> bool) {
        self.nonce += 1;
        let state = || {
            (
                w.account.state().to_xdr(w.e),
                w.account.config().to_xdr(w.e),
                w.asset.balance(&w.account.address),
                w.asset.balance(&w.merchant),
                w.asset.balance(&w.recipient),
            )
        };
        let before = state();
        let accepted = call(self.nonce);
        self.observe(w, label, accepted);
        assert_eq!(accepted, expected, "Unexpected result for {label}");
        if !accepted {
            assert_eq!(state(), before, "Refusal changed ledger state for {label}");
        }
    }
}

#[test]
#[ignore = "requires local Guarded V2 and verifier Wasm"]
fn guarded_wasm_lifecycle() {
    let e = Env::new_with_config(soroban_sdk::testutils::EnvTestConfig {
        capture_snapshot_at_drop: false,
    });
    e.ledger().set_network_id(
        e.crypto()
            .sha256(&Bytes::from_slice(&e, b"Noha local lifecycle v1"))
            .to_array(),
    );
    let mut log = Journal::start();
    let mut w = Wallet::register(&e, true);
    log.observe(&w, "Fixture funding 500", true);
    let original = w.account.config().commitment;
    let replacement = SigningKey::from_seed(&seed().into());
    let next = commitment(&e, &replacement);

    // Each request has a distinct nonce, including those expected to fail.
    macro_rules! step {
        ($label:literal, $expected:expr, $action:expr) => {
            log.step(&w, $label, $expected, $action)
        };
    }
    step!("Agent pays 5", true, |n| w.spend(
        &w.merchant,
        5,
        AGENT,
        BOT,
        n
    ));
    step!("Original heartbeat", true, |n| w.pulse(NEURAL, n));
    step!("Original signer pays 10", true, |n| w.spend(
        &w.recipient,
        10,
        EVERYDAY,
        NEURAL,
        n
    ));
    step!("Propose with owner only", false, |n| w
        .admin(PROPOSE, &next, 0, DEVICE, n));
    step!("Propose with guardian only", false, |n| w
        .admin(PROPOSE, &next, 0, GUARDIAN, n));
    step!("Owner and guardian freeze", true, |n| w
        .admin(PROPOSE, &next, 0, BOTH, n));
    assert_eq!(w.account.state().pending, Some(next.clone()));
    step!("Frozen signer pays 1", false, |n| w.spend(
        &w.recipient,
        1,
        EVERYDAY,
        NEURAL,
        n
    ));
    step!("Frozen agent pays 1", false, |n| w.spend(
        &w.merchant,
        1,
        AGENT,
        BOT,
        n
    ));
    step!("Frozen heartbeat", false, |n| w.pulse(NEURAL, n));
    step!("Cancel different proposal", false, |n| w
        .admin(CANCEL, &original, 0, BOTH, n));
    step!("Cancel without guardian", false, |n| w
        .admin(CANCEL, &next, 0, DEVICE, n));
    step!("Joint cancellation", true, |n| w
        .admin(CANCEL, &next, 0, BOTH, n));
    assert_eq!(w.account.state().revision, 1);
    assert_eq!(w.account.state().spent, 15);
    assert_eq!(w.account.config().commitment, original);
    step!("Stale proposal revision", false, |n| w
        .admin(PROPOSE, &next, 0, BOTH, n));
    step!("Spend 1 without renewed heartbeat", false, |n| w.spend(
        &w.recipient,
        1,
        EVERYDAY,
        NEURAL,
        n
    ));
    step!("Original heartbeat after cancellation", true, |n| w
        .pulse(NEURAL, n));
    step!("Joint replacement proposal", true, |n| w
        .admin(PROPOSE, &next, 1, BOTH, n));
    assert_eq!(w.account.state().ready_at, START + DAY);

    e.ledger().set_timestamp(START + DAY - 1);
    step!("Recover one second early", false, |n| w
        .admin(RECOVER, &next, 1, BOTH, n));
    e.ledger().set_timestamp(START + DAY);
    step!("Recover another commitment", false, |n| w
        .admin(RECOVER, &original, 1, BOTH, n));
    step!("Recover with stale revision", false, |n| w
        .admin(RECOVER, &next, 0, BOTH, n));
    step!("Recover without owner", false, |n| w
        .admin(RECOVER, &next, 1, GUARDIAN, n));
    step!("Joint recovery at one day", true, |n| w
        .admin(RECOVER, &next, 1, BOTH, n));
    assert_eq!(w.account.config().commitment, next);
    assert_eq!(w.account.state().pending, None);
    assert_eq!(w.account.state().revision, 2);
    step!("Retired signer heartbeat", false, |n| w.pulse(NEURAL, n));
    let old = core::mem::replace(&mut w.key, replacement);
    step!("New signer pays 1 before heartbeat", false, |n| w.spend(
        &w.recipient,
        1,
        EVERYDAY,
        NEURAL,
        n
    ));
    step!("New signer heartbeat", true, |n| w.pulse(NEURAL, n));
    // Same amount and active presence for both signers. Only the replacement works.
    let new = core::mem::replace(&mut w.key, old);
    step!("Retired signer pays 15", false, |n| w.spend(
        &w.recipient,
        15,
        EVERYDAY,
        NEURAL,
        n
    ));
    w.key = new;
    step!("New signer pays 15", true, |n| w.spend(
        &w.recipient,
        15,
        EVERYDAY,
        NEURAL,
        n
    ));
    step!("Revoke without owner", false, |n| revoke(&w, GUARDIAN, n));
    step!("Revoke without guardian", false, |n| revoke(&w, DEVICE, n));
    step!("Agent pays 1 before revocation", true, |n| w.spend(
        &w.merchant,
        1,
        AGENT,
        BOT,
        n
    ));
    step!("Joint agent revocation", true, |n| revoke(&w, BOTH, n));
    step!("Repeated revocation", false, |n| revoke(&w, BOTH, n));
    step!("Revoked agent pays 1", false, |n| w.spend(
        &w.merchant,
        1,
        AGENT,
        BOT,
        n
    ));
    step!("Revoked escalation for 30", false, |n| w.spend(
        &w.merchant,
        30,
        ESCALATE,
        BOT | NEURAL,
        n
    ));
    step!("New signer pays 5", true, |n| w.spend(
        &w.recipient,
        5,
        EVERYDAY,
        NEURAL,
        n
    ));

    e.ledger().set_timestamp(START + 2 * DAY);
    assert!(w.account.state().revoked && e.ledger().timestamp() < w.account.config().agent_until);
    step!("Revoked agent after rollover pays 1", false, |n| w.spend(
        &w.merchant,
        1,
        AGENT,
        BOT,
        n
    ));
    step!("New signer heartbeat after rollover", true, |n| w
        .pulse(NEURAL, n));
    step!("New signer pays 2", true, |n| w.spend(
        &w.recipient,
        2,
        EVERYDAY,
        NEURAL,
        n
    ));
    assert_eq!(w.asset.balance(&w.merchant), 6);
    assert_eq!(w.asset.balance(&w.recipient), 32);
    assert_eq!(w.asset.balance(&w.account.address), 462);
    writeln!(
        log.file,
        "\nVerified all {} signed calls and fixture funding.",
        log.nonce
    )
    .unwrap();
}

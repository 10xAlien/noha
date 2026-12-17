"""Single-user replay wallet. Only the engine can request a bound testnet signature."""

from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from secrets import choice, token_bytes, token_hex
from threading import Lock
from time import monotonic, time_ns
from typing import TYPE_CHECKING, Literal

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
from fastapi import HTTPException
from pydantic import ConfigDict, Field
from webauthn.helpers.exceptions import WebAuthnException

from ml.eval.visits import HELD_OUT

from . import protocol as p
from .allowance import (
    CAP,
    CONTACTS,
    DAY_MS,
    WINDOW_SECONDS,
    Transfer,
    add_merchant,
    allow_payment,
)
from .intent import testnet_digest
from .muse_field import DEFAULT as FIELD_DEFAULT
from .muse_field import PEOPLE as FIELD_PEOPLE
from .passkey import Assertion, Passkey, creation
from .receipt import Instruction, Receipt
from .recordings import Recordings, RecordingsError
from .vault import portable
from .vault.gate import Credential, UnlockError
from .vault.session_store import (
    ArchiveHistory,
    Checkpoint,
    SessionStore,
    SessionStoreError,
    StaleArchive,
)

if TYPE_CHECKING:
    from .replay import Summary

_GUARDED = "guarded-v2"
_PAIRED = "paired-local"

type Operation = Literal[
    "enroll",
    "unlock",
    "sign",
    "restore",
    "lock",
    "reissue",
    "deny",
    "merchant",
    "register",
    "import",
    "erase",
    "export",
    "freeze",
    "resume",
    "request",
    "revoke",
]


def now() -> int:
    return time_ns() // 1_000_000


class ImportKit(p.VaultChange):
    archive: str = Field(min_length=1, max_length=portable.LIMIT, repr=False)
    code: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)


class ClearVault(p.VaultChange):
    commitment: str = Field(pattern=r"^[a-f0-9]{64}$")
    confirm: Literal["DELETE"]


class AgentOrder(p.VaultChange):
    merchant: str = Field(min_length=1, max_length=64)
    amount: str = Field(pattern=r"^(?:[1-9]\d{0,2}|0)\.[0-9]{2}$")
    reason: str = Field(min_length=1, max_length=80)


class Stored(p.Wire):
    """Private state. The unlock window exists only in a running engine."""

    model_config = ConfigDict(ser_json_bytes="base64", val_json_bytes="base64")
    owner: int
    muse: bool = False
    device: bytes = Field(repr=False)
    sealed: bytes = Field(repr=False)
    recovery: bytes = Field(repr=False)
    backup: bytes = Field(repr=False)
    wallet: p.Account
    day: int
    pending: p.AgentRequest | None
    receipts: dict[str, Receipt]
    last: p.LocalProof | None = None
    restored: int | None = None
    passkey: Passkey | None = None
    failures: int = 0
    retry: int = 0

    @property
    def credential(self) -> Credential:
        return Credential(bytes.fromhex(self.wallet.credentialId), self.sealed)

    def rotate_backup(self) -> None:
        recovery = MLKEM768PrivateKey.generate()
        self.backup = self.credential.backup(self.device, recovery.public_key())
        self.recovery = recovery.private_bytes_raw()

    def checkpoint(self) -> Checkpoint:
        # Bind the inner credential and all policy, spending, pending order and
        # retry state. Device rewraps and fresh unlocks leave that state unchanged.
        try:
            generation = portable.generation_digest(self.credential, self.device)
        except UnlockError:
            raise SessionStoreError from None
        state = self.model_dump_json(
            exclude={"device", "sealed", "recovery", "backup", "last", "receipts", "restored"}
        )
        digest = sha256(b"noha/replay-checkpoint/v1" + generation + state.encode()).digest()
        return Checkpoint(self.credential.commitment, digest)

    def roll_day(self, ts: int) -> None:
        if ts // DAY_MS > self.day:
            self.day = ts // DAY_MS
            self.wallet.spentToday = "0.00"


class ReplayVault:
    def __init__(
        self,
        recordings: Recordings,
        journal: Path,
        store: SessionStore | None = None,
        clock: Callable[[], int] = now,
        *,
        guarded: bool = False,
        headset: bool = False,
    ):
        self.readings = recordings
        self.testnet = False
        self.simulated_blink = False
        self.guarded = guarded
        self.headset = headset
        self.guarded_unlock_person: int | None = None
        self.network_busy: Callable[[], bool] = lambda: False
        self.store = store
        self._volatile_history = ArchiveHistory()
        self.clock = clock
        self.journal = journal / f"{token_hex(16)}.md"
        self._lock = Lock()
        self.revision = token_hex(16)
        self.used: set[int] = set()
        self.registration: bytes | None = None
        self.prepared: tuple[p.LocalTransfer, Instruction] | None = None
        self.muse = getattr(recordings, "muse", False) is True
        self.field = self.muse and getattr(recordings, "field", False) is True
        if self.muse:
            if recordings.local:
                raise ValueError("Choose one recording source for this vault.")
            if self.field:
                self.default_person, self.people = FIELD_DEFAULT, FIELD_PEOPLE
            else:
                self.default_person, self.people = 5, range(1, 13)
        elif recordings.local:
            self.default_person, self.people = 0, range(1)
        else:
            self.default_person, self.people = 46, HELD_OUT
        self.signal: Literal["preview", "enrollment", "return"] = "preview"
        self.summaries: list[Summary] = []
        self.alertness = p.Alertness(state="awake")
        self.heartbeat: p.LocalProof | None = None
        data = store.load() if store is not None else None
        self.active = Stored.model_validate_json(data) if data is not None else None
        if self.active:
            self._check_source(self.active)
        self.minutes = self._available(
            self.active.owner if self.active else self.default_person
        )

    def _check_source(self, record: Stored, *, importing: bool = False) -> None:
        rules = record.wallet.rules
        # Older snapshots can carry Guarded receipts or a freeze without a marker.
        paired = _PAIRED in rules or "frozen" in rules
        if (paired and not self.headset) or (
            not self.guarded
            and (
                paired
                or _GUARDED in rules
                or any(
                    item.instruction.guarded is not None for item in record.receipts.values()
                )
            )
        ):
            message = (
                "Open this vault in the paired Guarded wallet with the same recording source."
            )
            if importing:
                raise HTTPException(409, message)
            raise ValueError(message)
        if record.muse != self.muse or record.owner not in self.people:
            raise ValueError("Use a separate vault directory for each recording source.")
        if self.muse and not importing:
            # The outer participant label alone cannot select a sealed profile.
            name = getattr(self.readings, "profile_name", None)
            try:
                if (
                    name
                    and (name(record.credential, record.device) in ("v6", "v7")) != self.field
                ):
                    raise ValueError("Use the vault's original Muse recording source.")
                # Bind the authenticated local enrollment, never the return-file selector.
                personal = getattr(self.readings, "personal", None)
                if personal is not None:
                    personal.bind(record.owner)
            except UnlockError:
                raise ValueError("Use the vault's original Muse recording source.") from None

    def _available(self, person: int) -> list[int]:
        if not self.muse:
            return [4, 5] if self.readings.local else [1, 2, 3, 4, 5]
        available: Callable[[int], list[int]] | None = getattr(self.readings, "available", None)
        if available is None:
            raise RecordingsError("Muse recording availability is missing.")
        minutes = available(person)
        if minutes not in ([1, 2], [1, 2, 3, 4]) or any(type(m) is not int for m in minutes):
            raise RecordingsError("Unexpected Muse recording layout.")
        return minutes.copy()

    def _check_selection(self, body: p.VaultChange) -> None:
        if isinstance(body, p.DayOne) and body.person not in self.people:
            raise HTTPException(422, "Choose a participant from the current recording source.")
        if isinstance(body, p.ReadingMinute):
            if body.minute not in self.minutes:
                raise HTTPException(422, "Choose an available return reading.")
            if self.field and getattr(self.readings, "personal", None) is not None:
                if isinstance(body, p.LocalTransfer):
                    if (
                        self.heartbeat is None
                        or body.minute != self.heartbeat.minute + 1
                        or body.minute % 2
                    ):
                        raise HTTPException(
                            422, "Sign with reading B from the same visit as your unlock."
                        )
                elif body.minute % 2 == 0:
                    raise HTTPException(422, "Choose Field A or Lab 2 A to unlock this vault.")
            elif self.field and body.minute != (2 if isinstance(body, p.LocalTransfer) else 1):
                raise HTTPException(
                    422, "Use Field A to unlock or reissue and Field B to sign."
                )
            if self.muse and isinstance(body, p.ReturnReading):
                try:
                    available = self._available(body.person)
                except RecordingsError as exc:
                    raise HTTPException(422, str(exc)) from None
                if body.minute not in available:
                    raise HTTPException(422, "This participant has no such return reading.")

    def set_alertness(self, body: p.Alertness) -> p.Alertness:
        """Simulation only. Returning to awake never restores an earlier unlock."""
        with self._lock:
            self.alertness = body
            if body.state != "awake":
                self.heartbeat = None
                self.prepared = None
                self.registration = None
                self.revision = token_hex(16)
            return body

    def _expiry(self) -> int | None:
        if self.alertness.state != "awake":
            return None
        beat = self.heartbeat
        if beat and 0 <= self.clock() - beat.at <= WINDOW_SECONDS * 1000:
            return beat.at + WINDOW_SECONDS * 1000
        return None

    def snapshot(self) -> p.VaultSnapshot:
        active = self.active
        expires = self._expiry()
        beat = self.heartbeat if expires is not None else None
        wallet = None
        if active:
            wallet = active.wallet.model_copy()
            wallet.lastHeartbeat = beat.at if beat else None
            if self.clock() // DAY_MS > active.day:
                wallet.spentToday = "0.00"
        profile: Callable[[Credential | None, bytes], str] | None = getattr(
            self.readings, "profile_name", None
        )
        return p.VaultSnapshot(
            mode="replay",
            revision=self.revision,
            local=self.readings.local,
            muse=self.muse,
            museProfile=profile(
                active.credential if active else None, active.device if active else b""
            )
            if profile
            else None,
            defaultPerson=self.default_person,
            people=list(self.people),
            owner=active.owner if active else None,
            account=wallet,
            request=active.pending if active else None,
            unlockedUntil=expires,
            unlockMinute=beat.minute if beat else None,
            lastProof=active.last if active else None,
            minutes=self.minutes,
            restoredAt=active.restored if active else None,
            persistent=self.store is not None,
            testnet=self.testnet,
            guarded=self.guarded,
            headset=self.headset,
            passkey=bool(active and active.passkey),
            usedMinutes=sorted(self.used) if beat else [],
            signal=self.signal,
        )

    def receipt(self, key: str) -> Receipt:
        active = self.active
        if active is None or key not in active.receipts:
            raise HTTPException(404, "Receipt unavailable for this vault.")
        return active.receipts[key]

    def contract_check(self, body: p.VaultChange, key: str) -> dict[str, str | int | list[str]]:
        if not self.guarded or self.testnet or not self.headset:
            raise HTTPException(404, "Use the paired local wallet for contract checks.")
        from .guarded_local import GuardedError, recheck

        if not self._lock.acquire(blocking=False):
            raise HTTPException(409, "Wait for the active wallet operation to finish.")
        try:
            if self.revision != body.revision:
                raise HTTPException(409, "Refresh wallet activity before testing this payment.")
            receipt = self.receipt(key)
            if (
                not self.active
                or receipt.instruction.commitment != self.active.wallet.credentialId
            ):
                raise HTTPException(409, "Select a payment from this signer.")
            return recheck(receipt)
        except GuardedError:
            raise HTTPException(409, "Check the saved local contract proof and host.") from None
        finally:
            self._lock.release()

    def _enroll(self, person: int) -> Stored:
        device = token_bytes(32)
        credential = self.readings.enroll(person, device)
        ts = self.clock()
        record = Stored(
            owner=person,
            muse=self.muse,
            device=device,
            sealed=credential.sealed,
            recovery=b"",
            backup=b"",
            day=ts // DAY_MS,
            receipts={},
            wallet=p.Account(
                mode="replay",
                address=None,
                signers=["ML-DSA-44"],
                rules=["everyday"],
                balances={"XLM": "500.00"},
                lastHeartbeat=None,
                dailyCap=str(CAP),
                spentToday="0.00",
                credentialId=credential.commitment.hex(),
                issuedAt=ts,
                contacts=CONTACTS,
                history=[],
                agentBudget="50.00",
                allowlist=["Northwind Air"],
            ),
            pending=p.AgentRequest(
                id=token_hex(16),
                merchant="Northwind Air",
                amount="86.00",
                asset="XLM",
                reason="Flight change fee",
            ),
        )
        record.rotate_backup()
        return record

    def preview(self, body: p.DayOne) -> p.EnrollmentQuality:
        if not self._lock.acquire(blocking=False):
            raise HTTPException(409, "A vault operation is running. Wait for it to finish.")
        try:
            if self.active or body.revision != self.revision:
                raise HTTPException(409, "The vault changed. Check the current enrollment.")
            self._check_selection(body)
            return self.readings.preview(body.person)
        except RecordingsError as exc:
            raise HTTPException(422, str(exc)) from None
        finally:
            self._lock.release()

    def check_review(self, body: p.TestnetReview) -> Stored:
        if self.active and "frozen" in self.active.wallet.rules:
            raise HTTPException(403, "Resume spending in the paired wallet.")
        if self.field or not self.testnet:
            raise HTTPException(403, "This vault is configured for offline signing only.")
        record = self.active
        if (
            not record
            or self.revision != body.revision
            or record.wallet.credentialId != body.commitment
            or not self.heartbeat
            or self.heartbeat.commitment != body.commitment
            or self._expiry() is None
        ):
            raise HTTPException(409, "Unlock the enrolled vault and review again.")
        if isinstance(body, p.TestnetPayment) and (
            body.heartbeat != self.heartbeat.minute
            or body.minute not in self.minutes
            or body.minute == body.heartbeat
            or (self.muse and (body.minute - 1) // 2 != (body.heartbeat - 1) // 2)
            or body.minute in self.used
        ):
            raise HTTPException(409, "Choose an unused signing reading.")
        return record

    def _check_cue(self, digest: bytes) -> None:
        """Rehearse the detector with separate public R03 clips, never live evidence."""
        if not self.simulated_blink:
            return
        from .blink_replay import simulated_response
        from .presence import Challenge

        cue = Challenge(
            token_hex(16),
            digest.hex(),
            tuple(choice((1, 2)) for _ in range(3)),
            monotonic() + 6,
        )
        try:
            response = simulated_response(cue, subject=1)
        except ValueError:
            raise RecordingsError("Check the public blink recording and restart.") from None
        if not (
            response.simulated
            and response.id == cue.id
            and response.passed
            and monotonic() < cue.deadline
        ):
            raise UnlockError

    def network_proof(
        self, body: p.TestnetPayment, rule: int, nonce: int, expires: int, proposed: str
    ) -> str:
        # Private SDK transport only. Rebuild every argument instead of trusting the SDK.
        digest = testnet_digest(
            body.wallet,
            body.payer,
            rule,
            nonce,
            expires,
            recipient=body.recipient,
            amount=body.amount,
        )
        if proposed != digest.hex():
            raise ValueError("Testnet invocation changed")
        with self._lock:
            record = self.check_review(body)
            minute = body.heartbeat if rule == 0 else body.minute
            try:
                self._check_cue(digest)
                signed = self.readings.sign(
                    record.credential, record.device, record.owner, minute, digest
                )
                if signed.commitment.hex() != body.commitment:
                    raise UnlockError
            except (UnlockError, InvalidSignature, RecordingsError):
                self.heartbeat = None
                self.revision = token_hex(16)
                raise HTTPException(
                    403, "EEG verification failed. Unlock with a fresh reading."
                ) from None
            self.check_review(body)
            if rule == 1:
                self.used.add(minute)
                self.heartbeat = None
                self.revision = token_hex(16)
                self.prepared = None
                self.registration = None
                self.summaries = self.readings.summaries
                self.signal = "return"
            return (signed.public_key + signed.signature).hex()

    def options(self, body: p.VaultChange) -> str:
        with self._lock:
            if not self.active or self.revision != body.revision or self._expiry() is None:
                raise HTTPException(409, "Unlock the current vault and try again.")
            record = self.active
            if isinstance(body, p.LocalTransfer):
                self._check_selection(body)
                if not record.passkey:
                    return "null"
                if body.assertion is not None:
                    raise HTTPException(422, "Start with an unsigned review.")
                _, instruction = self._instruction(record.model_copy(deep=True), body)
                if instruction.factor is None:
                    return "null"
                self.prepared = (body, instruction)
                return record.passkey.options(instruction.challenge())
            if record.passkey:
                raise HTTPException(409, "A passkey is already registered.")
            self.registration = token_bytes(32)
            return creation(record.wallet.credentialId, self.registration)

    def _prove(
        self,
        record: Stored,
        instruction: Instruction,
        person: int,
        assertion: Assertion | None = None,
    ) -> p.LocalProof:
        if record.retry > self.clock():
            raise HTTPException(429, "Three readings failed. Wait 30 seconds before retrying.")
        self._check_cue(instruction.digest())
        proof = self.readings.sign(
            record.credential, record.device, person, instruction.minute, instruction.digest()
        )
        receipt = Receipt.from_signature(instruction, proof, assertion)
        summary = receipt.verify(record.wallet.credentialId)
        record.receipts[summary.id] = receipt
        record.last = summary
        record.failures = record.retry = 0
        return summary

    def _instruction(
        self, record: Stored, body: p.LocalTransfer
    ) -> tuple[Transfer, Instruction]:
        if "frozen" in record.wallet.rules:
            raise HTTPException(
                403, "Spending is frozen. Resume in Security after a fresh unlock."
            )
        beat = self.heartbeat
        expiry = self._expiry()
        if beat is None or expiry is None or beat.commitment != record.wallet.credentialId:
            raise HTTPException(409, "Unlock with a return recording first.")
        if body.minute not in self.minutes or body.minute in self.used:
            raise HTTPException(409, "Select an unused return reading.")
        if body.minute == beat.minute:
            raise HTTPException(409, "Choose a different reading from the unlock.")
        wallet = record.wallet
        if body.agentId is not None:
            order = record.pending
            if (
                "agent-revoked" in wallet.rules
                or not order
                or (order.id, order.merchant, order.amount)
                != (body.agentId, body.recipient, body.amount)
                or order.merchant not in wallet.allowlist
            ):
                raise HTTPException(409, "Agent request changed. Review it again.")
            transfer = Transfer(order.merchant, Decimal(order.amount))
        else:
            transfer = Transfer.parse(
                p.Intent(
                    kind="transfer", params={"amount": body.amount, "recipient": body.recipient}
                )
            )
        record.roll_day(self.clock())
        allow_payment(transfer, wallet.balances["XLM"], Decimal(wallet.spentToday))
        target = next(
            (c.address for c in wallet.contacts if c.name == transfer.party), transfer.party
        )
        total = transfer.amount
        snapshot_id = None
        if self.guarded:
            from .guarded_local import ORIGIN, PASSKEY_ORIGIN, snapshot

            if self.testnet:
                raise HTTPException(409, "Guarded reviews require the offline wallet.")
            total += Decimal(wallet.spentToday)
            if total > 100 and ORIGIN != PASSKEY_ORIGIN:
                raise HTTPException(
                    403,
                    "Start the paired wallet on localhost:3000 to use the contract passkey.",
                )
            if total > 100 and not record.passkey:
                raise HTTPException(
                    403, "Register a passkey in Security before spending above 100 XLM today."
                )
            snapshot_id = snapshot(wallet, record.day)
        instr = Instruction(
            guarded=snapshot_id,
            kind="agent" if body.agentId else "transfer",
            commitment=wallet.credentialId,
            at=self.clock(),
            minute=body.minute,
            asset="XLM",
            stroops=int(transfer.amount * 10_000_000),
            recipient=target,
            order=body.agentId,
            unlock=beat.id,
            expires=expiry,
            factor=record.passkey.fingerprint() if record.passkey and total > 100 else None,
        )
        return transfer, instr

    def _pay(self, record: Stored, body: p.LocalTransfer) -> None:
        wallet = record.wallet
        transfer, instr = self._instruction(record, body)
        assertion = None
        if instr.factor:
            draft = body.model_copy(update={"assertion": None})
            if (
                not record.passkey
                or not self.prepared
                or draft != self.prepared[0]
                or instr.guarded != self.prepared[1].guarded
                or not body.assertion
            ):
                raise HTTPException(403, "A passkey is required for this payment.")
            instr = self.prepared[1]
            try:
                record.passkey.check(body.assertion, instr.challenge())
            except (WebAuthnException, ValueError, TypeError, KeyError):
                raise HTTPException(
                    403, "Passkey verification failed. Review the payment again."
                ) from None
            assertion = Assertion(publicKey=record.passkey.key, response=body.assertion)
        elif body.assertion:
            raise HTTPException(422, "Unexpected passkey response.")
        proof = self._prove(record, instr, body.person, assertion)
        if self.guarded:
            from .guarded_local import GuardedError, verify_payment

            try:
                verify_payment(self, record, instr, body.person)
            except GuardedError:
                self.heartbeat = None
                raise HTTPException(
                    409,
                    "Local Guarded V2 verification failed. Check the host and review again.",
                ) from None
        if self._expiry() is None:
            raise HTTPException(
                409, "The unlock window expired during signing. Unlock and review again."
            )
        record.roll_day(self.clock())
        wallet.balances["XLM"] = str(Decimal(wallet.balances["XLM"]) - transfer.amount)
        wallet.spentToday = str(Decimal(wallet.spentToday) + transfer.amount)
        wallet.history.insert(
            0,
            p.Activity(
                id=proof.id,
                kind="agent" if body.agentId else "sent",
                party=transfer.party,
                asset="XLM",
                amount=str(transfer.amount),
                at=proof.at,
                detail=("Guarded V2 · " if self.guarded else "")
                + (
                    "WebAuthn + ML-DSA-44 verified locally"
                    if proof.passkey
                    else "ML-DSA-44 verified locally"
                ),
            ),
        )
        if body.agentId:
            record.pending = None

    def _mutate(self, op: Operation, body: p.VaultChange, record: Stored) -> None:
        if op == "unlock" and isinstance(body, p.ReturnReading):
            self._prove(
                record,
                Instruction(
                    kind="unlock",
                    commitment=record.wallet.credentialId,
                    at=self.clock(),
                    minute=body.minute,
                ),
                body.person,
            )
        elif op == "sign" and isinstance(body, p.LocalTransfer):
            self._pay(record, body)
        elif op == "restore":
            device = token_bytes(32)
            cred = Credential.restore(
                record.backup,
                MLKEM768PrivateKey.from_seed_bytes(record.recovery),
                bytes.fromhex(record.wallet.credentialId),
                device,
            )
            record.device, record.sealed, record.restored = device, cred.sealed, self.clock()
        elif op == "reissue" and isinstance(body, p.ReadingMinute):
            device = token_bytes(32)
            updated = self.readings.reissue(
                record.credential, record.device, record.owner, body.minute, device
            )
            if updated.commitment != record.credential.commitment:
                raise UnlockError
            record.device, record.sealed = device, updated.sealed
            self._prove(
                record,
                Instruction(
                    kind="reissue",
                    commitment=record.wallet.credentialId,
                    at=self.clock(),
                    minute=body.minute,
                ),
                record.owner,
            )
            record.wallet.issuedAt = self.clock()
            record.rotate_backup()
        elif op == "register" and isinstance(body, p.Registration):
            if not self.registration or record.passkey or self._expiry() is None:
                raise HTTPException(409, "Start passkey enrollment in an unlocked vault.")
            try:
                record.passkey = Passkey.register(body.credential, self.registration)
            except (WebAuthnException, ValueError, TypeError, KeyError):
                raise HTTPException(403, "Passkey registration failed. Try again.") from None
            record.wallet.signers.append("WebAuthn")
            record.wallet.rules.append("passkey-over-100")
        elif op in ("freeze", "resume"):
            rules = record.wallet.rules
            if not (self.guarded and self.headset) or self.testnet:
                raise HTTPException(409, "Use the paired local wallet to manage spending.")
            if op == "freeze":
                if "frozen" in rules:
                    raise HTTPException(409, "Spending is already frozen.")
                rules.append("frozen")
                self.heartbeat = None
                self.used.clear()
                self.guarded_unlock_person = None
                if record.pending:
                    order = record.pending
                    record.wallet.history.insert(
                        0,
                        p.Activity(
                            id=order.id,
                            kind="refused",
                            party=order.merchant,
                            amount=order.amount,
                            asset="XLM",
                            at=self.clock(),
                            detail="Cancelled when spending was frozen",
                        ),
                    )
                    record.pending = None
            elif "frozen" not in rules or not self._expiry():
                raise HTTPException(403, "Complete a fresh EEG unlock before resuming.")
            else:
                rules.remove("frozen")
        elif op in ("request", "revoke"):
            if op == "request" and "frozen" in record.wallet.rules:
                raise HTTPException(403, "Spending is frozen. Resume in Security.")
            if not self._expiry():
                raise HTTPException(409, "Unlock with EEG first.")
            if "agent-revoked" in record.wallet.rules:
                raise HTTPException(409, "This local agent is revoked.")
            if op == "revoke":
                record.wallet.rules.append("agent-revoked")
                if record.pending:
                    order = record.pending
                    record.wallet.history.insert(
                        0,
                        p.Activity(
                            id=order.id,
                            kind="refused",
                            party=order.merchant,
                            amount=order.amount,
                            asset="XLM",
                            at=self.clock(),
                            detail="Agent access revoked",
                        ),
                    )
                    record.pending = None
            elif isinstance(body, AgentOrder):
                if record.pending:
                    raise HTTPException(409, "Resolve the pending request first.")
                if body.merchant not in record.wallet.allowlist:
                    raise HTTPException(403, "Choose an allowed merchant.")
                if (
                    not body.reason.isprintable()
                    or not body.reason.strip()
                    or Decimal(body.amount) <= Decimal(record.wallet.agentBudget)
                ):
                    raise HTTPException(
                        422, "Enter a reason and an amount above the agent budget."
                    )
                record.roll_day(self.clock())
                allow_payment(
                    Transfer(body.merchant, Decimal(body.amount)),
                    record.wallet.balances["XLM"],
                    Decimal(record.wallet.spentToday),
                )
                record.pending = p.AgentRequest(
                    id=token_hex(16),
                    merchant=body.merchant,
                    amount=body.amount,
                    asset="XLM",
                    reason=body.reason.strip(),
                )
            else:
                raise HTTPException(422, "Check the agent order.")
        elif op == "merchant" and isinstance(body, p.LocalMerchant):
            if (
                self._expiry() is None
                or not self.heartbeat
                or self.heartbeat.commitment != record.wallet.credentialId
            ):
                raise HTTPException(409, "Unlock before changing the merchant list.")
            add_merchant(record.wallet.allowlist, body.name)
        elif op == "deny" and isinstance(body, p.DenyOrder):
            if not record.pending or record.pending.id != body.requestId:
                raise HTTPException(409, "Order already resolved.")
            order = record.pending
            record.wallet.history.insert(
                0,
                p.Activity(
                    id=order.id,
                    kind="refused",
                    party=order.merchant,
                    amount=order.amount,
                    asset="XLM",
                    at=self.clock(),
                    detail="Agent request denied",
                ),
            )
            record.pending = None
        elif op != "lock":
            raise HTTPException(422, "Invalid vault operation.")

    def _log(
        self,
        op: Operation,
        body: p.VaultChange,
        result: str,
        proof: p.LocalProof | None = None,
        order: p.AgentRequest | None = None,
    ) -> None:
        self.journal.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        amount = "—"
        if isinstance(body, p.LocalTransfer):
            try:
                numeric = Decimal(body.amount)
                if numeric.is_finite() and numeric.as_tuple().exponent in range(-7, 1):
                    amount = str(numeric)
            except ArithmeticError:
                pass
        if isinstance(body, AgentOrder):
            amount = body.amount
        if op in ("deny", "revoke", "freeze") and order:
            amount = order.amount
        ts = datetime.fromtimestamp(self.clock() / 1000, UTC).isoformat(timespec="milliseconds")
        with self.journal.open("a", encoding="utf-8") as file:
            if file.tell() == 0:
                file.write(
                    "# EEG replay · local authorizations\n\nNo ledger submissions. Amounts use local XLM.\n\n| UTC | Operation | XLM | Outcome | Authorization digest |\n| --- | --- | --- | --- | --- |\n"
                )
            name = "agent" if isinstance(body, p.LocalTransfer) and body.agentId else op
            file.write(
                f"| {ts} | {name} | {amount} | {result} | {proof.digest if proof else '—'} |\n"
            )

    def _save(self, record: Stored, *, operation: Operation | None = None) -> None:
        self._check_source(record)
        incoming = record.checkpoint() if operation == "import" else None
        # Compare an older archive with its original checkpoint. The new snapshot
        # records the stricter launcher policy even before its first payment.
        if self.guarded:
            policy = [_GUARDED, _PAIRED] if self.headset else [_GUARDED]
            missing = [rule for rule in policy if rule not in record.wallet.rules]
            if missing:
                record.wallet = record.wallet.model_copy(
                    update={"rules": [*record.wallet.rules, *missing]}
                )
        replacing = (
            Checkpoint(self.active.credential.commitment)
            if operation == "enroll" and self.active
            else None
        )
        if self.store is not None:
            self.store.save(
                record.model_dump_json().encode(), incoming=incoming, replacing=replacing
            )
        elif incoming:
            self._volatile_history.record(incoming, importing=True)
        elif replacing:
            self._volatile_history.record(replacing)
        self.active = record

    def export(self, body: p.VaultChange) -> dict[str, str]:
        with self._lock:
            if self.revision != body.revision or not self.active or not self._expiry():
                raise HTTPException(409, "Unlock with a fresh reading before exporting.")
            # Exclude the device key and device-specific ciphertext entirely.
            copy = self.active.model_copy(update={"device": b"", "sealed": b""})
            try:
                archive, code = portable.seal(copy.model_dump_json().encode())
            except ValueError:
                raise HTTPException(
                    422, "This archive exceeds the portable size limit."
                ) from None
            self._log("export", body, "Completed")
            return {"archive": archive, "code": code}

    def _import(self, body: ImportKit) -> Stored:
        if self.active:
            raise HTTPException(409, "Restore into an empty vault.")
        try:
            data = portable.open_kit(body.archive, body.code)
            record = Stored.model_validate_json(data)
            self._check_source(record, importing=True)
            if (
                record.device
                or record.sealed
                or record.wallet.mode != "replay"
                or record.wallet.address is not None
            ):
                raise ValueError
            self._mutate("restore", body, record)
            self._check_source(record)
            if self.testnet and self.muse:
                name = getattr(self.readings, "profile_name", None)
                if name and name(record.credential, record.device) == "v5":
                    raise ValueError("Restore Muse v5 in offline mode.")
            record.rotate_backup()
            record.wallet.lastHeartbeat = None
            return record
        except (ValueError, InvalidTag, UnlockError, TypeError):
            raise HTTPException(
                422, "Check the recovery file, code and recording source."
            ) from None

    def _change(self, op: Operation, body: p.VaultChange) -> None:
        if self.revision != body.revision:
            raise HTTPException(
                409, "The vault changed. Review the latest activity before retrying."
            )
        if op in ("unlock", "reissue", "sign") and self.alertness.state != "awake":
            raise HTTPException(409, "Return to Awake and unlock with a fresh reading.")
        if op in ("erase", "import", "enroll") and self.network_busy():
            raise HTTPException(409, "Finish the current testnet review first.")
        replacement_expiry = None
        if op == "enroll" and self.active:
            replacement_expiry = self._expiry()
            if (
                replacement_expiry is None
                or not self.heartbeat
                or self.heartbeat.commitment != self.active.wallet.credentialId
            ):
                raise HTTPException(409, "Unlock the current vault before replacing it.")
        if op == "erase" and isinstance(body, ClearVault):
            if (
                not self.active
                or self.active.wallet.credentialId != body.commitment
                or not self._expiry()
            ):
                raise HTTPException(409, "Unlock and confirm this signer before clearing.")
            minutes = self._available(self.default_person)
            self.heartbeat = None
            if self.store:
                self.store.erase(checkpoint=self.active.checkpoint())
            else:
                self._volatile_history.record(self.active.checkpoint())
            self.active = None
            self.used.clear()
            self.summaries = []
            self.signal = "preview"
            self.minutes = minutes
            self._log(op, body, "Completed")
            return
        if op in ("lock", "unlock", "enroll", "restore", "reissue", "import"):
            self.heartbeat = None
        try:
            self._check_selection(body)
            minutes = self.minutes
            if self.active:
                self._check_source(self.active)
            if op == "import" and isinstance(body, ImportKit):
                record = self._import(body)
                minutes = self._available(record.owner)
            elif op == "enroll" and isinstance(body, p.DayOne):
                minutes = self._available(body.person)
                record = self._enroll(body.person)
                if replacement_expiry is not None and self.clock() > replacement_expiry:
                    raise HTTPException(
                        409,
                        "The unlock window expired. Unlock and review the replacement again.",
                    )
            elif self.active:
                record = self.active.model_copy(deep=True)
                if op in ("unlock", "reissue", "sign") and record.retry > self.clock():
                    raise HTTPException(
                        429, "Three readings failed. Wait 30 seconds before retrying."
                    )
                self._mutate(op, body, record)
            else:
                raise HTTPException(409, "Enroll a recording first.")
        except (UnlockError, InvalidSignature):
            self.heartbeat = None
            if self.active:
                failed = self.active.model_copy()
                failed.failures += 1
                if failed.failures >= 3:
                    failed.retry = self.clock() + 30_000
                    failed.failures = 0
                self._save(failed)
            raise HTTPException(
                403, "Recording did not unlock this vault. Try a different return reading."
            ) from None
        except RecordingsError as exc:
            self.heartbeat = None
            raise HTTPException(422, str(exc)) from None
        proof = record.last if op in ("unlock", "reissue", "sign") else None
        if (
            op == "unlock"
            and proof
            and not 0 <= self.clock() - proof.at <= WINDOW_SECONDS * 1000
        ):
            raise HTTPException(
                409,
                "The reading took longer than the unlock window. Retry with the cached recording.",
            )
        order = self.active.pending if self.active else None
        try:
            self._save(record, operation=op)
        except StaleArchive:
            raise HTTPException(
                409, "This signer was replaced or the backup predates local wallet changes."
            ) from None
        self.minutes = minutes
        if op in ("unlock", "reissue", "sign", "enroll"):
            self.summaries = self.readings.summaries
            self.signal = "enrollment" if op == "enroll" else "return"
        if op == "unlock":
            self.heartbeat = record.last
            self.guarded_unlock_person = (
                body.person if isinstance(body, p.ReturnReading) else None
            )
            self.used.clear()
        if op == "sign" and proof:
            self.used.add(proof.minute)
            if self.field or len(self.used) + 1 >= len(self.minutes):
                self.heartbeat = None
        self._log(
            op,
            body,
            "Verified" if proof else "Denied" if op == "deny" else "Completed",
            proof,
            order,
        )

    def change(self, op: Operation, body: p.VaultChange) -> p.VaultSnapshot:
        if not self._lock.acquire(blocking=False):
            raise HTTPException(409, "A vault operation is running. Wait for it to finish.")
        try:
            try:
                self._change(op, body)
            except HTTPException as exc:
                self._log(op, body, f"Refused ({exc.status_code})")
                raise
            except (OSError, SessionStoreError, ValueError):
                self.heartbeat = None
                self._log(op, body, "Storage or input error")
                raise HTTPException(
                    503, "Check local storage and wallet activity before trying again."
                ) from None
            finally:
                if self.revision == body.revision:
                    self.revision = token_hex(16)
                    self.prepared = None
                    self.registration = None
            return self.snapshot()
        finally:
            self._lock.release()

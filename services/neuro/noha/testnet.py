"""Two explicit reviews for a disposable Stellar testnet account on loopback."""

import asyncio
import json
import os
from contextlib import suppress
from pathlib import Path
from secrets import token_hex
from typing import Annotated, Literal

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import Field, TypeAdapter
from stellar_sdk import StrKey

from . import protocol as p
from .replay_vault import ReplayVault


class Payer(p.Wire):
    kind: Literal["payer"]
    payer: str


class Ready(p.Wire):
    kind: Literal["ready"]
    wallet: str


class Challenge(p.Wire):
    kind: Literal["authorize"]
    wallet: str
    payer: str
    nonce: str = Field(pattern=r"^(0|-?[1-9][0-9]{0,18})$")
    rule: int = Field(ge=0, le=1)
    ledger: int = Field(gt=0)
    expires: int
    digest: str = Field(pattern="^[0-9a-f]{64}$")

    def check(self, body: p.TestnetPayment, prior: "Challenge | None") -> None:
        if (
            self.wallet != body.wallet
            or self.payer != body.payer
            or self.expires != self.ledger + 12
            or self.rule != (1 if prior else 0)
            or (
                prior
                and (prior.rule != 0 or self.nonce == prior.nonce or self.ledger < prior.ledger)
            )
        ):
            raise ValueError("Unexpected testnet request")


class Journal(p.LedgerStep):
    kind: Literal["journal"]


class Failure(p.Wire):
    kind: Literal["failure"]
    stage: str


class Complete(p.Wire):
    kind: Literal["complete"]


type Event = Annotated[
    Payer | Ready | Challenge | Journal | Failure | Complete, Field(discriminator="kind")
]
EVENTS = TypeAdapter(Event)


def empty() -> p.TestnetState:
    return p.TestnetState(
        network="testnet",
        session=token_hex(16),
        phase="idle",
        wallet=None,
        payer=None,
        amount="1.00",
        recipient=None,
        commitment=None,
        error=None,
        steps=[],
    )


class Testnet:
    """One serialized child per account. Only the child knows the disposable payer secret."""

    def __init__(self, vault: ReplayVault, root: Path):
        self.automatic = os.getenv("NOHA_DEMO") == "1"
        self.latest: p.Heartbeat | None = None
        self.due = 0.0
        self.vault = vault
        self.root = root
        self.state = empty()
        self.task: asyncio.Task[None] | None = None
        self.approval: asyncio.Future[p.TestnetPayment] | None = None

    async def stop(self) -> None:
        if self.task:
            self.task.cancel()
            with suppress(asyncio.CancelledError):
                await self.task

    def require(self, body: p.TestnetReview) -> None:
        if self.state.session != body.session:
            raise HTTPException(409, "This testnet review has changed. Refresh and try again.")
        if body.recipient is not None and not StrKey.is_valid_ed25519_public_key(
            body.recipient
        ):
            raise HTTPException(422, "Check the destination account address.")
        self.vault.check_review(body)

    async def create(self, body: p.TestnetSetup) -> p.TestnetState:
        self.require(body)
        if self.state.phase in ("creating", "signing") or (
            self.state.phase == "funded" and body.commitment == self.state.commitment
        ):
            raise HTTPException(409, "This account is already in progress.")
        if self.task and not self.task.done():
            if self.state.phase != "funded":
                raise HTTPException(409, "Wait for the previous testnet session to close.")
            await self.stop()
            self.require(body)
        self.state = empty()
        self.latest = None
        self.due = 0.0
        self.state.commitment = body.commitment
        self.state.amount = body.amount
        self.state.recipient = body.recipient
        self.state.phase = "creating"
        self.approval = asyncio.get_running_loop().create_future()
        self.task = asyncio.create_task(self.run(body))
        return self.state

    async def pay(self, body: p.TestnetPayment) -> p.TestnetState:
        self.require(body)
        if (
            self.state.phase != "funded"
            or not self.approval
            or self.approval.done()
            or body.amount != self.state.amount
            or body.recipient != self.state.recipient
            or (body.commitment, body.payer, body.wallet)
            != (self.state.commitment, self.state.payer, self.state.wallet)
        ):
            raise HTTPException(409, "Review the funded account before approving.")
        expiry = self.vault.snapshot().unlockedUntil
        if not expiry or expiry - self.vault.clock() < 30_000:
            raise HTTPException(409, "Unlock again to allow time for ledger confirmation.")
        self.state.phase = "signing"
        self.approval.set_result(body)
        return self.state

    async def run(self, setup: p.TestnetSetup) -> None:
        child = None
        try:
            child = await asyncio.create_subprocess_exec(
                "node",
                "packages/sdk/src/smoke.mts",
                "--console",
                cwd=self.root,
                env={"PATH": os.environ["PATH"], "NOHA_DEMO": "1" if self.automatic else "0"},
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                limit=8192,
            )
            if not child.stdin or not child.stdout:
                raise RuntimeError
            await self.exchange(setup, child.stdin, child.stdout)
        except HTTPException as exc:
            self.state.phase = "failed"
            self.state.error = str(exc.detail)
        except (ValueError, TypeError, OSError, RuntimeError, asyncio.IncompleteReadError):
            self.state.error = (
                "Testnet confirmation stopped. Check the listed hashes before starting again."
            )
            self.state.phase = "failed"
        finally:
            if child and child.returncode is None:
                if child.stdin:
                    child.stdin.close()
                try:
                    await asyncio.wait_for(child.wait(), 2)
                except TimeoutError:
                    with suppress(ProcessLookupError):
                        child.kill()
                    await child.wait()

    def confirmed(self, name: str) -> bool:
        return any(
            row.action == name and row.status == "SUCCESS" and row.hash
            for row in self.state.steps
        )

    def renewal(self) -> p.TestnetPayment | None:
        """Recheck the same unlocked recording. This path may only request rule zero."""
        state = self.state
        beat = self.vault.heartbeat
        if (
            not self.automatic
            or state.phase != "funded"
            or not state.wallet
            or not state.payer
            or not beat
            or state.commitment != beat.commitment
            or not self.vault.snapshot().unlockedUntil
        ):
            return None
        return p.TestnetPayment(
            network="testnet",
            action="heartbeat-and-pay",
            session=state.session,
            revision=self.vault.revision,
            commitment=beat.commitment,
            amount=state.amount,
            recipient=state.recipient,
            payer=state.payer,
            wallet=state.wallet,
            heartbeat=beat.minute,
            minute=beat.minute + (1 if beat.minute % 2 else -1),
        )

    async def next_review(self, deadline: float) -> tuple[p.TestnetPayment, str]:
        """One private SDK channel serializes renewals with explicit payment approval."""
        if self.approval is None:
            raise ValueError
        clock = asyncio.get_running_loop().time
        while not self.approval.done():
            if clock() >= deadline:
                raise TimeoutError
            if clock() >= self.due and (review := self.renewal()):
                self.due = clock() + 30
                return review, "renew"
            await asyncio.wait(
                [self.approval],
                timeout=min(1, max(0.05, self.due - clock())) if self.due > clock() else 1,
            )
        payment = self.approval.result()
        # A recently confirmed heartbeat may be reused for this same account.
        return payment, "pay" if self.latest and clock() < self.due else "approve"

    async def exchange(
        self, setup: p.TestnetSetup, writer: asyncio.StreamWriter, reader: asyncio.StreamReader
    ) -> None:
        deadline = asyncio.get_running_loop().time() + 1800
        command = ""
        payment = None
        previous = None
        state = self.state
        while True:
            raw = await asyncio.wait_for(reader.readline(), 150)
            message = EVENTS.validate_json(raw)
            if isinstance(message, Payer):
                if state.payer or not StrKey.is_valid_ed25519_public_key(message.payer):
                    raise ValueError
                state.payer = message.payer
                reply = json.dumps(
                    {
                        "commitment": setup.commitment,
                        "recipient": setup.recipient or message.payer,
                        "amount": setup.amount,
                    }
                )
            elif isinstance(message, Journal):
                if message.action == "heartbeat" and (not previous or previous.rule != 0):
                    raise ValueError
                if message.action == "payment" and (not previous or previous.rule != 1):
                    raise ValueError
                step = p.LedgerStep.model_validate(message.model_dump(exclude={"kind"}))
                if step.action == "heartbeat" and step.status == "SUCCESS" and step.hash:
                    now = self.vault.clock()
                    self.latest = p.Heartbeat(
                        lastAt=now,
                        nextAt=now + 30_000,
                        hash=step.hash,
                        windowSeconds=90,
                    )
                state.steps = [row for row in state.steps if row.action != step.action] + [step]
                continue
            elif isinstance(message, Ready):
                if (
                    not state.payer
                    or (
                        state.wallet
                        and (
                            state.wallet != message.wallet
                            or command != "renew"
                            or not self.confirmed("heartbeat")
                        )
                    )
                    or not self.approval
                    or not StrKey.is_valid_contract(message.wallet)
                    or not self.confirmed("deploy")
                    or not self.confirmed("fund")
                ):
                    raise ValueError
                state.wallet = message.wallet
                if state.phase == "creating":
                    state.phase = "funded"
                payment, command = await self.next_review(deadline)
                if command != "pay":
                    previous = None
                reply = command
            elif isinstance(message, Challenge):
                if not payment or (message.rule == 1 and not self.confirmed("heartbeat")):
                    raise ValueError
                if (command == "renew" and message.rule != 0) or (
                    command == "pay" and message.rule != 1
                ):
                    raise ValueError("Unexpected review rule")
                message.check(payment, previous)
                reply = await asyncio.to_thread(
                    self.vault.network_proof,
                    payment,
                    message.rule,
                    int(message.nonce),
                    message.expires,
                    message.digest,
                )
                previous = message
            elif isinstance(message, Failure):
                state.phase = "failed"
                if message.stage == "recipient lookup":
                    state.error = "Could not confirm this testnet account. Check the recipient and try again."
                else:
                    state.error = (
                        f"Testnet stopped during {message.stage}. "
                        "Check the listed hashes before starting again."
                    )
                return
            else:
                if not previous or previous.rule != 1 or not self.confirmed("payment"):
                    raise ValueError
                state.phase = "complete"
                return
            writer.write((reply + "\n").encode("ascii"))
            await writer.drain()

    def evidence(self, session: str) -> Response:
        state = self.state
        if state.phase != "complete" or state.session != session or not state.payer:
            raise HTTPException(
                404, "Finish the testnet payment to download the signed envelopes."
            )
        try:
            content = (self.root / ".cache" / "testnet" / f"{state.wallet}.json").read_bytes()
        except OSError:
            raise HTTPException(
                404, "The receipt is unavailable. Open the ledger links instead."
            ) from None
        return Response(
            content,
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="noha-testnet-{session}.json"',
                "X-Content-Type-Options": "nosniff",
            },
        )


def attach_testnet(app: FastAPI, vault: ReplayVault, root: Path) -> Testnet:
    session = Testnet(vault, root)
    vault.network_busy = lambda: session.state.phase in ("creating", "signing", "funded")
    router = APIRouter(prefix="/vault/testnet")

    @router.get("")
    async def read() -> p.TestnetState:
        return session.state

    router.post("/create")(session.create)
    router.post("/pay")(session.pay)
    router.get("/receipt/{session}")(session.evidence)
    app.include_router(router)
    return session

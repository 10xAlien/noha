"""Private child of smoke.mts. Public EEG replay only. No general-purpose signing RPC."""

import sys
from contextlib import redirect_stdout
from hmac import compare_digest

from noha.authentication import Denied, ReplayProbe
from noha.intent import testnet_digest
from noha.trial import controlled_replay
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    wallet: str
    payer: str
    nonce: str = Field(pattern=r"^(0|-?[1-9][0-9]{0,18})$")
    ledger: int = Field(gt=0)
    expires: int
    rule: int
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    def checked(self, payer: str, wallet: str | None, rule: int) -> bytes:
        """Refuse changed accounts, wrong order or a different V2 signature payload."""
        if (
            self.rule != rule
            or self.payer != payer
            or (wallet is not None and self.wallet != wallet)
            or self.expires != self.ledger + 12
        ):
            raise Denied
        expected = testnet_digest(self.wallet, payer, rule, int(self.nonce), self.expires)
        if not compare_digest(expected, bytes.fromhex(self.digest)):
            raise Denied
        return expected


def main(payer: str) -> None:
    with redirect_stdout(sys.stderr):
        experiment = controlled_replay()
    print(experiment.commitment.hex(), flush=True)
    wallet = None
    prior: Request | None = None
    for rule in (0, 1):
        line = sys.stdin.readline(1025)
        if not line.endswith("\n") or len(line) > 1024:
            raise Denied
        request = Request.model_validate_json(line)
        digest = request.checked(payer, wallet, rule)
        if prior and (prior.nonce == request.nonce or request.ledger < prior.ledger):
            raise Denied
        wallet, prior = request.wallet, request
        signed = experiment.approve(digest, replay=ReplayProbe(1, rule), heartbeat=rule == 0)
        print((signed.public_key + signed.signature).hex(), flush=True)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (Denied, ValidationError, ValueError, OSError, RuntimeError, IndexError):
        sys.exit("EEG testnet approval denied")

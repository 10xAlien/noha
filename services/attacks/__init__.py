"""Read-only, fixed public evidence. Importing this module never starts the EEG engine."""

from hashlib import sha256
from pathlib import Path
from typing import Literal

from noha import protocol as p
from pydantic import BaseModel, TypeAdapter

__all__ = ("UNTESTED", "load_controls")

_ROOT = Path(__file__).resolve().parents[2]
_REPORT = _ROOT / "ml/metrics/attacks.json"
_DEPLOYMENTS = _ROOT / "deployments"
_REPORT_PIN = "550ae5aae06d109c2f7701d8b00038183892dd480e3c0088bc676f49aede411d"
_PINS = {
    "expiry": "53466d829bf62aa13f00e909f3635b16d13e6a372864cd55f45af60a382717a9",
    "eeg": "4ccb2495ec512a6a658a5b3e2d32799bcaa4eeb2cc6e752189d18eec33340ad0",
}
_RECORDS = TypeAdapter(tuple[p.Attack, ...])
UNTESTED: tuple[p.Scenario, ...] = (
    "synthetic",
    "edited",
    "stolen_device",
    "fee_payer",
    "helper_leak",
    "signature_replay",
)


class Receipt(BaseModel):
    createdAt: int
    hash: str
    status: Literal["FAILED", "SUCCESS"]
    ledger: int


class _Archive(BaseModel):
    network: Literal["testnet"]
    receipts: dict[str, Receipt]


def _read(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 16_384:
        raise ValueError("Missing or invalid controls evidence")
    return path.read_bytes()


def _archive(name: Literal["expiry", "eeg"]) -> dict[str, Receipt]:
    raw = _read(_DEPLOYMENTS / f"{name}.json")
    if sha256(raw).hexdigest() != _PINS[name]:
        raise ValueError("Unrecognized testnet archive")
    return _Archive.model_validate_json(raw, strict=True).receipts


def _check_interval(
    start: Receipt, end: Receipt, seconds: int, status: Literal["FAILED", "SUCCESS"]
) -> None:
    if (
        start.status != "SUCCESS"
        or end.status != status
        or start.ledger >= end.ledger
        or end.createdAt - start.createdAt != seconds
    ):
        raise ValueError("Inconsistent historical transaction result")


def audited_receipts() -> tuple[dict[str, Receipt], dict[str, Receipt]]:
    """Check archive identity and known successful heartbeat-to-transaction intervals."""
    expiry = _archive("expiry")
    eeg = _archive("eeg")
    _check_interval(expiry["heartbeat"], expiry["invalidSignature"], 10, "FAILED")
    _check_interval(expiry["heartbeat"], expiry["expired"], 100, "FAILED")
    _check_interval(expiry["renewal"], expiry["restored"], 5, "SUCCESS")
    _check_interval(eeg["heartbeat"], eeg["payment"], 5, "SUCCESS")
    return expiry, eeg


def load_controls() -> tuple[p.Attack, ...]:
    """Return fresh historical records, () if absent, or fail closed for altered evidence."""
    if not _REPORT.exists() and not _REPORT.is_symlink():
        return ()
    raw = _read(_REPORT)
    # A pin on the complete aggregate allowlists every field and rejects duplicate keys,
    # unreviewed steps, additional text, altered outcomes and partial reports.
    if sha256(raw).hexdigest() != _REPORT_PIN:
        raise ValueError("Unrecognized controls report")
    audited_receipts()
    return _RECORDS.validate_json(raw)

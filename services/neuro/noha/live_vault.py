"""Opt-in encrypted enrollment for one local headset owner. Never save a proof."""

import argparse
import os
from hashlib import sha256
from pathlib import Path
from secrets import compare_digest
from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .alertness import WEARABLE
from .encoder import DIMENSIONS, MODEL
from .live import LiveError
from .matching import ENROLL
from .vault.projection import HELPER_SIZE
from .vault.session_store import SessionStore, SessionStoreError

_UNAVAILABLE = "Saved enrollment unavailable. Check the vault directory and Mac Keychain."


def configured_store() -> SessionStore | None:
    """Construct an inert adapter. Keychain access waits for consent or explicit deletion."""
    directory = os.environ.get("NOHA_LIVE_VAULT_DIR")
    if directory is None:
        return None
    try:
        return SessionStore(Path(directory) / "live-v1")
    except SessionStoreError:
        raise LiveError("Set NOHA_LIVE_VAULT_DIR to a private absolute directory.") from None


def binding(profile: str) -> str:
    """Require the same sensor montage, sampling rate and calibrated model files."""
    digest = sha256(b"noha/live-enrollment/v1\0" + profile.encode("ascii"))
    for model in (MODEL, WEARABLE):
        digest.update(sha256(model.read_bytes()).digest())
    return digest.hexdigest()


class Saved(BaseModel):
    """Private payload inside the Keychain-backed authenticated envelope."""

    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        allow_inf_nan=False,
        ser_json_bytes="base64",
        val_json_bytes="base64",
        frozen=True,
    )
    version: Literal["noha/live-enrollment/v1"]
    binding: str = Field(pattern=r"^[0-9a-f]{64}$")
    device: bytes = Field(min_length=32, max_length=32, repr=False)
    commitment: bytes = Field(min_length=32, max_length=32)
    sealed: bytes = Field(min_length=HELPER_SIZE + 88, max_length=HELPER_SIZE + 88, repr=False)
    template: list[float] = Field(min_length=DIMENSIONS, max_length=DIMENSIONS, repr=False)
    blocks: list[bytes] = Field(min_length=2 * ENROLL, max_length=2 * ENROLL, repr=False)

    @classmethod
    def read(cls, store: SessionStore) -> "Saved | None":
        try:
            payload = store.load()
            if payload is None:
                return None
            saved = cls.model_validate_json(payload)
            if (
                not np.isclose(np.linalg.norm(saved.template), 1)
                or len(set(saved.blocks)) != len(saved.blocks)
                or any(len(tag) != 32 for tag in saved.blocks)
            ):
                raise LiveError(_UNAVAILABLE)
            return saved
        except (SessionStoreError, ValidationError):
            raise LiveError(_UNAVAILABLE) from None

    def write(self, store: SessionStore) -> None:
        try:
            # Recheck before publishing. A second process may have enrolled while we
            # collected the minute of EEG. SessionStore also compares versions on save.
            if store.load() is not None:
                raise LiveError("Saved enrollment changed. Reconnect.")
            store.save(self.model_dump_json().encode())
        except SessionStoreError:
            raise LiveError(_UNAVAILABLE) from None


def erase(store: SessionStore, commitment: str) -> None:
    """Clear only a matching enrollment. SessionStore checks the version again on erase."""
    saved = Saved.read(store)
    if (
        not saved
        or not commitment.isascii()
        or not compare_digest(saved.commitment.hex(), commitment)
    ):
        raise LiveError("The enrollment commitment does not match.")
    try:
        store.erase()
    except SessionStoreError:
        raise LiveError(_UNAVAILABLE) from None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Erase a saved local headset enrollment.")
    parser.add_argument("--erase", metavar="FULL_COMMITMENT", required=True)
    args = parser.parse_args()
    try:
        target = configured_store()
        if target is None:
            raise LiveError("Set NOHA_LIVE_VAULT_DIR before erasing an enrollment.")
        erase(target, args.erase)
    except LiveError as exc:
        raise SystemExit(str(exc)) from None
    print("Local headset enrollment erased.")

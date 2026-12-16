"""Disposable gate for a testnet-only integration test. No credentials or EEG on disk."""

import sys
from secrets import token_bytes

import numpy as np
from noha.vault.gate import Credential, UnlockError


def main() -> None:
    # Synthetic samples isolate the cryptographic integration from recognition accuracy.
    random = np.random.default_rng(17)
    center = random.normal(size=64)
    device = token_bytes(32)
    sessions = center + 0.05 * random.normal(size=(3, 64))
    gate = Credential.enroll(sessions, device)
    try:
        gate.sign(random.normal(size=64), device, token_bytes(32))
    except UnlockError:
        pass
    else:
        raise RuntimeError("Synthetic negative control was accepted")
    print(gate.commitment.hex(), flush=True)
    for _ in range(8):
        line = sys.stdin.readline(66)
        if not line:
            return
        sample = center + 0.05 * random.normal(size=64)
        signed = gate.sign(sample, device, bytes.fromhex(line.strip()))
        print((signed.public_key + signed.signature).hex(), flush=True)


if __name__ == "__main__":
    main()

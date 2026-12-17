"""Build the local wallet Wasm using only the cached and checksum-pinned Stellar CLI."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from proof_build import DIGESTS, ROOT, VERSION, target, verified_binary


def main() -> None:
    platform = target()
    cache = ROOT / ".cache" / "cli"
    archive = cache / f"stellar-cli-{VERSION}-{platform}.tar.gz"
    if not archive.is_file():
        raise SystemExit(f"Offline build requires the pinned Stellar CLI archive at {archive}")
    with TemporaryDirectory(dir=cache) as folder:
        binary = Path(folder) / "stellar"
        verified_binary(archive, DIGESTS[platform], binary)
        subprocess.run(
            [binary, "contract", "build", "--locked"],
            cwd=ROOT / "contracts",
            env={**os.environ, "CARGO_NET_OFFLINE": "true", "STELLAR_NO_UPDATE_CHECK": "1"},
            check=True,
        )


if __name__ == "__main__":
    main()

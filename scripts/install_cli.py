"""Install the pinned Stellar CLI for a Linux demo image."""

from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from proof_build import DIGESTS, VERSION, target, verified_binary

machine = target()
name = f"stellar-cli-{VERSION}-{machine}.tar.gz"
url = f"https://github.com/stellar/stellar-cli/releases/download/v{VERSION}/{name}"
with TemporaryDirectory() as temp:
    archive = Path(temp) / name
    for attempt in range(3):
        try:
            with urlopen(url, timeout=120) as response:
                archive.write_bytes(response.read(100 * 1024 * 1024))
            break
        except OSError:
            if attempt == 2:
                raise SystemExit(
                    "Cannot get Stellar CLI. Check GitHub access and rebuild."
                ) from None
    verified_binary(archive, DIGESTS[machine], Path("/usr/local/bin/stellar"))

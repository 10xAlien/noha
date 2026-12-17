"""Build local proof Wasm with an explicit CLI or an integrity-checked release."""

import os
import platform
import subprocess
import tarfile
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
VERSION = "30.0.1"
# https://api.github.com/repos/stellar/stellar-cli/releases/tags/v30.0.1
DIGESTS = {
    "aarch64-apple-darwin": "53e126c7be4ec096809a44cececdc7dee5131f261f3c8b85bdafb98053556d55",
    "x86_64-apple-darwin": "46a11bfaa1dce67f75f024594aaea04ee69c50407ea5663891e52fa107568acf",
    "aarch64-unknown-linux-gnu": "145785bb4bfd9711a7af1b4cf13a38ae31034421401a5fed061be35baf01373a",
    "x86_64-unknown-linux-gnu": "48c70074020e09af0a3ebbd2bf62d53c9aec47935e49a112d3cd90fb4e37658f",
}


def target() -> str:
    cpu = platform.machine().replace("arm64", "aarch64")
    system = {"Linux": "unknown-linux-gnu", "Darwin": "apple-darwin"}.get(platform.system())
    triplet = f"{cpu}-{system}"
    if triplet not in DIGESTS:
        raise SystemExit("Set STELLAR to the absolute path of Stellar CLI 30.0.1.")
    return triplet


def verified_binary(archive: Path, expected: str, output: Path) -> None:
    """Verify before parsing. Copy one regular file with a fixed name and permissions."""
    with archive.open("rb") as data:
        digest = sha256()
        for chunk in iter(lambda: data.read(1024 * 1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError("Stellar CLI checksum mismatch")
        data.seek(0)
        with tarfile.open(fileobj=data, mode="r:gz") as package:
            member = package.getmember("stellar")
            if not member.isfile() or not 0 < member.size <= 256 * 1024 * 1024:
                raise ValueError("Invalid Stellar CLI archive")
            binary = package.extractfile(member)
            if binary is None:
                raise ValueError("Missing Stellar executable")
            with output.open("xb") as dest:
                for chunk in iter(lambda: binary.read(1024 * 1024), b""):
                    dest.write(chunk)
            output.chmod(0o700)


def build(cli: str) -> None:
    subprocess.run([cli, "contract", "build", "--locked"], cwd=ROOT / "contracts", check=True)


def main() -> None:
    if cli := os.environ.get("STELLAR"):
        build(cli)
        return
    machine = target()
    name = f"stellar-cli-{VERSION}-{machine}.tar.gz"
    cache = ROOT / ".cache" / "cli"
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    archive = cache / name
    with TemporaryDirectory(dir=cache) as temporary:
        binary = Path(temporary) / "stellar"
        if not archive.exists():
            download = Path(temporary) / name
            url = f"https://github.com/stellar/stellar-cli/releases/download/v{VERSION}/{name}"
            subprocess.run(
                [
                    "curl",
                    "-fLsS",
                    "--proto",
                    "=https",
                    "--retry",
                    "3",
                    "--max-time",
                    "180",
                    "-o",
                    download,
                    url,
                ],
                check=True,
            )
            verified_binary(download, DIGESTS[machine], binary)
            download.replace(archive)
        else:
            verified_binary(archive, DIGESTS[machine], binary)
        build(str(binary))


if __name__ == "__main__":
    main()

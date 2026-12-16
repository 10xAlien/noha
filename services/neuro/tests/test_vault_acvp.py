"""NIST ACVP-Server v1.1.0.44, external pure ML-DSA-44 cases only."""

import json
import sys
from hashlib import sha256
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA44PrivateKey, MLDSA44PublicKey

FIXTURE = Path(__file__).with_name("acvp-mldsa44.bin")
HASHES = {
    "keyGen": "d4f2771fcb883f8cb77503b6e10416b0e2d4f7c20f5cd4998fa387a3b8ac9c8c",
    "sigGen": "ba88872cab864233a00a440bd8702fc6592ab28c46f556d608c82e36a6b0d3b6",
    "sigVer": "4854f7925098fab1a5d934ad9d18c7173588257fded326749977630d5fe9173a",
}


def test_published_signature() -> None:
    """Check sigGen group 1, case 6 offline using only public vector fields."""
    raw = FIXTURE.read_bytes()
    assert sha256(raw).hexdigest() == (
        "b1876b0811d84580c191e7cc8e214680c45561ba575b725420cb16bca7ba89c4"
    )
    public = MLDSA44PublicKey.from_public_bytes(raw[:1312])
    public.verify(raw[1550:], raw[1312:1313], raw[1313:1550])


def check_acvp(directory: Path) -> None:
    """Use local, checksum-pinned NIST vectors. Never copy private inputs into git."""
    for mode, checksum in HASHES.items():
        raw = (directory / f"{mode}.json").read_bytes()
        if sha256(raw).hexdigest() != checksum:
            raise ValueError(f"Unexpected NIST vector file for {mode}")
        count = 0
        for group in json.loads(raw)["testGroups"]:
            if (
                group["parameterSet"] != "ML-DSA-44"
                or group.get("signatureInterface", "external") != "external"
                or group.get("preHash", "pure") != "pure"
            ):
                continue
            for case in group["tests"]:
                count += 1
                pk = bytes.fromhex(case["pk"])
                if mode == "keyGen":
                    key = MLDSA44PrivateKey.from_seed_bytes(bytes.fromhex(case["seed"]))
                    passed = key.public_key().public_bytes_raw() == pk
                else:
                    message = bytes.fromhex(case["message"])
                    context = bytes.fromhex(case["context"])
                    signature = bytes.fromhex(case["signature"])
                    if (
                        mode == "sigGen"
                        and case["tcId"] == 6
                        and pk + message + context + signature != FIXTURE.read_bytes()
                    ):
                        raise ValueError("Offline fixture differs from NIST")
                    try:
                        MLDSA44PublicKey.from_public_bytes(pk).verify(
                            signature, message, context
                        )
                        passed = True
                    except InvalidSignature:
                        passed = False
                if passed != case.get("testPassed", True):
                    raise ValueError(f"Unexpected {mode} result on case {case['tcId']}")
        print(f"ML-DSA-44 {mode}: {count} cases matched")


if __name__ == "__main__":
    check_acvp(Path(sys.argv[1]))

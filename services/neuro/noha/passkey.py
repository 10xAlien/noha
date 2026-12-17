"""Optional localhost WebAuthn enrollment and payment assertions for replay."""

from hashlib import sha256

from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers.cose import COSEAlgorithmIdentifier
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from .protocol import Wire

ORIGIN = "http://localhost:3000"
RP = "localhost"
REQUIRED = UserVerificationRequirement.REQUIRED
ALGORITHMS = [COSEAlgorithmIdentifier.ECDSA_SHA_256]


def creation(commitment: str, challenge: bytes) -> str:
    return options_to_json(
        generate_registration_options(
            rp_id=RP,
            rp_name="Noha local vault",
            user_name=f"Noha {commitment[:12]}",
            user_id=bytes.fromhex(commitment),
            challenge=challenge,
            supported_pub_key_algs=ALGORITHMS,
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.PREFERRED, user_verification=REQUIRED
            ),
        )
    )


class Passkey(Wire):
    credential: str
    key: str
    counter: int

    @classmethod
    def register(cls, response: str, challenge: bytes) -> "Passkey":
        verified = verify_registration_response(
            credential=response,
            expected_challenge=challenge,
            expected_rp_id=RP,
            expected_origin=ORIGIN,
            require_user_verification=True,
            supported_pub_key_algs=ALGORITHMS,
        )
        return cls(
            credential=verified.credential_id.hex(),
            key=verified.credential_public_key.hex(),
            counter=verified.sign_count,
        )

    def fingerprint(self) -> str:
        return sha256(bytes.fromhex(self.key)).hexdigest()

    def options(self, digest: bytes) -> str:
        return options_to_json(
            generate_authentication_options(
                rp_id=RP,
                challenge=digest,
                user_verification=REQUIRED,
                allow_credentials=[
                    PublicKeyCredentialDescriptor(id=bytes.fromhex(self.credential))
                ],
            )
        )

    def check(self, response: str, digest: bytes) -> None:
        verified = verify_authentication_response(
            credential=response,
            expected_challenge=digest,
            expected_rp_id=RP,
            expected_origin=ORIGIN,
            require_user_verification=True,
            credential_public_key=bytes.fromhex(self.key),
            credential_current_sign_count=self.counter,
        )
        if verified.credential_id.hex() != self.credential:
            raise ValueError("Credential changed")
        self.counter = verified.new_sign_count


class Assertion(Wire):
    publicKey: str
    response: str

    def verify(self, expected: str, digest: bytes) -> None:
        key = bytes.fromhex(self.publicKey)
        if sha256(key).hexdigest() != expected:
            raise ValueError("Passkey changed")
        verify_authentication_response(
            credential=self.response,
            expected_challenge=digest,
            expected_rp_id=RP,
            expected_origin=ORIGIN,
            require_user_verification=True,
            credential_public_key=key,
            credential_current_sign_count=0,
        )

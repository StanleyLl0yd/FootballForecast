"""Narrow offline direct-issuer candidate; no historical trust is established."""
import re
from dataclasses import dataclass, field, fields
from datetime import UTC, datetime
from hashlib import sha256
from typing import NoReturn

from cryptography import x509
from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, ExtensionOID, SignatureAlgorithmOID

from football_forecast.data.contracts import DataError
from football_forecast.evaluation import m4_rfc3161_response_candidate as _response
from football_forecast.evaluation.m4_rfc3161_cms_candidate import (
    UntrustedTimestampCmsCandidate,
    inspect_untrusted_timestamp_cms,
)


@dataclass(frozen=True, slots=True)
class UntrustedTimestampDirectIssuerCandidate(UntrustedTimestampCmsCandidate):
    supplied_root_sha256: str
    claimed_pin_start: datetime
    claimed_pin_end: datetime
    direct_issuer_profile_matches: bool = field(default=True, init=False)
    historical_trust_verified: bool = field(default=False, init=False)
    revocation_verified: bool = field(default=False, init=False)


def _deny() -> NoReturn:
    raise DataError("M4-A6 offline direct issuer candidate refused")


def _certificate(der: bytes) -> tuple[x509.Certificate, rsa.RSAPublicKey]:
    if type(der) is not bytes or not 1 <= len(der) <= 32768:
        _deny()
    cert = x509.load_der_x509_certificate(der)
    if (
        cert.public_bytes(serialization.Encoding.DER) != der
        or cert.version != x509.Version.v3
        or cert.signature_algorithm_oid != SignatureAlgorithmOID.RSA_WITH_SHA256
        or not isinstance(cert.signature_algorithm_parameters, padding.PKCS1v15)
        or cert.public_key_algorithm_oid.dotted_string != "1.2.840.113549.1.1.1"
        or not cert.subject
    ):
        _deny()
    key = cert.public_key()
    if not isinstance(key, rsa.RSAPublicKey) or not 2048 <= key.key_size <= 4096:
        _deny()
    return cert, key


def _profile(cert: x509.Certificate, *, root: bool) -> None:
    # Deliberately refuse all other extensions until their semantics are reviewed.
    expected = {ExtensionOID.BASIC_CONSTRAINTS, ExtensionOID.KEY_USAGE}
    if not root:
        expected.add(ExtensionOID.EXTENDED_KEY_USAGE)
    if {extension.oid for extension in cert.extensions} != expected:
        _deny()
    bc = cert.extensions.get_extension_for_oid(ExtensionOID.BASIC_CONSTRAINTS)
    ku = cert.extensions.get_extension_for_oid(ExtensionOID.KEY_USAGE)
    if not bc.critical or not ku.critical or bc.value.ca != root:
        _deny()
    usage = ku.value
    if usage.key_encipherment or usage.data_encipherment or usage.key_agreement:
        _deny()
    if root:
        if not usage.key_cert_sign or usage.digital_signature or usage.content_commitment:
            _deny()
    else:
        eku = cert.extensions.get_extension_for_oid(ExtensionOID.EXTENDED_KEY_USAGE)
        if (
            not eku.critical or list(eku.value) != [ExtendedKeyUsageOID.TIME_STAMPING]
            or usage.key_cert_sign or usage.crl_sign
            or not (usage.digital_signature or usage.content_commitment)
        ):
            _deny()


def inspect_untrusted_timestamp_direct_issuer(
    response_der: bytes,
    request_der: bytes,
    record_sha256: str,
    archiver_id: str,
    archiver_public_key: bytes,
    archiver_signature: bytes,
    *,
    policy_oid: str,
    nonce: bytes,
    supplied_root_der: bytes,
    supplied_root_sha256: str,
    claimed_pin_start: datetime,
    claimed_pin_end: datetime,
) -> UntrustedTimestampDirectIssuerCandidate:
    """Recheck CMS and a restricted direct leaf/root profile, entirely offline.

    The caller-supplied root, pin and window have no independent provenance.
    Even matching all checks cannot establish trust, revocation or a receipt.
    """
    if (
        type(supplied_root_der) is not bytes or not 1 <= len(supplied_root_der) <= 32768
        or type(supplied_root_sha256) is not str
        or not re.fullmatch(r"[0-9a-f]{64}", supplied_root_sha256)
        or sha256(supplied_root_der).hexdigest() != supplied_root_sha256
        or type(claimed_pin_start) is not datetime or claimed_pin_start.tzinfo is not UTC
        or type(claimed_pin_end) is not datetime or claimed_pin_end.tzinfo is not UTC
        or claimed_pin_start >= claimed_pin_end
    ):
        _deny()
    cms = inspect_untrusted_timestamp_cms(
        response_der, request_der, record_sha256, archiver_id,
        archiver_public_key, archiver_signature, policy_oid=policy_oid, nonce=nonce,
    )
    _, embedded, _ = _response._extract_cms_parts(response_der)
    # No path building, intermediates, unrelated certificates or root selection
    # from the token. An optional exact copy of the external root is harmless.
    if (
        cms.signer_certificate_der == supplied_root_der
        or set(embedded) - {cms.signer_certificate_der, supplied_root_der}
    ):
        _deny()
    try:
        leaf, leaf_key = _certificate(cms.signer_certificate_der)
        root, root_key = _certificate(supplied_root_der)
        _profile(root, root=True)
        _profile(leaf, root=False)
        if (
            root.issuer.public_bytes() != root.subject.public_bytes()
            or leaf.issuer.public_bytes() != root.subject.public_bytes()
            or leaf.subject.public_bytes() == root.subject.public_bytes()
            or leaf_key.public_numbers() == root_key.public_numbers()
        ):
            _deny()
        root.verify_directly_issued_by(root)
        leaf.verify_directly_issued_by(root)
        # Cover the full signed genTime +/- claimed accuracy, not the midpoint.
        for start, end in (
            (root.not_valid_before_utc, root.not_valid_after_utc),
            (leaf.not_valid_before_utc, leaf.not_valid_after_utc),
            (claimed_pin_start, claimed_pin_end),
        ):
            if not start <= cms.claimed_earliest <= cms.claimed_latest <= end:
                _deny()
    except (
        ValueError, TypeError, UnsupportedAlgorithm, InvalidSignature,
        x509.DuplicateExtension, x509.ExtensionNotFound,
    ):
        _deny()
    return UntrustedTimestampDirectIssuerCandidate(
        **{f.name: getattr(cms, f.name) for f in fields(cms) if f.init},
        supplied_root_sha256=supplied_root_sha256,
        claimed_pin_start=claimed_pin_start,
        claimed_pin_end=claimed_pin_end,
    )

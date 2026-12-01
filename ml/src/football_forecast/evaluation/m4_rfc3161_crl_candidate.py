"""Restricted offline direct CRL evidence, not historical revocation validation."""
import re
from dataclasses import dataclass, field, fields
from datetime import datetime, timedelta
from hashlib import sha256
from typing import NoReturn

from cryptography import x509
from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import ExtensionOID, SignatureAlgorithmOID

from football_forecast.data.contracts import DataError
from football_forecast.evaluation import m4_rfc3161_response_candidate as _response
from football_forecast.evaluation.m4_rfc3161_direct_issuer_candidate import (
    UntrustedTimestampDirectIssuerCandidate,
    inspect_untrusted_timestamp_direct_issuer,
)

_MAX_CRL_BYTES = 128 * 1024
_MAX_ENTRIES = 1024
_MAX_UPDATE_INTERVAL = timedelta(days=7)
_RSA_SHA256 = bytes.fromhex("06092a864886f70d01010b0500")


@dataclass(frozen=True, slots=True)
class UntrustedTimestampCrlCandidate(UntrustedTimestampDirectIssuerCandidate):
    supplied_crl_sha256: str
    claimed_crl_number: int
    claimed_crl_this_update: datetime
    claimed_crl_next_update: datetime
    leaf_serial_absent_from_supplied_crl: bool = field(default=True, init=False)


def _deny() -> NoReturn:
    raise DataError("M4-A6 offline direct CRL candidate refused")


def _crl_frame(der: bytes) -> None:
    # v2 only; both signature AlgorithmIdentifiers must be exact and equal.
    outer = _response._Reader(der)
    envelope = outer.child(0x30)
    outer.end()
    tbs = envelope.child(0x30)
    if tbs.integer() != 1 or tbs.take(0x30) != _RSA_SHA256:
        _deny()
    if envelope.take(0x30) != _RSA_SHA256:
        _deny()
    signature_bits = envelope.take(0x03)
    if not signature_bits or signature_bits[0] != 0:
        _deny()
    envelope.end()


def inspect_untrusted_timestamp_crl(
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
    supplied_crl_der: bytes,
    supplied_crl_sha256: str,
) -> UntrustedTimestampCrlCandidate:
    """Check one supplied direct, unpartitioned CRL against the same CMS signer.

    No independently controlled archive, latest CRL, trusted retrieval clock,
    historical completeness, root trust or revocation status is established.
    A matching result must never authorize receipt verification or settlement.
    """
    if (
        type(supplied_crl_der) is not bytes
        or not 1 <= len(supplied_crl_der) <= _MAX_CRL_BYTES
        or type(supplied_crl_sha256) is not str
        or not re.fullmatch(r"[0-9a-f]{64}", supplied_crl_sha256)
        or sha256(supplied_crl_der).hexdigest() != supplied_crl_sha256
    ):
        _deny()
    _crl_frame(supplied_crl_der)
    direct = inspect_untrusted_timestamp_direct_issuer(
        response_der, request_der, record_sha256, archiver_id,
        archiver_public_key, archiver_signature,
        policy_oid=policy_oid, nonce=nonce,
        supplied_root_der=supplied_root_der, supplied_root_sha256=supplied_root_sha256,
        claimed_pin_start=claimed_pin_start, claimed_pin_end=claimed_pin_end,
    )
    try:
        root = x509.load_der_x509_certificate(supplied_root_der)
        leaf = x509.load_der_x509_certificate(direct.signer_certificate_der)
        root_key = root.public_key()
        if (
            not isinstance(root_key, rsa.RSAPublicKey)
            or not root.extensions.get_extension_for_oid(ExtensionOID.KEY_USAGE).value.crl_sign
            or root.serial_number == leaf.serial_number
        ):
            _deny()
        crl = x509.load_der_x509_crl(supplied_crl_der)
        if (
            crl.public_bytes(serialization.Encoding.DER) != supplied_crl_der
            or crl.issuer.public_bytes() != root.subject.public_bytes()
            or crl.signature_algorithm_oid != SignatureAlgorithmOID.RSA_WITH_SHA256
            or not isinstance(crl.signature_algorithm_parameters, padding.PKCS1v15)
            or len(crl.signature) != (root_key.key_size + 7) // 8
            or not crl.is_signature_valid(root_key)
            or len(crl) > _MAX_ENTRIES
        ):
            _deny()
        # No delta, indirect, distribution-point, reason partition or unknown
        # extensions. Only the deliberately limited complete-CRL profile.
        if {ext.oid for ext in crl.extensions} != {
            ExtensionOID.AUTHORITY_KEY_IDENTIFIER, ExtensionOID.CRL_NUMBER,
        }:
            _deny()
        aki = crl.extensions.get_extension_for_oid(ExtensionOID.AUTHORITY_KEY_IDENTIFIER)
        number = crl.extensions.get_extension_for_oid(ExtensionOID.CRL_NUMBER)
        if (
            aki.critical or number.critical
            or aki.value != x509.AuthorityKeyIdentifier.from_issuer_public_key(root_key)
            or not 1 <= number.value.crl_number.bit_length() <= 159
            or number.value.crl_number <= 0
        ):
            _deny()
        start = crl.last_update_utc
        end = crl.next_update_utc
        # nextUpdate is exclusive. Refuse wide or partly covered windows.
        if (
            end is None or not start < end
            or end - start > _MAX_UPDATE_INTERVAL
            or not start <= direct.claimed_earliest <= direct.claimed_latest < end
            or not root.not_valid_before_utc <= start < end <= root.not_valid_after_utc
            or not claimed_pin_start <= start < end <= claimed_pin_end
        ):
            _deny()
        seen: set[int] = set()
        for entry in crl:
            serial = entry.serial_number
            if (
                serial <= 0 or serial.bit_length() > 159 or serial in seen
                or serial in (leaf.serial_number, root.serial_number)
                or len(entry.extensions) != 0 or entry.revocation_date_utc > start
            ):
                _deny()
            seen.add(serial)
    except (
        ValueError, TypeError, UnsupportedAlgorithm, InvalidSignature,
        x509.DuplicateExtension, x509.ExtensionNotFound,
    ):
        _deny()
    return UntrustedTimestampCrlCandidate(
        **{f.name: getattr(direct, f.name) for f in fields(direct) if f.init},
        supplied_crl_sha256=supplied_crl_sha256,
        claimed_crl_number=number.value.crl_number,
        claimed_crl_this_update=start,
        claimed_crl_next_update=end,
    )

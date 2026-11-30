"""Offline RFC 3161 request preparation; no TSA selection, trust or transport.

This restricted DER encoder emits only version 1, SHA-256, an explicit
caller-selected policy, a supplied 128-bit nonce and certReq TRUE. It is
not an ASN.1 response parser, CMS verifier, or operational archive.
"""
import re
from dataclasses import dataclass, field
from hashlib import sha256

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_historical_receipt_candidate import (
    proposed_archiver_statement,
)

_IMPRINT_DOMAIN = b"ff-m4-a6-rfc3161-archive-imprint-v1\x00"
# DER AlgorithmIdentifier: id-sha256, parameters absent.
_SHA256_ALGORITHM = bytes.fromhex("300b0609608648016503040201")
_OID = re.compile(r"(?:0|[1-9][0-9]{0,9})(?:\.(?:0|[1-9][0-9]{0,9})){1,15}")


@dataclass(frozen=True, slots=True)
class UntrustedTimestampRequestCandidate:
    record_sha256: str
    request_der: bytes = field(repr=False)
    request_sha256: str
    message_imprint_sha256: str
    policy_oid: str
    nonce: bytes = field(repr=False)
    tsa_approved: bool = field(default=False, init=False)
    timestamp_requested: bool = field(default=False, init=False)
    timestamp_verified: bool = field(default=False, init=False)
    archive_anchored: bool = field(default=False, init=False)
    historical_receipt_verified: bool = field(default=False, init=False)
    issuer_authenticated: bool = field(default=False, init=False)
    original_verification_attested: bool = field(default=False, init=False)
    kdk_clearance_attested: bool = field(default=False, init=False)
    settlement_authorized: bool = field(default=False, init=False)
    scoring_authorized: bool = field(default=False, init=False)
    model_approved: bool = field(default=False, init=False)
    publication_authorized: bool = field(default=False, init=False)
    holdout_2025_26_read: bool = field(default=False, init=False)


def _deny() -> None:
    raise DataError("M4-A6 offline timestamp request refused")


def _tlv(tag: int, value: bytes) -> bytes:
    # All fields in this profile are bounded to a single long-form octet.
    length = len(value)
    if length > 255:
        _deny()
    encoded_length = bytes([length]) if length < 128 else bytes([0x81, length])
    return bytes([tag]) + encoded_length + value


def _positive_integer(value: int) -> bytes:
    raw = value.to_bytes(max(1, (value.bit_length() + 7) // 8), "big")
    if raw[0] & 0x80:
        raw = b"\x00" + raw
    return _tlv(0x02, raw)


def _base128(value: int) -> bytes:
    parts = [value & 0x7f]
    value >>= 7
    while value:
        parts.append(0x80 | (value & 0x7f))
        value >>= 7
    return bytes(reversed(parts))


def _policy_der(value: str) -> bytes:
    if type(value) is not str or len(value) > 128 or not _OID.fullmatch(value):
        _deny()
    arcs = [int(part) for part in value.split(".")]
    if (
        arcs[0] > 2
        or (arcs[0] < 2 and arcs[1] > 39)
        or any(arc > 2**32 - 1 for arc in arcs)
    ):
        _deny()
    return _tlv(0x06, b"".join(
        _base128(arc) for arc in (40 * arcs[0] + arcs[1], *arcs[2:])
    ))


def prepare_untrusted_timestamp_request(
    record_sha256: str,
    archiver_id: str,
    archiver_public_key: bytes,
    archiver_signature: bytes,
    *,
    policy_oid: str,
    nonce: bytes,
) -> UntrustedTimestampRequestCandidate:
    """Bind the complete signed archive assertion, not a bare body digest.

    The supplied archiver key and policy are unapproved. The caller must
    ultimately generate a fresh CSPRNG nonce and use an independently
    reviewed policy; syntactic checks do not prove either requirement.
    No token/body/manifest, endpoint, wall clock or network input is used.
    """
    if (
        type(archiver_signature) is not bytes
        or len(archiver_signature) != 64
        or type(nonce) is not bytes
        or len(nonce) != 16
        or not any(nonce)
    ):
        _deny()
    policy = _policy_der(policy_oid)
    statement = proposed_archiver_statement(
        record_sha256, archiver_id, archiver_public_key,
    )
    try:
        Ed25519PublicKey.from_public_bytes(archiver_public_key).verify(
            archiver_signature, statement,
        )
    except (InvalidSignature, ValueError):
        _deny()
    imprint = sha256(
        _IMPRINT_DOMAIN + len(statement).to_bytes(4, "big") + statement + archiver_signature
    ).digest()
    request = _tlv(
        0x30,
        _positive_integer(1)
        + _tlv(0x30, _SHA256_ALGORITHM + _tlv(0x04, imprint))
        + policy
        + _positive_integer(int.from_bytes(nonce, "big"))
        + b"\x01\x01\xff",
    )
    return UntrustedTimestampRequestCandidate(
        record_sha256, request, sha256(request).hexdigest(),
        imprint.hex(), policy_oid, nonce,
    )

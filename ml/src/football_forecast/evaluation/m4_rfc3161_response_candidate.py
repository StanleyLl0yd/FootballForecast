"""Restricted offline RFC 3161 response claims, never timestamp verification.

Only the traversed response/CMS envelope and TSTInfo are parsed. Certificate
and SignerInfo bodies remain opaque; no cryptographic CMS or trust validation.
"""
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import NoReturn

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_rfc3161_request_candidate import (
    prepare_untrusted_timestamp_request,
)

_MAX_RESPONSE_BYTES = 128 * 1024
_SIGNED_DATA = bytes.fromhex("2a864886f70d010702")
_TST_INFO = bytes.fromhex("2a864886f70d0109100104")
_SHA256_OID = bytes.fromhex("0609608648016503040201")
_TIME = re.compile(rb"[0-9]{14}(?:\.[0-9]{0,5}[1-9])?Z")


@dataclass(frozen=True, slots=True)
class UntrustedTimestampResponseCandidate:
    record_sha256: str
    request_sha256: str
    response_sha256: str
    response_der: bytes = field(repr=False)
    tst_info_sha256: str
    claimed_policy_oid: str
    claimed_serial: int
    claimed_gen_time: datetime
    claimed_accuracy: timedelta
    claimed_earliest: datetime
    claimed_latest: datetime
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


def _deny() -> NoReturn:
    raise DataError("M4-A6 offline timestamp response refused")


class _Reader:
    """Bounded single-octet tags and minimal, definite DER lengths."""

    def __init__(self, value: bytes):
        self.value = value
        self.pos = 0

    def peek(self) -> int | None:
        return self.value[self.pos] if self.pos < len(self.value) else None

    def end(self) -> None:
        if self.pos != len(self.value):
            _deny()

    def take(self, tag: int) -> bytes:
        if self.peek() != tag or self.pos + 2 > len(self.value):
            _deny()
        length = self.value[self.pos + 1]
        self.pos += 2
        if length >= 128:
            count = length & 127
            if not 1 <= count <= 3 or self.pos + count > len(self.value):
                _deny()
            encoded = self.value[self.pos:self.pos + count]
            self.pos += count
            length = int.from_bytes(encoded, "big")
            if encoded[0] == 0 or length < 128:
                _deny()
        if length > len(self.value) - self.pos:
            _deny()
        value = self.value[self.pos:self.pos + length]
        self.pos += length
        return value

    def child(self, tag: int) -> "_Reader":
        return _Reader(self.take(tag))

    def integer(self, tag: int = 0x02, *, max_bytes: int = 4) -> int:
        value = self.take(tag)
        if (
            not 1 <= len(value) <= max_bytes + 1
            or value[0] & 128
            or (len(value) > 1 and value[0] == 0 and value[1] < 128)
        ):
            _deny()
        number = int.from_bytes(value, "big")
        if number.bit_length() > max_bytes * 8:
            _deny()
        return number


def _sha256_algorithm(reader: _Reader) -> None:
    # RFC 5754: recipients accept absent or NULL SHA-256 parameters.
    if reader.take(0x30) not in (_SHA256_OID, _SHA256_OID + b"\x05\x00"):
        _deny()


def _extract_cms_parts(response: bytes) -> tuple[bytes, tuple[bytes, ...], bytes]:
    outer = _Reader(response)
    envelope = outer.child(0x30)
    outer.end()  # Reject even a single trailing byte.
    status = envelope.child(0x30)
    if status.integer() != 0:
        _deny()
    status.end()  # Narrow profile: granted, without optional status fields.
    token = envelope.child(0x30)
    envelope.end()
    if token.take(0x06) != _SIGNED_DATA:
        _deny()
    explicit = token.child(0xa0)
    token.end()
    signed = explicit.child(0x30)
    explicit.end()
    if signed.integer() != 3:
        _deny()
    digests = signed.child(0x31)
    _sha256_algorithm(digests)
    digests.end()
    encap = signed.child(0x30)
    if encap.take(0x06) != _TST_INFO:
        _deny()
    content = encap.child(0xa0)
    encap.end()
    tst_info = content.take(0x04)
    content.end()
    # certReq TRUE: require ordinary certificate containers. The actual
    # certificate and signer bodies are opaque and NOT verified here.
    certs = signed.child(0xa0)
    certificates: list[bytes] = []
    while certs.peek() is not None:
        start = certs.pos
        if len(certificates) >= 8 or not certs.take(0x30):
            _deny()
        certificates.append(certs.value[start:certs.pos])
    if not certificates:
        _deny()
    # CRLs and other CMS variants are outside this first candidate profile.
    signers = signed.child(0x31)
    signer = signers.take(0x30)
    if not signer:
        _deny()
    signers.end()
    signed.end()
    return tst_info, tuple(certificates), signer


def _gen_time(value: bytes) -> datetime:
    if not _TIME.fullmatch(value):
        _deny()
    try:
        fraction = value[15:-1] if value[14:15] == b"." else b""
        return datetime(
            int(value[:4]), int(value[4:6]), int(value[6:8]),
            int(value[8:10]), int(value[10:12]), int(value[12:14]),
            int(fraction.ljust(6, b"0")), tzinfo=UTC,
        )
    except ValueError:
        _deny()


def _accuracy(reader: _Reader) -> timedelta:
    parts = reader.child(0x30)
    seconds = parts.integer() if parts.peek() == 0x02 else 0
    millis = parts.integer(0x80) if parts.peek() == 0x80 else None
    micros = parts.integer(0x81) if parts.peek() == 0x81 else None
    parts.end()
    if (
        seconds > 86400
        or (millis is not None and not 1 <= millis <= 999)
        or (micros is not None and not 1 <= micros <= 999)
        or not (seconds or millis or micros)
    ):
        _deny()
    return timedelta(seconds=seconds, milliseconds=millis or 0, microseconds=micros or 0)


def inspect_untrusted_timestamp_response(
    response_der: bytes,
    request_der: bytes,
    record_sha256: str,
    archiver_id: str,
    archiver_public_key: bytes,
    archiver_signature: bytes,
    *,
    policy_oid: str,
    nonce: bytes,
) -> UntrustedTimestampResponseCandidate:
    """Inspect untrusted claims against a rebuilt exact archive request.

    Neither a matching response nor its claimed accuracy proves a timestamp,
    TSA identity, trust, original verification, freshness, or any authority.
    """
    if (
        type(response_der) is not bytes
        or not 1 <= len(response_der) <= _MAX_RESPONSE_BYTES
        or type(request_der) is not bytes
        or not 1 <= len(request_der) <= 258
    ):
        _deny()
    request = prepare_untrusted_timestamp_request(
        record_sha256, archiver_id, archiver_public_key, archiver_signature,
        policy_oid=policy_oid, nonce=nonce,
    )
    if request_der != request.request_der:
        _deny()
    # Use the exact policy OID from the canonical rebuilt request.
    req = _Reader(request_der).child(0x30)
    req.integer()
    req.take(0x30)
    expected_policy = req.take(0x06)

    tst_info, _, _ = _extract_cms_parts(response_der)
    outer = _Reader(tst_info)
    info = outer.child(0x30)
    outer.end()
    if info.integer() != 1 or info.take(0x06) != expected_policy:
        _deny()
    imprint = info.child(0x30)
    _sha256_algorithm(imprint)
    if imprint.take(0x04) != bytes.fromhex(request.message_imprint_sha256):
        _deny()
    imprint.end()
    serial = info.integer(max_bytes=20)
    if serial == 0:
        _deny()
    gen_time = _gen_time(info.take(0x18))
    accuracy = _accuracy(info)  # Explicit positive claim required in this profile.
    if info.peek() == 0x01 and info.take(0x01) != b"\xff":
        _deny()  # DER omits the DEFAULT FALSE ordering value.
    if info.integer(max_bytes=16) != int.from_bytes(nonce, "big"):
        _deny()
    info.end()  # Optional tsa name/extensions are not in this narrow profile.
    try:
        earliest, latest = gen_time - accuracy, gen_time + accuracy
    except OverflowError:
        _deny()
    return UntrustedTimestampResponseCandidate(
        record_sha256, request.request_sha256, sha256(response_der).hexdigest(),
        response_der, sha256(tst_info).hexdigest(), policy_oid, serial,
        gen_time, accuracy, earliest, latest,
    )

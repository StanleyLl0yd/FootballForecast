"""Restricted offline CMS signature candidate, not a trusted timestamp.

Only the embedded signer certificate/key and exact signed bytes are matched.
No trust store, historical validity, EKU, revocation or authority is inferred.
"""
import re
from dataclasses import dataclass, field, fields
from datetime import datetime
from hashlib import sha256
from typing import NoReturn

from cryptography import x509
from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from football_forecast.data.contracts import DataError
from football_forecast.evaluation import m4_rfc3161_response_candidate as _response
from football_forecast.evaluation.m4_rfc3161_response_candidate import (
    UntrustedTimestampResponseCandidate,
)

_CONTENT_TYPE = bytes.fromhex("2a864886f70d010903")
_MESSAGE_DIGEST = bytes.fromhex("2a864886f70d010904")
_SIGNING_TIME = bytes.fromhex("2a864886f70d010905")
_SIGNING_CERT_V2 = bytes.fromhex("2a864886f70d010910022f")
_RSA_ALGORITHMS = (
    bytes.fromhex("06092a864886f70d0101010500"),
    bytes.fromhex("06092a864886f70d01010b0500"),
)


@dataclass(frozen=True, slots=True)
class UntrustedTimestampCmsCandidate(UntrustedTimestampResponseCandidate):
    signer_certificate_der: bytes = field(repr=False)
    signer_certificate_sha256: str
    signed_attrs_sha256: str
    cms_signature_matches_embedded_certificate: bool = field(default=True, init=False)


def _deny() -> NoReturn:
    raise DataError("M4-A6 offline CMS signature candidate refused")


def _tlv(tag: int, body: bytes) -> bytes:
    size = len(body)
    if size < 128:
        length = bytes([size])
    else:
        raw = size.to_bytes((size.bit_length() + 7) // 8, "big")
        length = bytes([128 | len(raw)]) + raw
    return bytes([tag]) + length + body


def _encoded(reader: _response._Reader, tag: int) -> bytes:
    start = reader.pos
    reader.take(tag)
    return reader.value[start:reader.pos]


def _positive_serial(reader: _response._Reader) -> int:
    serial = reader.integer(max_bytes=20)
    if not serial:
        _deny()
    return serial


def _signing_time(values: _response._Reader) -> None:
    # Optional CMS signingTime is not a trusted clock. Require the RFC 5652
    # canonical seconds-only UTC form and do not return its value.
    tag = values.peek()
    if tag == 0x17:
        value = values.take(0x17)
        if not re.fullmatch(rb"[0-9]{12}Z", value):
            _deny()
        year = int(value[:2])
        full = str((1900 if year >= 50 else 2000) + year).encode() + value[2:]
    elif tag == 0x18:
        full = values.take(0x18)
        if not re.fullmatch(rb"[0-9]{14}Z", full) or 1950 <= int(full[:4]) <= 2049:
            _deny()
    else:
        _deny()
    try:
        datetime(
            int(full[:4]), int(full[4:6]), int(full[6:8]),
            int(full[8:10]), int(full[10:12]), int(full[12:14]),
        )
    except ValueError:
        _deny()


def _ess_certificate(values: _response._Reader) -> tuple[bytes, tuple[bytes, int] | None]:
    signing_cert = values.child(0x30)
    cert_ids = signing_cert.child(0x30)
    ess = cert_ids.child(0x30)
    # SHA-256 DEFAULT must be omitted in this DER profile. Explicit algorithms,
    # additional certificate identifiers and policies are outside the profile.
    digest = ess.take(0x04)
    if len(digest) != 32:
        _deny()
    issuer_serial = None
    if ess.peek() == 0x30:
        identity = ess.child(0x30)
        names = identity.child(0x30)
        directory_name = names.child(0xa4)
        issuer = _encoded(directory_name, 0x30)
        directory_name.end()
        names.end()
        issuer_serial = (issuer, _positive_serial(identity))
        identity.end()
    ess.end()
    cert_ids.end()
    signing_cert.end()
    return digest, issuer_serial


def _signed_attributes(
    body: bytes, tst_info: bytes,
) -> tuple[bytes, tuple[bytes, int] | None]:
    if not 1 <= len(body) <= 8192:
        _deny()
    attrs = _response._Reader(body)
    previous = b""
    seen: set[bytes] = set()
    ess_identity = None
    while attrs.peek() is not None:
        start = attrs.pos
        attr = attrs.child(0x30)
        encoded = body[start:attrs.pos]
        if encoded <= previous or len(seen) >= 4:
            _deny()  # DER SET OF: strict bytewise order and bounded count.
        previous = encoded
        oid = attr.take(0x06)
        if oid in seen:
            _deny()
        seen.add(oid)
        values = attr.child(0x31)
        attr.end()
        if oid == _CONTENT_TYPE:
            if values.take(0x06) != _response._TST_INFO:
                _deny()
        elif oid == _MESSAGE_DIGEST:
            if values.take(0x04) != sha256(tst_info).digest():
                _deny()
        elif oid == _SIGNING_CERT_V2:
            ess_identity = _ess_certificate(values)
        elif oid == _SIGNING_TIME:
            _signing_time(values)
        else:
            _deny()
        values.end()  # Exactly one value for each supported attribute.
    if not {_CONTENT_TYPE, _MESSAGE_DIGEST, _SIGNING_CERT_V2} <= seen:
        _deny()
    if ess_identity is None:
        _deny()
    return ess_identity


def _certificate_identity(der: bytes, cert: x509.Certificate) -> tuple[bytes, int]:
    outer = _response._Reader(der)
    envelope = outer.child(0x30)
    outer.end()
    tbs = envelope.child(0x30)
    if tbs.peek() == 0xa0:
        version = tbs.child(0xa0)
        if version.integer() not in (1, 2):
            _deny()
        version.end()
    serial = _positive_serial(tbs)
    tbs.take(0x30)  # Signature algorithm inside TBSCertificate.
    issuer = _encoded(tbs, 0x30)
    # Exact DER name and integer identity, not display strings or normalization.
    if serial != cert.serial_number or issuer != cert.issuer.public_bytes():
        _deny()
    return issuer, serial


def _select_certificate(
    certificates: tuple[bytes, ...], sid: tuple[bytes, int],
    cert_hash: bytes, ess_sid: tuple[bytes, int] | None,
) -> tuple[bytes, rsa.RSAPublicKey]:
    if tuple(sorted(set(certificates))) != certificates:
        _deny()  # Reject unordered or repeated CertificateSet elements.
    matches: list[tuple[bytes, x509.Certificate]] = []
    for der in certificates:
        if len(der) > 32768:
            _deny()
        cert = x509.load_der_x509_certificate(der)
        if cert.public_bytes(serialization.Encoding.DER) != der:
            _deny()
        identity = _certificate_identity(der, cert)
        if identity == sid:
            matches.append((der, cert))
    if len(matches) != 1 or (ess_sid is not None and ess_sid != sid):
        _deny()
    der, cert = matches[0]
    if sha256(der).digest() != cert_hash:
        _deny()
    if cert.public_key_algorithm_oid.dotted_string != "1.2.840.113549.1.1.1":
        _deny()
    key = cert.public_key()
    if not isinstance(key, rsa.RSAPublicKey) or not 2048 <= key.key_size <= 4096:
        _deny()
    return der, key


def inspect_untrusted_timestamp_cms(
    response_der: bytes,
    request_der: bytes,
    record_sha256: str,
    archiver_id: str,
    archiver_public_key: bytes,
    archiver_signature: bytes,
    *,
    policy_oid: str,
    nonce: bytes,
) -> UntrustedTimestampCmsCandidate:
    """Rebuild the request and verify only the narrow embedded CMS signature.

    Self-signed/untrusted certificates can pass; never use this as trust,
    historical receipt verification, or an authorization decision.
    """
    claims = _response.inspect_untrusted_timestamp_response(
        response_der, request_der, record_sha256, archiver_id,
        archiver_public_key, archiver_signature, policy_oid=policy_oid, nonce=nonce,
    )
    tst_info, certificates, signer_body = _response._extract_cms_parts(response_der)
    if not 1 <= len(signer_body) <= 16384:
        _deny()
    signer = _response._Reader(signer_body)
    if signer.integer() != 1:
        _deny()
    identity = signer.child(0x30)
    sid = (_encoded(identity, 0x30), _positive_serial(identity))
    identity.end()
    _response._sha256_algorithm(signer)
    attrs = signer.take(0xa0)
    cert_hash, ess_sid = _signed_attributes(attrs, tst_info)
    if signer.take(0x30) not in _RSA_ALGORITHMS:
        _deny()
    signature = signer.take(0x04)
    signer.end()  # No unsignedAttrs or alternative signer profile.
    # RFC 5652: signature uses the universal SET OF tag, not IMPLICIT [0].
    signed_der = _tlv(0x31, attrs)
    try:
        der, key = _select_certificate(certificates, sid, cert_hash, ess_sid)
        if len(signature) != (key.key_size + 7) // 8:
            _deny()
        key.verify(signature, signed_der, padding.PKCS1v15(), hashes.SHA256())
    except (ValueError, UnsupportedAlgorithm, InvalidSignature):
        _deny()
    return UntrustedTimestampCmsCandidate(
        **{f.name: getattr(claims, f.name) for f in fields(claims) if f.init},
        signer_certificate_der=der,
        signer_certificate_sha256=sha256(der).hexdigest(),
        signed_attrs_sha256=sha256(signed_der).hexdigest(),
    )

"""Proposed dual-authority historical receipt profile, NOT operational trust.

The independently configured keys used here remain unapproved. Even valid
signatures under these supplied keys do not authenticate the real issuer or
prove an original trusted execution. No live verification changes, fetching,
persistence, settlement, or historical authority are exposed by this API.
"""
import re
from base64 import urlsafe_b64decode, urlsafe_b64encode
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import dumps, loads

import jwt
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from jwt.algorithms import RSAAlgorithm

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_issuer_archive_material import UntrustedIssuerArchiveMaterial
from football_forecast.evaluation.m4_receipt_archive_record import (
    UntrustedReceiptArchiveIdentity,
    UntrustedReceiptArchiveRecord,
    prepare_untrusted_receipt_archive_record,
)
from football_forecast.research.m4_github_time_attestation import (
    ACTOR,
    ISSUER,
    MAX_PROOF_AGE_V1,
    REPO,
    _validate_signed_time_claims_v1,
)

_PROFILE = "ff-m4-a6-proposed-historical-oidc-v1"
_AUTHORITY_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
_SHA = re.compile(r"[a-f0-9]{64}")
_MAX_ANCHOR_DELAY = timedelta(seconds=30)
# RFC 8032 compressed y-coordinate; reject every small-order encoding,
# including either sign bit, before handing public keys to the backend.
# The two order-eight y encodings match libsodium's ref10 small-order list.
_ED25519_FIELD = 2**255 - 19
_ED25519_SMALL_ORDER_Y = frozenset({
    0, 1, _ED25519_FIELD - 1,
    int.from_bytes(bytes.fromhex(
        "26e8958fc2b227b045c3f489f2ef98f0d5dfac05d3c63339b13802886d53fc05"
    ), "little"),
    int.from_bytes(bytes.fromhex(
        "c7176a703d4dd84fba3c0b760d10670f2a2053fa2c39ccc64ec7fd7792ac037a"
    ), "little"),
})


def _valid_public_key_encoding(key) -> bool:
    if type(key) is not bytes or len(key) != 32:
        return False
    y = int.from_bytes(key, "little") & (2**255 - 1)
    return y < _ED25519_FIELD and y not in _ED25519_SMALL_ORDER_Y



@dataclass(frozen=True, slots=True)
class UntrustedArchiveAuthority:
    authority_id: str
    public_key: bytes = field(repr=False)
    valid_from: datetime
    valid_until: datetime
    compromised: bool = False


@dataclass(frozen=True, slots=True)
class UntrustedArchiveAnchor:
    archiver_signature: bytes = field(repr=False)
    timestamp_signature: bytes = field(repr=False)
    anchored_at: datetime


@dataclass(frozen=True, slots=True)
class UntrustedHistoricalReceiptCheck:
    """Only a cryptographic candidate check under unapproved supplied keys."""

    record_sha256: str
    profile: str = field(default=_PROFILE, init=False)
    issuer_authenticated: bool = field(default=False, init=False)
    original_verification_attested: bool = field(default=False, init=False)
    archive_anchored: bool = field(default=False, init=False)
    historical_receipt_verified: bool = field(default=False, init=False)
    kdk_clearance_attested: bool = field(default=False, init=False)
    settlement_authorized: bool = field(default=False, init=False)
    scoring_authorized: bool = field(default=False, init=False)
    model_approved: bool = field(default=False, init=False)
    publication_authorized: bool = field(default=False, init=False)
    holdout_2025_26_read: bool = field(default=False, init=False)


def _deny() -> None:
    raise DataError("M4-A6 proposed historical receipt refused")


def _utc(value) -> bool:
    return type(value) is datetime and value.tzinfo == UTC


def _valid_authority(authority) -> None:
    if (
        type(authority) is not UntrustedArchiveAuthority
        or type(authority.authority_id) is not str
        or not _AUTHORITY_ID.fullmatch(authority.authority_id)
        or not _valid_public_key_encoding(authority.public_key)
        or not _utc(authority.valid_from)
        or not _utc(authority.valid_until)
        or not authority.valid_from < authority.valid_until
        or authority.compromised is not False
    ):
        _deny()


def _canonical(value: dict) -> bytes:
    return dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def proposed_archiver_statement(
    record_sha256: str, authority_id: str, public_key: bytes,
) -> bytes:
    """Domain-separated assertion of protected live verification and issuer retrieval."""
    if (
        type(record_sha256) is not str or not _SHA.fullmatch(record_sha256)
        or type(authority_id) is not str or not _AUTHORITY_ID.fullmatch(authority_id)
        or not _valid_public_key_encoding(public_key)
    ):
        _deny()
    return _canonical({
        "schema": "ff-m4-a6-proposed-archiver-statement-v1",
        "profile": _PROFILE,
        "recordSha256": record_sha256,
        "archiverId": authority_id,
        "archiverKeySha256": sha256(public_key).hexdigest(),
        "assertion": "authenticated-issuer-and-successful-original-live-verification",
    })


def proposed_timestamp_statement(
    archiver_statement: bytes, archiver_signature: bytes,
    authority_id: str, public_key: bytes, anchored_at: datetime,
) -> bytes:
    """Bind the exact signed archive assertion, not merely a JWT or body hash."""
    if (
        type(archiver_statement) is not bytes or not 2 <= len(archiver_statement) <= 4096
        or type(archiver_signature) is not bytes or len(archiver_signature) != 64
        or type(authority_id) is not str or not _AUTHORITY_ID.fullmatch(authority_id)
        or not _valid_public_key_encoding(public_key)
        or not _utc(anchored_at)
    ):
        _deny()
    return _canonical({
        "schema": "ff-m4-a6-proposed-timestamp-statement-v1",
        "profile": _PROFILE,
        "archiverStatementSha256": sha256(archiver_statement).hexdigest(),
        "archiverSignatureSha256": sha256(archiver_signature).hexdigest(),
        "timestampAuthorityId": authority_id,
        "timestampKeySha256": sha256(public_key).hexdigest(),
        "anchoredAt": anchored_at.isoformat(timespec="microseconds"),
    })


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _deny()
        result[key] = value
    return result


def _reject_constant(_value):
    _deny()


def _segment(segment: str) -> bytes:
    raw = urlsafe_b64decode(segment + "=" * (-len(segment) % 4))
    if urlsafe_b64encode(raw).decode("ascii").rstrip("=") != segment:
        _deny()
    return raw


def _strict_object(raw: bytes) -> dict:
    result = loads(raw.decode("utf-8", "strict"), object_pairs_hook=_unique_pairs,
                   parse_constant=_reject_constant)
    if type(result) is not dict:
        _deny()
    return result


def _check_signatures(
    record: UntrustedReceiptArchiveRecord,
    anchor: UntrustedArchiveAnchor,
    archiver: UntrustedArchiveAuthority,
    timestamp_authority: UntrustedArchiveAuthority,
    claimed_verified_at: datetime,
) -> None:
    _valid_authority(archiver)
    _valid_authority(timestamp_authority)
    if (
        type(anchor) is not UntrustedArchiveAnchor
        or type(anchor.archiver_signature) is not bytes
        or len(anchor.archiver_signature) != 64
        or type(anchor.timestamp_signature) is not bytes
        or len(anchor.timestamp_signature) != 64
        or not _utc(anchor.anchored_at)
        or archiver.authority_id == timestamp_authority.authority_id
        or archiver.public_key == timestamp_authority.public_key
        or not archiver.valid_from <= claimed_verified_at
        <= anchor.anchored_at < archiver.valid_until
        or not timestamp_authority.valid_from <= anchor.anchored_at
        < timestamp_authority.valid_until
        or anchor.anchored_at - claimed_verified_at > _MAX_ANCHOR_DELAY
        or anchor.anchored_at > datetime.now(UTC)
    ):
        _deny()
    statement = proposed_archiver_statement(
        record.record_sha256, archiver.authority_id, archiver.public_key,
    )
    timestamp = proposed_timestamp_statement(
        statement, anchor.archiver_signature, timestamp_authority.authority_id,
        timestamp_authority.public_key, anchor.anchored_at,
    )
    try:
        Ed25519PublicKey.from_public_bytes(archiver.public_key).verify(
            anchor.archiver_signature, statement,
        )
        Ed25519PublicKey.from_public_bytes(timestamp_authority.public_key).verify(
            anchor.timestamp_signature, timestamp,
        )
    except (InvalidSignature, ValueError):
        _deny()


def check_untrusted_historical_receipt_candidate(
    record: UntrustedReceiptArchiveRecord,
    identity: UntrustedReceiptArchiveIdentity,
    receipt_kind: str,
    token: str,
    body: bytes,
    manifest: bytes | None,
    issuer_material: UntrustedIssuerArchiveMaterial,
    observed_at: datetime,
    claimed_issued_at: datetime,
    claimed_verified_at: datetime,
    *,
    anchor: UntrustedArchiveAnchor,
    archiver: UntrustedArchiveAuthority,
    timestamp_authority: UntrustedArchiveAuthority,
) -> UntrustedHistoricalReceiptCheck:
    """Check the complete proposed archive and retrospective RS256 signature.

    Uses JWS signature verification, then the shared pinned claims policy at
    the claimed original time. The live JWT decoder is never called with a
    historical clock or modified options. Neither supplied authority key is
    approved or independently provisioned by this function. This result is
    deliberately incompatible with live admission and never grants authority.
    """
    expected = prepare_untrusted_receipt_archive_record(
        identity, receipt_kind, token, body, manifest, issuer_material,
        observed_at, claimed_issued_at, claimed_verified_at,
    )
    if (
        type(record) is not UntrustedReceiptArchiveRecord
        or type(record.record_bytes) is not bytes
        or type(record.record_sha256) is not str
        or record != expected
    ):
        _deny()
    _check_signatures(expected, anchor, archiver, timestamp_authority, claimed_verified_at)
    metadata = loads(expected.record_bytes)
    env = {
        "GITHUB_REPOSITORY": REPO,
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_ACTOR": ACTOR,
        "GITHUB_SHA": identity.code_sha,
        "GITHUB_RUN_ID": str(identity.run_id),
        "GITHUB_RUN_ATTEMPT": str(identity.run_attempt),
        "GITHUB_EVENT_NAME": identity.event_name,
    }
    try:
        header_segment, claims_segment, signature_segment = token.split(".")
        header = _strict_object(_segment(header_segment))
        if (
            header.get("alg") != "RS256"
            or header.get("kid") != issuer_material.selected_kid
            or any(k in header for k in ("jku", "jwk", "x5u", "x5c", "crit", "b64"))
        ):
            _deny()
        keys = loads(issuer_material.jwks_bytes)["keys"]
        selected = next(key for key in keys if key["kid"] == issuer_material.selected_kid)
        key = RSAAlgorithm.from_jwk(dumps(selected))
        # JWS API only verifies the cryptographic signature. We must explicitly
        # apply the historical JWT claims policy below, never to a live path.
        signed = jwt.api_jws.decode_complete(
            token, key, algorithms=["RS256"], options={"verify_signature": True},
        )
        raw_claims = _segment(claims_segment)
        if signed["payload"] != raw_claims or signed["signature"] != _segment(signature_segment):
            _deny()
        claims = _strict_object(raw_claims)
        if claims.get("iss") != ISSUER:
            _deny()
        issued = _validate_signed_time_claims_v1(
            claims, metadata["expectedAudience"], env, observed_at,
            claimed_verified_at, metadata["workflowRef"],
        )
        if datetime.fromtimestamp(issued, UTC) != claimed_issued_at:
            _deny()
        # The independent anchor must actually fall inside the signed window
        # (no five-second skew) and the original proof freshness limit.
        anchor_time = anchor.anchored_at.timestamp()
        if not (
            max(issued, claims["nbf"]) <= anchor_time < claims["exp"]
            and anchor_time - issued <= MAX_PROOF_AGE_V1
        ):
            _deny()
    except (DataError, ValueError, TypeError, RecursionError, jwt.PyJWTError):
        raise DataError("M4-A6 proposed historical receipt refused") from None
    return UntrustedHistoricalReceiptCheck(record_sha256=expected.record_sha256)

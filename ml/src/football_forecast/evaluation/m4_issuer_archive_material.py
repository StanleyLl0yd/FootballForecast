"""Prepare exact issuer-document bytes for a future private historical archive.

This is structural preparation only. Supplied bytes, retrieval clocks and key
IDs are untrusted. No I/O, JWT verification, trust anchor or authority.
"""
import re
from base64 import urlsafe_b64decode, urlsafe_b64encode
from dataclasses import dataclass, field
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps, loads

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_github_time_attestation import ISSUER, JWKS, MAX_JWKS

_B64 = re.compile(r"[A-Za-z0-9_-]+")
_PRIVATE_FIELDS = frozenset(("d", "p", "q", "dp", "dq", "qi", "oth", "k"))


@dataclass(frozen=True, slots=True)
class UntrustedIssuerArchiveMaterial:
    """Exact inputs and derived digests, never an authenticated archive."""

    discovery_bytes: bytes = field(repr=False)
    jwks_bytes: bytes = field(repr=False)
    discovery_sha256: str
    jwks_sha256: str
    claimed_retrieved_at: datetime
    selected_kid: str = field(repr=False)
    selected_key_sha256: str
    issuer_authenticated: bool = field(default=False, init=False)
    archive_anchored: bool = field(default=False, init=False)
    historical_receipt_verified: bool = field(default=False, init=False)
    settlement_authorized: bool = field(default=False, init=False)
    scoring_authorized: bool = field(default=False, init=False)
    model_approved: bool = field(default=False, init=False)
    publication_authorized: bool = field(default=False, init=False)
    holdout_2025_26_read: bool = field(default=False, init=False)


def _deny():
    raise DataError("M4-A6 issuer archive material refused")


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _deny()
        result[key] = value
    return result


def _reject_constant(_value):
    _deny()


def _object(raw: bytes, limit: int) -> dict:
    if type(raw) is not bytes or not 2 <= len(raw) <= limit:
        _deny()
    try:
        value = loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs,
                      parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        raise DataError("M4-A6 issuer archive material refused") from None
    if type(value) is not dict:
        _deny()
    return value


def _uint(value: str, max_chars: int) -> int:
    if type(value) is not str or not 1 <= len(value) <= max_chars or not _B64.fullmatch(value):
        _deny()
    try:
        raw = urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except ValueError:
        _deny()
    if not raw or raw[0] == 0 or urlsafe_b64encode(raw).decode("ascii").rstrip("=") != value:
        _deny()
    return int.from_bytes(raw, "big")


def prepare_untrusted_issuer_archive(
    discovery_bytes: bytes,
    jwks_bytes: bytes,
    selected_kid: str,
    claimed_retrieved_at: datetime,
) -> UntrustedIssuerArchiveMaterial:
    """Validate bounded exact documents, and identify an unambiguous RSA public key.

    The key digest is SHA-256 of the RFC 7638 canonical RSA thumbprint input
    (hex encoding). It is a key identifier, not proof of provenance. A future
    trusted archiver must authenticate the fixed issuer, establish the actual
    retrieval/verification times and anchor the complete receipt independently.
    """
    if (type(selected_kid) is not str or not 1 <= len(selected_kid) <= 256
            or not isinstance(claimed_retrieved_at, datetime)
            or claimed_retrieved_at.tzinfo != UTC):
        _deny()
    discovery = _object(discovery_bytes, 16000)
    algorithms = discovery.get("id_token_signing_alg_values_supported")
    if (discovery.get("issuer") != ISSUER or discovery.get("jwks_uri") != JWKS
            or type(algorithms) is not list or "RS256" not in algorithms
            or any(type(algorithm) is not str for algorithm in algorithms)):
        _deny()
    keys = _object(jwks_bytes, MAX_JWKS).get("keys")
    if type(keys) is not list or not 1 <= len(keys) <= 40:
        _deny()
    by_kid = {}
    for key in keys:
        if type(key) is not dict or _PRIVATE_FIELDS.intersection(key):
            _deny()
        kid = key.get("kid")
        if type(kid) is not str or not 1 <= len(kid) <= 256 or kid in by_kid:
            _deny()
        by_kid[kid] = key
    selected = by_kid.get(selected_kid)
    if (selected is None or selected.get("kty") != "RSA"
            or selected.get("use", "sig") != "sig"
            or selected.get("alg", "RS256") != "RS256"
            or ("key_ops" in selected and selected["key_ops"] != ["verify"])):
        _deny()
    n = _uint(selected.get("n"), 1400)
    e = _uint(selected.get("e"), 8)
    if not 2048 <= n.bit_length() <= 8192 or n % 2 != 1 or e < 3 or e % 2 != 1 or e >= n:
        _deny()
    thumbprint = dumps({key: selected[key] for key in ("e", "kty", "n")},
                       sort_keys=True, separators=(",", ":")).encode("ascii")
    return UntrustedIssuerArchiveMaterial(
        discovery_bytes=discovery_bytes,
        jwks_bytes=jwks_bytes,
        discovery_sha256=sha256(discovery_bytes).hexdigest(),
        jwks_sha256=sha256(jwks_bytes).hexdigest(),
        claimed_retrieved_at=claimed_retrieved_at,
        selected_kid=selected_kid,
        selected_key_sha256=sha256(thumbprint).hexdigest(),
    )

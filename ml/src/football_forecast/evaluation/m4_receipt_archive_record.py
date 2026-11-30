"""Untrusted canonical archive record preparation; no historical verification.

Only the existing provider/club raw and detached context audience formats
are represented. The record is a proposed input to a future trusted anchor,
not a receipt, a signature or proof of any claimed clock or identity.
"""
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import dumps
from types import MappingProxyType
from uuid import UUID

import jwt

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_issuer_archive_material import (
    UntrustedIssuerArchiveMaterial,
    prepare_untrusted_issuer_archive,
)
from football_forecast.evaluation.m4_kdk_scope_binding import AUDIENCE_PREFIX as KDK_AUDIENCE
from football_forecast.evaluation.m4_official_witness_binding import (
    AUDIENCE_PREFIX as WITNESS_AUDIENCE,
)
from football_forecast.evaluation.m4_postmatch_sources import MATCHTV_MATCH_IDS
from football_forecast.evaluation.m4_result_oidc import CORROBORATION_AUDIENCE, PRIMARY_AUDIENCE
from football_forecast.research.m4_github_time_attestation import (
    ACTOR,
    ACTOR_ID,
    CLUB_REPORT_WORKFLOW,
    ENVIRONMENT,
    ISSUER,
    MAX_JWT,
    POSTMATCH_WORKFLOW,
    REPO,
    REPO_ID,
)

_SCHEMA = "ff-m4-a6-untrusted-receipt-archive-v1"
_COMMIT = re.compile(r"[a-f0-9]{40}")
_TOKEN = re.compile(r"[A-Za-z0-9_-]+[.][A-Za-z0-9_-]+[.][A-Za-z0-9_-]+")
_FORMATS = MappingProxyType({
    "openfoot_raw": (PRIMARY_AUDIENCE, POSTMATCH_WORKFLOW, False, 150_000),
    "matchtv_raw": (CORROBORATION_AUDIENCE, POSTMATCH_WORKFLOW, False, 8_000_000),
    "club_raw": (
        "ff-m4-2026-27-club-report-sha256-", CLUB_REPORT_WORKFLOW, False, 8_000_000,
    ),
    "official_context": (WITNESS_AUDIENCE, CLUB_REPORT_WORKFLOW, True, 8_000_000),
    "kdk_scope": (KDK_AUDIENCE, CLUB_REPORT_WORKFLOW, True, 8_000_000),
})


@dataclass(frozen=True, slots=True)
class UntrustedReceiptArchiveIdentity:
    archive_record_id: UUID
    capture_id: UUID
    observation_id: UUID
    fixture_key: str
    observation_revision: int
    code_sha: str
    run_id: int
    run_attempt: int
    event_name: str


@dataclass(frozen=True, slots=True)
class UntrustedReceiptArchiveRecord:
    """Proposed canonical record; no trust, persistence or operational authority."""

    record_bytes: bytes = field(repr=False)
    record_sha256: str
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


def _deny():
    raise DataError("M4-A6 untrusted receipt archive record refused")


def _utc(value):
    return type(value) is datetime and value.tzinfo == UTC


def _stamp(value):
    return value.isoformat(timespec="microseconds")


def _valid_identity(identity):
    if type(identity) is not UntrustedReceiptArchiveIdentity:
        _deny()
    ids = (identity.archive_record_id, identity.capture_id, identity.observation_id)
    if (
        any(type(value) is not UUID or value.int == 0 for value in ids)
        or len(set(ids)) != len(ids)
        or type(identity.fixture_key) is not str
        or identity.fixture_key not in MATCHTV_MATCH_IDS
        or type(identity.code_sha) is not str
        or not _COMMIT.fullmatch(identity.code_sha)
        or type(identity.event_name) is not str
        or identity.event_name not in {"issue_comment", "workflow_dispatch"}
        or type(identity.observation_revision) is not int
        or not 1 <= identity.observation_revision <= 2**31 - 1
        or type(identity.run_id) is not int
        or not 1 <= identity.run_id <= 2**63 - 1
        or type(identity.run_attempt) is not int
        or not 1 <= identity.run_attempt <= 2**31 - 1
    ):
        _deny()


def prepare_untrusted_receipt_archive_record(
    identity: UntrustedReceiptArchiveIdentity,
    receipt_kind: str,
    token: str,
    body: bytes,
    manifest: bytes | None,
    issuer_material: UntrustedIssuerArchiveMaterial,
    observed_at: datetime,
    claimed_issued_at: datetime,
    claimed_verified_at: datetime,
) -> UntrustedReceiptArchiveRecord:
    """Commit exact byte digests and claimed clocks/identity, not signed claims.

    A future protected archiver must independently authenticate both issuer
    documents, recompute actual parsed claims and expected manifest, verify
    the token live, retain the reviewed verifier policy and establish the
    actual UTC times. This function never calls the live verifier and cannot
    establish that any of those steps happened. The selected key ID is checked
    only against the token's unverified header. No trust root is selected.
    """
    _valid_identity(identity)
    if type(receipt_kind) is not str or receipt_kind not in _FORMATS:
        _deny()
    prefix, workflow, detached, max_body = _FORMATS[receipt_kind]
    if (
        type(token) is not str
        or not 400 <= len(token) <= MAX_JWT
        or not _TOKEN.fullmatch(token)
        or type(body) is not bytes
        or not 2 <= len(body) <= max_body
        or (detached and (type(manifest) is not bytes or not 2 <= len(manifest) <= 32768))
        or (not detached and manifest is not None)
        or type(issuer_material) is not UntrustedIssuerArchiveMaterial
        or not all(_utc(t) for t in (observed_at, claimed_issued_at, claimed_verified_at))
    ):
        _deny()
    # Do not accept a manually constructed material object with substituted
    # derived digests. Recompute from the exact supplied document bytes.
    material = prepare_untrusted_issuer_archive(
        issuer_material.discovery_bytes,
        issuer_material.jwks_bytes,
        issuer_material.selected_kid,
        issuer_material.claimed_retrieved_at,
    )
    if material != issuer_material:
        _deny()
    if (
        not observed_at <= claimed_verified_at
        or not material.claimed_retrieved_at <= claimed_verified_at
        or claimed_issued_at < observed_at.replace(microsecond=0)
        or claimed_issued_at > claimed_verified_at
        or claimed_verified_at - claimed_issued_at > timedelta(minutes=5)
    ):
        _deny()
    try:
        header = jwt.get_unverified_header(token)
    except (ValueError, TypeError, jwt.PyJWTError):
        _deny()
    if (
        header.get("alg") != "RS256"
        or header.get("kid") != material.selected_kid
        or any(name in header for name in ("jku", "jwk", "x5u", "x5c"))
    ):
        _deny()
    body_digest = sha256(body).hexdigest()
    manifest_digest = sha256(manifest).hexdigest() if detached else None
    record = {
        "schema": _SCHEMA,
        "archiveRecordId": str(identity.archive_record_id),
        "captureId": str(identity.capture_id),
        "observationId": str(identity.observation_id),
        "observationRevision": identity.observation_revision,
        "fixtureKey": identity.fixture_key,
        "receiptKind": receipt_kind,
        "expectedAudience": prefix + (manifest_digest if detached else body_digest),
        "bodySha256": body_digest,
        "manifestSha256": manifest_digest,
        "tokenSha256": sha256(token.encode("ascii")).hexdigest(),
        "claimedObservedAt": _stamp(observed_at),
        "claimedIssuedAt": _stamp(claimed_issued_at),
        "claimedVerifiedAt": _stamp(claimed_verified_at),
        "claimedIssuerRetrievedAt": _stamp(material.claimed_retrieved_at),
        "issuer": ISSUER,
        "discoverySha256": material.discovery_sha256,
        "jwksSha256": material.jwks_sha256,
        "keyId": material.selected_kid,
        "keySha256": material.selected_key_sha256,
        "repository": REPO,
        "repositoryId": REPO_ID,
        "actor": ACTOR,
        "actorId": ACTOR_ID,
        "environment": ENVIRONMENT,
        "ref": "refs/heads/main",
        "workflowRef": workflow,
        "codeSha": identity.code_sha,
        "runId": identity.run_id,
        "runAttempt": identity.run_attempt,
        "eventName": identity.event_name,
    }
    canonical = dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    raw = canonical.encode("ascii")
    return UntrustedReceiptArchiveRecord(record_bytes=raw, record_sha256=sha256(raw).hexdigest())

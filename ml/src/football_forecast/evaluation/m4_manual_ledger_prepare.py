"""Pure preparation for a future private M4 ledger; no operational authority.

The caller must supply actual bounded provider bodies and trusted GitHub issuer
keys, not a caller-constructed verified-claim object. This does not open a
connection, allocate DB IDs, authorize a write, or establish source truth.
"""
import re
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_manual_result_review import (
    ManualResultReview,
    assess_manual_result_review,
    parse_manual_review_batch,
)
from football_forecast.evaluation.m4_postmatch_sources import (
    A5PostmatchAnchor,
    parse_matchtv_result_candidate,
    parse_openfoot_score_observation,
)
from football_forecast.evaluation.m4_result_admission import ProviderResultClaim
from football_forecast.evaluation.m4_unattested_digest import (
    verify_unattested_postmatch_score_digests,
)
from football_forecast.research.m4_github_time_attestation import ACTOR, ACTOR_ID


@dataclass(frozen=True, slots=True, repr=False)
class PreparedProviderObservation:
    """Private provider evidence, not publisher or played-final attestation."""

    claim: ProviderResultClaim
    source_oidc_jwt: str
    source_token_sha256: str
    source_jwk_json: str
    source_issued_at: datetime


@dataclass(frozen=True, slots=True, repr=False)
class PreparedManualLedgerRecord:
    """In-memory only; not a capability, committed row or write authorization."""

    anchor: A5PostmatchAnchor
    primary: PreparedProviderObservation
    corroboration: PreparedProviderObservation
    manual: ManualResultReview
    import_actor: str
    import_actor_id: int
    github_run_id: int
    github_run_attempt: int
    code_sha: str


def _deny():
    raise DataError("M4-A6 private ledger preparation refused")


def _positive_id(value, digits, maximum):
    if (type(value) is not str
            or re.fullmatch(r"[1-9][0-9]{0," + str(digits - 1) + r"}", value) is None):
        _deny()
    result = int(value)
    if result > maximum:
        _deny()
    return result


def prepare_manual_ledger_record(
    *,
    anchor: A5PostmatchAnchor,
    manual_batch: str,
    primary_body: bytes,
    corroboration_body: bytes,
    primary_observed_at: datetime,
    corroboration_observed_at: datetime,
    primary_token: str,
    corroboration_token: str,
    trusted_github_jwks: tuple[dict, ...],
    github_env: dict[str, str],
    verified_at: datetime,
) -> PreparedManualLedgerRecord:
    """Reparse bytes and verify both receipts before constructing a record.

    Only the existing protected READONLY workflow identity is accepted by
    the current receipt verifier. A separate reviewed operational gate is
    required for any future writer. No raw publisher bytes are retained.
    """
    if (type(github_env) is not dict
            or github_env.get("GITHUB_ACTOR") != ACTOR
            or github_env.get("GITHUB_ACTOR_ID") != ACTOR_ID
            or github_env.get("GITHUB_TRIGGERING_ACTOR") != ACTOR):
        _deny()
    run_id = _positive_id(github_env.get("GITHUB_RUN_ID"), 19, 2**63 - 1)
    attempt = _positive_id(github_env.get("GITHUB_RUN_ATTEMPT"), 10, 2**31 - 1)
    reviews = parse_manual_review_batch(manual_batch, verified_at)
    primary = parse_openfoot_score_observation(primary_body, anchor, primary_observed_at)
    other = parse_matchtv_result_candidate(
        corroboration_body, anchor, corroboration_observed_at,
    )
    fixture = anchor.fixture
    if fixture.fixture_key not in reviews:
        _deny()
    # The verifier checks RS256, fixed issuer/workflow/repository/environment,
    # owner login and numeric actor ID, run/attempt/code SHA and digest clocks.
    evidence = verify_unattested_postmatch_score_digests(
        fixture, primary, other, primary_body, corroboration_body,
        primary_token, corroboration_token, trusted_github_jwks, github_env, verified_at,
    )
    manual = assess_manual_result_review(
        fixture, primary, other, reviews[fixture.fixture_key], verified_at,
    )
    if (evidence.github_digest_time_attested is not True
            or evidence.publisher_authenticity_attested
            or evidence.independent_played_final_attested
            or evidence.settlement_authorized or evidence.scoring_authorized
            or evidence.model_approved or evidence.publication_authorized
            or evidence.holdout_2025_26_read
            or manual.manifest_sha256 != sha256(manual.manifest_bytes).hexdigest()
            or manual.publisher_authenticated or manual.github_digest_time_attested
            or manual.played_final_attested or manual.kdk_clearance_attested
            or manual.settlement_authorized or manual.scoring_authorized
            or manual.model_approved or manual.publication_authorized
            or manual.holdout_2025_26_read):
        _deny()
    return PreparedManualLedgerRecord(
        anchor=anchor,
        primary=PreparedProviderObservation(
            primary, primary_token, evidence.primary_token_sha256,
            evidence.primary_jwk_json, evidence.primary_issued_at,
        ),
        corroboration=PreparedProviderObservation(
            other, corroboration_token, evidence.corroboration_token_sha256,
            evidence.corroboration_jwk_json, evidence.corroboration_issued_at,
        ),
        manual=manual, import_actor=ACTOR, import_actor_id=int(ACTOR_ID),
        github_run_id=run_id, github_run_attempt=attempt,
        code_sha=github_env["GITHUB_SHA"],
    )

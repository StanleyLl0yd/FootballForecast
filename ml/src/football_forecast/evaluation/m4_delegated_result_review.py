"""Candidate-only delegated A6 review; not accepted by v1 import or SQL."""
from dataclasses import dataclass, field
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps, loads

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_manual_result_review import (
    MAX_INPUT_BYTES,
    _exact,
    _unique_pairs,
    _validate_row,
    assess_manual_result_review,
    make_manual_review_template,
)
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)

SCHEMA = "ff-m4-delegated-review-v1"
METHOD = "DELEGATED_DIRECT_REFERENCE"


def _reviewer(confirmed: bool) -> dict:
    return {
        "kind": "PROJECT_ASSISTANT",
        "sourceAccess": "DIRECT_OFFICIAL_REFERENCE",
        "confirmed": confirmed,
    }


def _deny():
    raise DataError("M4-A6 delegated structured review refused")


@dataclass(frozen=True, slots=True, repr=False)
class DelegatedReviewComparison:
    """Private claim comparison, not a credential, receipt or write capability."""

    fixture_key: str
    comparison_classification: str
    manifest_bytes: bytes
    manifest_sha256: str
    reviewer_authenticated: bool = field(default=False, init=False)
    owner_authorization_attested: bool = field(default=False, init=False)
    publisher_authenticated: bool = field(default=False, init=False)
    github_digest_time_attested: bool = field(default=False, init=False)
    played_final_attested: bool = field(default=False, init=False)
    kdk_clearance_attested: bool = field(default=False, init=False)
    settlement_authorized: bool = field(default=False, init=False)
    scoring_authorized: bool = field(default=False, init=False)
    model_approved: bool = field(default=False, init=False)
    publication_authorized: bool = field(default=False, init=False)
    holdout_2025_26_read: bool = field(default=False, init=False)


def parse_delegated_review_batch(raw: str, inspected_at: datetime) -> dict[str, dict]:
    """Validate declared provenance and the existing bounded fact shape.

    Confirmation is a reviewer claim, not proof of actual access or owner
    authorization. No indexed-only or human impersonation mode is provided.
    """
    if (
        type(inspected_at) is not datetime or inspected_at.tzinfo != UTC
        or type(raw) is not str or not raw.isascii()
        or not 1 <= len(raw) <= MAX_INPUT_BYTES
    ):
        _deny()
    try:
        data = loads(raw, object_pairs_hook=_unique_pairs)
    except (ValueError, RecursionError):
        _deny()
    _exact(data, "schema method reviewer reviews")
    reviewer = data["reviewer"]
    _exact(reviewer, "kind sourceAccess confirmed")
    if (
        data["schema"] != SCHEMA or data["method"] != METHOD
        or reviewer["kind"] != "PROJECT_ASSISTANT"
        or reviewer["sourceAccess"] != "DIRECT_OFFICIAL_REFERENCE"
        or reviewer["confirmed"] is not True
        or type(data["reviews"]) is not list
        or not 1 <= len(data["reviews"]) <= 8
    ):
        _deny()
    result = {}
    for row in data["reviews"]:
        _validate_row(row, inspected_at)
        key = row["fixtureKey"]
        if key in result:
            _deny()
        result[key] = row
    return result


def compare_delegated_review(
    fixture: FrozenFixtureIdentity,
    primary: ProviderResultClaim,
    corroboration: ProviderResultClaim,
    raw: str,
    inspected_at: datetime,
) -> DelegatedReviewComparison:
    """Reuse factual comparison without emitting a v1-compatible manifest."""
    reviews = parse_delegated_review_batch(raw, inspected_at)
    if (
        type(fixture) is not FrozenFixtureIdentity
        or type(fixture.fixture_key) is not str
        or fixture.fixture_key not in reviews
    ):
        _deny()
    comparison = assess_manual_result_review(
        fixture, primary, corroboration, reviews[fixture.fixture_key], inspected_at,
    )
    manifest = loads(comparison.manifest_bytes)
    manifest["schema"] = SCHEMA
    manifest["method"] = METHOD
    manifest["reviewer"] = _reviewer(True)
    manifest["comparisonClassification"] = manifest.pop("classification")
    manifest["classification"] = "PRIVATE_DELEGATED_REVIEW_COMPARISON_ONLY"
    encoded = dumps(
        manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")
    return DelegatedReviewComparison(
        fixture.fixture_key, comparison.classification, encoded,
        sha256(encoded).hexdigest(),
    )


def make_delegated_review_template() -> dict:
    """An incomplete checklist; no confirmed facts or observations."""
    return {
        "schema": SCHEMA, "method": METHOD, "reviewer": _reviewer(False),
        "reviews": make_manual_review_template()["reviews"],
    }

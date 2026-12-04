"""Synthetic-only delegated reviewer provenance and refusal tests."""
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from hashlib import sha256
from json import dumps, loads

import pytest
from test_m4_manual_result_review import FIXTURE, KEY, NOW, OTHER, PRIMARY, _batch, _row

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_delegated_result_review import (
    METHOD,
    SCHEMA,
    compare_delegated_review,
    make_delegated_review_template,
    parse_delegated_review_batch,
)
from football_forecast.evaluation.m4_manual_result_review import (
    CANDIDATE,
    parse_manual_review_batch,
)


def _delegated(*rows):
    return {
        "schema": SCHEMA, "method": METHOD,
        "reviewer": {
            "kind": "PROJECT_ASSISTANT", "sourceAccess": "DIRECT_OFFICIAL_REFERENCE",
            "confirmed": True,
        },
        "reviews": list(rows),
    }


def _compare(data, now=NOW):
    return compare_delegated_review(FIXTURE, PRIMARY, OTHER, dumps(data), now)


def test_separate_provenance_commitment_is_not_a_v1_import_or_attestation():
    data = _delegated(_row())
    assert set(parse_delegated_review_batch(dumps(data), NOW)) == {KEY}
    result = _compare(data)
    assert result.comparison_classification == CANDIDATE
    assert result.manifest_sha256 == sha256(result.manifest_bytes).hexdigest()
    manifest = loads(result.manifest_bytes)
    assert manifest["schema"] == SCHEMA
    assert manifest["method"] == METHOD
    assert manifest["reviewer"] == data["reviewer"]
    assert manifest["comparisonClassification"] == CANDIDATE
    assert manifest["classification"] == "PRIVATE_DELEGATED_REVIEW_COMPARISON_ONLY"
    assert manifest["providerClaims"][0]["bodySha256"] == PRIMARY.source_response_sha256
    assert "manualFacts" not in repr(result)
    for flag in (
        "reviewer_authenticated", "owner_authorization_attested",
        "publisher_authenticated", "github_digest_time_attested",
        "played_final_attested", "kdk_clearance_attested",
        "settlement_authorized", "scoring_authorized", "model_approved",
        "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(result, flag) is False
    data["reviews"][0]["witnesses"].reverse()
    data["reviews"][0]["discipline"]["documents"].reverse()
    assert _compare(data) == result
    with pytest.raises(DataError):
        parse_manual_review_batch(dumps(data), NOW)
    with pytest.raises(DataError):
        parse_delegated_review_batch(_batch(_row()), NOW)


@pytest.mark.parametrize("change", [
    {"kind": "OWNER"}, {"sourceAccess": "SEARCH_SNIPPETS"},
    {"confirmed": False}, {"confirmed": 1}, {"authenticated": True},
])
def test_unconfirmed_or_misrepresented_provenance_refused(change):
    data = _delegated(_row())
    data["reviewer"].update(change)
    with pytest.raises(DataError):
        _compare(data)


@pytest.mark.parametrize("change,expected", [
    ("incomplete", "PRIVATE_MANUAL_KDK_UNRESOLVED"),
    ("adverse", "PRIVATE_MANUAL_KDK_ADVERSE"),
    ("unknown", "PRIVATE_MANUAL_PLAY_UNRESOLVED"),
    ("contradictory", "PRIVATE_MANUAL_WITNESS_CONTRADICTORY"),
    ("stale", "PRIVATE_MANUAL_KDK_STALE"),
])
def test_delegation_does_not_remove_existing_exclusions(change, expected):
    row = _row()
    now = NOW
    if change == "incomplete":
        row["discipline"]["coverage"] = "INCOMPLETE"
    elif change == "adverse":
        row["discipline"]["documents"][1]["disposition"] = "ADVERSE"
    elif change == "unknown":
        row["witnesses"][0]["status"] = "UNKNOWN"
    elif change == "contradictory":
        row["witnesses"][0]["score"] = [1, 2]
    else:
        now += timedelta(days=1)
    result = _compare(_delegated(row), now)
    assert result.comparison_classification == expected
    assert not result.settlement_authorized


def test_duplicate_oversized_and_holdout_records_refused():
    data = _delegated(_row())
    duplicate = deepcopy(data)
    duplicate["reviews"].append(deepcopy(duplicate["reviews"][0]))
    bad = deepcopy(data)
    bad["reviews"][0]["season"] = "2025/26"
    for raw in (
        dumps(duplicate), dumps(bad), " " * 32769,
        dumps(data).replace('"confirmed": true', '"confirmed": false, "confirmed": true'),
    ):
        with pytest.raises(DataError):
            parse_delegated_review_batch(raw, NOW)


def test_template_never_claims_actual_review():
    template = make_delegated_review_template()
    assert len(template["reviews"]) == 8
    assert template["reviewer"]["confirmed"] is False
    for row in template["reviews"]:
        assert row["publisherProvenance"] == "UNRESOLVED"
        assert all(w["score"] is None for w in row["witnesses"])
    with pytest.raises(DataError):
        parse_delegated_review_batch(dumps(template), NOW)

@pytest.mark.parametrize("key", ["other", ["unhashable"], None])
def test_unsubmitted_or_malformed_fixture_key_refused(key):
    fixture = replace(FIXTURE, fixture_key=key)
    with pytest.raises(DataError):
        compare_delegated_review(
            fixture, PRIMARY, OTHER, dumps(_delegated(_row())), NOW,
        )

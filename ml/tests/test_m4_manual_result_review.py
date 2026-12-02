"""Synthetic-only manual review; no actual sources or network."""
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import dumps, loads

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_club_report_review import (
    CLUB_REPORTS,
    RFS_KDK_ARCHIVE,
    RFS_ROUND15_KDK_AGENDA,
    SECOND_CLUB_REPORTS,
)
from football_forecast.evaluation.m4_kdk_issued_notice import NOTICE_URL
from football_forecast.evaluation.m4_manual_result_review import (
    CANDIDATE,
    RFS_APPEAL_ARCHIVE,
    assess_manual_result_review,
    make_manual_review_template,
    parse_manual_review_batch,
)
from football_forecast.evaluation.m4_postmatch_sources import MATCHTV_MATCH_IDS
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)

NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)
FIXTURE = FrozenFixtureIdentity(
    "rpl-2026-27-r15-20261121-1000", "synthetic:manual",
    datetime(2026, 11, 21, 10, tzinfo=UTC), "orenburg", "baltika",
)
KEY = FIXTURE.fixture_key


def _provider(issuer, ref, digest):
    return ProviderResultClaim(
        issuer, ref, KEY, FIXTURE.kickoff_at, "orenburg", "baltika",
        NOW - timedelta(seconds=1), digest, "score_displayed_unverified", "unknown", 2, 1,
    )


PRIMARY = _provider("openfoot", FIXTURE.source_match_id, "a" * 64)
OTHER = _provider("matchtv", "matchtv:" + MATCHTV_MATCH_IDS[KEY], "b" * 64)


def _witness(pair):
    return {
        "publisher": pair[0], "locator": pair[1], "reviewedAt": "2026-11-27T11:50:00Z",
        "status": "PLAYED_FULL_TIME", "score": [2, 1],
        "events": ["KICKOFF", "HALF_TIME", "SECOND_HALF", "FULL_TIME"],
        "goals": [["orenburg", 1, 0], ["baltika", 1, 1], ["orenburg", 2, 1]],
    }


def _row():
    return {
        "fixtureKey": KEY, "season": "2026/27", "round": 15,
        "kickoffAt": "2026-11-21T10:00:00Z", "homeClub": "orenburg", "awayClub": "baltika",
        "publisherProvenance": "REVIEWED_INDEPENDENT",
        "witnesses": [_witness(CLUB_REPORTS[KEY]), _witness(SECOND_CLUB_REPORTS[KEY])],
        "discipline": {
            "scopeFrom": "2026-11-21T10:00:00Z", "scopeThrough": "2026-11-27T11:59:00Z",
            "reviewedAt": "2026-11-27T12:00:00Z",
            "archive": RFS_KDK_ARCHIVE, "appealArchive": RFS_APPEAL_ARCHIVE,
            "coverage": "COMPLETE_AS_OF_REVIEW", "documents": [
                {"locator": RFS_ROUND15_KDK_AGENDA, "kind": "AGENDA",
                 "publishedDate": "2026-11-23", "disposition": "HEARING_ANNOUNCED"},
                {"locator": NOTICE_URL, "kind": "DECISION", "publishedDate": "2026-11-26",
                 "disposition": "SANCTIONS_ONLY"},
            ],
        },
    }


def _batch(*rows):
    return dumps({
        "schema": "ff-m4-manual-review-v1", "method": "MANUAL_DIRECT_REVIEW",
        "reviewerConfirmed": True, "reviews": list(rows),
    })


def _review(row, now=NOW):
    return assess_manual_result_review(FIXTURE, PRIMARY, OTHER, row, now)


def test_partial_cohort_manual_candidate_is_not_authentication_or_clearance():
    row = _row()
    parsed = parse_manual_review_batch(_batch(row), NOW)
    assert set(parsed) == {KEY}
    result = _review(parsed[KEY])
    assert result.classification == CANDIDATE
    assert result.manifest_sha256 == sha256(result.manifest_bytes).hexdigest()
    data = loads(result.manifest_bytes)
    assert data["method"] == "MANUAL_DIRECT_REVIEW"
    assert all("bodySha256" not in w for w in data["manualFacts"]["witnesses"])
    assert data["providerClaims"][0]["bodySha256"] == PRIMARY.source_response_sha256
    for flag in (
        "publisher_authenticated", "github_digest_time_attested", "played_final_attested",
        "kdk_clearance_attested", "settlement_authorized", "scoring_authorized",
        "model_approved", "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(result, flag) is False
    row["witnesses"].reverse()
    row["discipline"]["documents"].reverse()
    assert _review(row) == result


@pytest.mark.parametrize("change,state", [
    ("missing_witness", "WITNESS_INCOMPLETE"),
    ("unknown_provenance", "WITNESS_INCOMPLETE"),
    ("awarded", "PLAY_UNRESOLVED"),
    ("missing_full_time", "PLAY_UNRESOLVED"),
    ("different_score", "WITNESS_CONTRADICTORY"),
    ("bad_goal_progression", "WITNESS_CONTRADICTORY"),
    ("different_goal_order", "WITNESS_CONTRADICTORY"),
    ("missing_kdk", "KDK_UNRESOLVED"),
    ("incomplete_archive", "KDK_UNRESOLVED"),
    ("missing_decision", "KDK_UNRESOLVED"),
    ("pending_decision", "KDK_UNRESOLVED"),
    ("adverse", "KDK_ADVERSE"),
    ("later_agenda", "KDK_UNRESOLVED"),
    ("stale_scope", "KDK_STALE"),
])
def test_uncertainty_excludes_fixture(change, state):
    row = _row()
    witnesses, kdk = row["witnesses"], row["discipline"]
    now = NOW
    if change == "missing_witness":
        witnesses.pop()
    elif change == "unknown_provenance":
        row["publisherProvenance"] = "UNRESOLVED"
    elif change == "awarded":
        witnesses[0]["status"] = "AWARDED"
    elif change == "missing_full_time":
        witnesses[0]["events"].pop()
    elif change == "different_score":
        witnesses[0]["score"] = [1, 2]
    elif change == "bad_goal_progression":
        witnesses[0]["goals"][0] = ["orenburg", 0, 1]
    elif change == "different_goal_order":
        witnesses[0]["goals"] = [
            ["baltika", 0, 1], ["orenburg", 1, 1], ["orenburg", 2, 1],
        ]
    elif change == "missing_kdk":
        row["discipline"] = None
    elif change == "incomplete_archive":
        kdk["coverage"] = "INCOMPLETE"
    elif change == "missing_decision":
        kdk["documents"].pop()
    elif change == "pending_decision":
        kdk["documents"][1]["disposition"] = "PENDING"
    elif change == "adverse":
        kdk["documents"][1]["disposition"] = "ADVERSE"
    elif change == "later_agenda":
        kdk["documents"].append({
            "locator": "https://www.rfs.ru/news/999999999", "kind": "AGENDA",
            "publishedDate": "2026-11-27", "disposition": "HEARING_ANNOUNCED",
        })
    else:
        now += timedelta(days=1)
    assert _review(row, now).classification == "PRIVATE_MANUAL_" + state


@pytest.mark.parametrize("change", [
    {"season": "2025/26"}, {"round": True}, {"homeClub": "baltika"},
    {"kickoffAt": "2026-11-21T11:00:00Z"}, {"fixtureKey": "other"},
])
def test_wrong_cohort_or_direction_refused(change):
    with pytest.raises(DataError):
        parse_manual_review_batch(_batch(_row() | change), NOW)


def test_duplicate_oversized_unknown_or_forged_evidence_fields_refused():
    row = _row()
    with pytest.raises(DataError):
        parse_manual_review_batch(_batch(row, deepcopy(row)), NOW)
    with pytest.raises(DataError):
        parse_manual_review_batch(" " * 32769, NOW)
    with pytest.raises(DataError):
        parse_manual_review_batch(_batch(row).replace(
            '"round": 15', '"round": 15, "round": 15',
        ), NOW)
    for field, value in (
        ("bodySha256", "a" * 64), ("locator", "https://example.invalid/"),
        ("reviewedAt", "2026-11-28T12:00:00Z"), ("score", [True, 1]),
    ):
        bad = deepcopy(row)
        bad["witnesses"][0][field] = value
        with pytest.raises(DataError):
            parse_manual_review_batch(_batch(bad), NOW)
    bad = deepcopy(row)
    bad["discipline"]["appealArchive"] = "https://example.invalid/"
    with pytest.raises(DataError):
        parse_manual_review_batch(_batch(bad), NOW)
    bad = deepcopy(row)
    bad["discipline"]["documents"][1]["publishedDate"] = "2026-11-25"
    with pytest.raises(DataError):
        parse_manual_review_batch(_batch(bad), NOW)


def test_template_covers_fixed_cohort_without_inventing_facts():
    template = make_manual_review_template()
    assert template == make_manual_review_template()
    assert template["reviewerConfirmed"] is False
    assert {row["fixtureKey"] for row in template["reviews"]} == set(MATCHTV_MATCH_IDS)
    for row in template["reviews"]:
        assert row["publisherProvenance"] == "UNRESOLVED"
        assert all(w["score"] is None and w["reviewedAt"] is None
                   and w["status"] == "UNKNOWN" for w in row["witnesses"])
        assert row["discipline"]["coverage"] == "INCOMPLETE"
        assert row["discipline"]["reviewedAt"] is None
    with pytest.raises(DataError):
        parse_manual_review_batch(dumps(template), NOW)
    template["reviewerConfirmed"] = True
    with pytest.raises(DataError):
        parse_manual_review_batch(dumps(template), NOW)

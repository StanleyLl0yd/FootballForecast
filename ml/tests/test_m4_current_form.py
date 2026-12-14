"""Synthetic only; no current private scores or consumed holdout."""
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest
from test_m4_private_candidate import _snapshot_manifest, _synthetic_eligible

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_current_form import (
    CurrentForm,
    CurrentScore,
    current_form_distribution,
)
from football_forecast.research.m4_private_candidate import (
    fit_private_shadow_candidate,
    private_candidate_distribution,
)

ISSUED = datetime(2026, 12, 14, 8, tzinfo=UTC)
CUTOFF = datetime(2027, 2, 26, tzinfo=UTC)
IDS = {"zenit": "club_0", "akron": "club_1", "rubin": "club_2"}
SCORE = CurrentScore("2026/27", "zenit", "rubin", date(2026, 10, 1), 5, 0, "AGREED")


@pytest.fixture(scope="module", name="candidate")
def candidate_fixture():
    return fit_private_shadow_candidate(_synthetic_eligible(), _snapshot_manifest())


def form(*scores):
    return CurrentForm(ISSUED - timedelta(minutes=2), ISSUED - timedelta(minutes=1), scores)


def forecast(candidate, current, **kwargs):
    return current_form_distribution(
        candidate, IDS, "zenit", "akron", current,
        issued_at=kwargs.get("issued_at", ISSUED), cutoff=kwargs.get("cutoff", CUTOFF),
    )


def test_empty_form_exact_frozen_comparator(candidate):
    baseline = private_candidate_distribution(candidate, "club_0", "club_1")
    assert forecast(candidate, form()) == baseline


def test_current_venue_form_moves_expected_goals(candidate):
    baseline = forecast(candidate, form())
    updated = forecast(candidate, form(SCORE))
    updated.validate()
    assert updated.expected_home > baseline.expected_home
    assert updated.expected_away < baseline.expected_away
    assert forecast(candidate, form(replace(SCORE, state="ADVERSE"))) == baseline
    assert forecast(candidate, form(replace(SCORE, state="UNRESOLVED"))) == baseline
    away_score = replace(SCORE, home="rubin", away="zenit")
    assert forecast(candidate, form(away_score)) == baseline


def test_order_independent_and_no_model_mutation(candidate):
    other = replace(SCORE, home="rubin", away="akron", day=date(2026, 10, 3))
    before = candidate.artifact_sha256
    assert forecast(candidate, form(SCORE, other)) == forecast(candidate, form(other, SCORE))
    assert candidate.artifact_sha256 == before


@pytest.mark.parametrize("change", [
    {"season": "2025/26"}, {"day": date(2026, 12, 14)},
    {"day": date(2027, 1, 1)}, {"home_goals": -1},
    {"home_goals": True}, {"away": "missing"}, {"away": "zenit"},
    {"away": "akron"}, {"state": "UNKNOWN"},
])
def test_bad_current_evidence_refused(candidate, change):
    with pytest.raises(DataError):
        forecast(candidate, form(replace(SCORE, **change)))


def test_duplicate_and_same_day_conflict(candidate):
    with pytest.raises(DataError):
        forecast(candidate, form(SCORE, SCORE))
    with pytest.raises(DataError):
        forecast(candidate, form(SCORE, replace(SCORE, home="akron")))


def test_future_or_invalid_clocks_refused(candidate):
    current = form(SCORE)
    for bad in (
        replace(current, committed_at=ISSUED+timedelta(seconds=1)),
        replace(current, observed_at=ISSUED+timedelta(seconds=1)),
        replace(current, observed_at=ISSUED-timedelta(days=1)),
        replace(current, observed_at=ISSUED.replace(tzinfo=None)),
    ):
        with pytest.raises(DataError):
            forecast(candidate, bad)
    with pytest.raises(DataError):
        forecast(candidate, current, cutoff=ISSUED)


def test_unknown_target_refuses_cold_start_admission(candidate):
    with pytest.raises(DataError):
        current_form_distribution(
            candidate, {"zenit": "club_0", "akron": "unknown"}, "zenit", "akron",
            form(), issued_at=ISSUED, cutoff=CUTOFF,
        )


def test_ambiguous_provider_map_refused(candidate):
    with pytest.raises(DataError, match="ambiguous provider"):
        current_form_distribution(
            candidate, {**IDS, "cska": "club_0"}, "zenit", "akron",
            form(), issued_at=ISSUED, cutoff=CUTOFF,
        )

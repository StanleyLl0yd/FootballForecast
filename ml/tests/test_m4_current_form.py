"""Synthetic only; no current private scores or consumed holdout."""
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest
from test_m4_private_candidate import corpus, model  # noqa: F401

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_current_form import (
    CurrentForm,
    CurrentScore,
    current_form_distribution,
)
from football_forecast.research.m4_private_candidate import private_candidate_distribution

ISSUED = datetime(2026, 12, 14, 8, tzinfo=UTC)
CUTOFF = datetime(2027, 2, 26, tzinfo=UTC)
IDS = {"zenit": "club_0", "akron": "club_1", "rubin": "club_2"}
SCORE = CurrentScore("2026/27", "zenit", "rubin", date(2026, 10, 1), 5, 0, "AGREED")


def form(*scores):
    return CurrentForm(ISSUED - timedelta(minutes=2), ISSUED - timedelta(minutes=1), scores)


def forecast(model, current, **kwargs):
    return current_form_distribution(
        model, IDS, "zenit", "akron", current,
        issued_at=kwargs.get("issued_at", ISSUED), cutoff=kwargs.get("cutoff", CUTOFF),
    )


def test_empty_form_exact_frozen_comparator(model):
    assert forecast(model, form()) == private_candidate_distribution(model, "club_0", "club_1")


def test_current_venue_form_moves_expected_goals(model):
    baseline = forecast(model, form())
    updated = forecast(model, form(SCORE))
    updated.validate()
    assert updated.expected_home > baseline.expected_home
    assert updated.expected_away < baseline.expected_away
    assert forecast(model, form(replace(SCORE, state="ADVERSE"))) == baseline
    assert forecast(model, form(replace(SCORE, state="UNRESOLVED"))) == baseline
    away_score = replace(SCORE, home="rubin", away="zenit")
    assert forecast(model, form(away_score)) == baseline


def test_order_independent_and_no_model_mutation(model):
    other = replace(SCORE, home="rubin", away="akron", day=date(2026, 10, 3))
    before = model.artifact_sha256
    assert forecast(model, form(SCORE, other)) == forecast(model, form(other, SCORE))
    assert model.artifact_sha256 == before


@pytest.mark.parametrize("change", [
    {"season": "2025/26"}, {"day": date(2026, 12, 14)},
    {"day": date(2027, 1, 1)}, {"home_goals": -1},
    {"home_goals": True}, {"away": "missing"}, {"away": "zenit"},
    {"away": "akron"}, {"state": "UNKNOWN"},
])
def test_bad_current_evidence_refused(model, change):
    with pytest.raises(DataError):
        forecast(model, form(replace(SCORE, **change)))


def test_duplicate_and_same_day_conflict(model):
    with pytest.raises(DataError):
        forecast(model, form(SCORE, SCORE))
    with pytest.raises(DataError):
        forecast(model, form(SCORE, replace(SCORE, home="akron")))


def test_future_or_invalid_clocks_refused(model):
    current = form(SCORE)
    for bad in (
        replace(current, committed_at=ISSUED+timedelta(seconds=1)),
        replace(current, observed_at=ISSUED+timedelta(seconds=1)),
        replace(current, observed_at=ISSUED-timedelta(days=1)),
        replace(current, observed_at=ISSUED.replace(tzinfo=None)),
    ):
        with pytest.raises(DataError):
            forecast(model, bad)
    with pytest.raises(DataError):
        forecast(model, current, cutoff=ISSUED)


def test_unknown_target_refuses_cold_start_admission(model):
    with pytest.raises(DataError):
        current_form_distribution(
            model, {"zenit": "club_0", "akron": "unknown"}, "zenit", "akron",
            form(), issued_at=ISSUED, cutoff=CUTOFF,
        )


def test_ambiguous_provider_map_refused(model):
    with pytest.raises(DataError, match="ambiguous provider"):
        current_form_distribution(
            model, {**IDS, "cska": "club_0"}, "zenit", "akron",
            form(), issued_at=ISSUED, cutoff=CUTOFF,
        )

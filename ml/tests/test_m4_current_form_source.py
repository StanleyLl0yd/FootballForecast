"""Synthetic current-season snapshot admission, independent of live data."""
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_current_form_source import ResultEvidence, admit_current_form

NOW = datetime(2026, 12, 14, 8, tzinfo=UTC)
TARGET = date(2027, 2, 27)
IDS = {"zenit": "club_0", "akron": "club_1", "rubin": "club_2", "cska": "club_3"}
PLAYED = {
    "round_number": 10, "home": "zenit", "away": "rubin",
    "window_start": "2026-10-01", "window_end": "2026-10-01",
    "home_goals": 2, "away_goals": 1,
}
SCHEDULED = {
    "round_number": 18, "home": "zenit", "away": "akron",
    "window_start": "2027-02-26", "window_end": "2027-03-01",
    "home_goals": None, "away_goals": None,
}
CORRECT = ResultEvidence("zenit", "rubin", date(2026, 10, 1), "AGREED", 2, 1, NOW)


def admit(facts=None, **changes):
    rows = [PLAYED, SCHEDULED] if facts is None else facts
    args = {
        "observed_at": NOW-timedelta(minutes=2),
        "committed_at": NOW-timedelta(minutes=1),
        "as_of": NOW,
        "facts": rows,
        "agreed_finished": sum(row["home_goals"] is not None for row in rows),
        "agreed_scheduled": sum(row["home_goals"] is None for row in rows),
        "ids": IDS, "home": "zenit", "away": "akron",
        "target_round": 18, "target_day": TARGET,
    }
    return admit_current_form(**(args | changes))


def test_current_catalog_form_uses_only_available_completed_days():
    form = admit()
    assert len(form.scores) == 1
    row = form.scores[0]
    assert (row.season, row.home, row.away, row.home_goals, row.away_goals) == (
        "2026/27", "zenit", "rubin", 2, 1,
    )
    same_day = PLAYED | {"window_start": "2026-12-14", "window_end": "2026-12-14"}
    assert admit([same_day, SCHEDULED]).scores == ()
    assert admit([SCHEDULED]).scores == ()
    assert admit([SCHEDULED, PLAYED]) == form


def test_latest_conflict_excludes_without_resurrecting_old_result():
    assert admit(corrections=(CORRECT,)) == admit()
    for evidence in (
        replace(CORRECT, state="ADVERSE", home_goals=None, away_goals=None),
        replace(CORRECT, state="UNRESOLVED", home_goals=None, away_goals=None),
        replace(CORRECT, home_goals=3),
        replace(CORRECT, day=date(2026, 10, 2)),
    ):
        assert admit(corrections=(evidence,)).scores == ()
    assert admit(corrections=(CORRECT, replace(CORRECT, away_goals=0))).scores == ()
    assert admit([SCHEDULED], corrections=(CORRECT,)).scores == ()


def test_missing_identity_is_not_zero_goals():
    assert admit(ids={k: v for k, v in IDS.items() if k != "rubin"}).scores == ()


@pytest.mark.parametrize("rows", [
    [PLAYED],
    [PLAYED, SCHEDULED | {"round_number": 19}],
    [PLAYED, SCHEDULED | {"window_end": "2027-02-26"}],
    [PLAYED, SCHEDULED | {"home_goals": 0, "away_goals": 0}],
    [PLAYED, PLAYED, SCHEDULED],
    [PLAYED | {"window_start": "2025-10-01", "window_end": "2025-10-01"}, SCHEDULED],
    [PLAYED | {"home_goals": True}, SCHEDULED],
    [PLAYED | {"away_goals": None}, SCHEDULED],
    [PLAYED, PLAYED | {"away": "cska"}, SCHEDULED],
])
def test_bad_target_or_snapshot_refused(rows):
    with pytest.raises(DataError):
        admit(rows)


def test_stale_and_future_evidence_fail_closed():
    for changes in (
        {"observed_at": NOW-timedelta(days=9), "committed_at": NOW-timedelta(days=9)},
        {"committed_at": NOW+timedelta(seconds=1)},
        {"agreed_finished": 0},
        {"target_day": NOW.date()},
        {"corrections": (replace(CORRECT, committed_at=NOW+timedelta(seconds=1)),)},
        {"corrections": (replace(CORRECT, away="akron"),)},
    ):
        with pytest.raises(DataError):
            admit(**changes)


def test_active_season_snapshot_age_is_bounded():
    now = datetime(2027, 2, 26, 8, tzinfo=UTC)
    with pytest.raises(DataError, match="stale"):
        admit(
            as_of=now, observed_at=now-timedelta(days=3),
            committed_at=now-timedelta(days=3),
        )

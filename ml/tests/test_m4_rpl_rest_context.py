"""Synthetic D3a evidence only; no real results or consumed holdout."""
from datetime import UTC, date, datetime, timedelta

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_current_form_source import CLUBS, ResultEvidence
from football_forecast.research.m4_rpl_rest_context import CalendarGap, admit_rpl_rest_context

NOW = datetime(2026, 12, 14, 8, tzinfo=UTC)
TARGET = date(2027, 2, 27)
IDS = {club: f"club_{i}" for i, club in enumerate(sorted(CLUBS))}
HOME, AWAY = "zenit", "akron"


def full_calendar():
    rotation = sorted(CLUBS)
    first = []
    for i in range(15):
        day = date(2026, 7, 25)+timedelta(days=i*7)
        for j in range(8):
            h, a = rotation[j], rotation[15-j]
            first.append({
                "round_number": i+1, "home": h, "away": a,
                "window_start": day.isoformat(), "window_end": day.isoformat(),
                "home_goals": 2, "away_goals": 1,
            })
        rotation = [rotation[0], rotation[-1], *rotation[1:-1]]
    # Renumber the two directed pair rounds so the target is round 18.
    target = next(f for f in first if {f["home"], f["away"]} == {HOME, AWAY})
    target_round = target["round_number"]
    for f in first:
        if f["round_number"] == 3:
            f["round_number"] = target_round
        elif f["round_number"] == target_round:
            f["round_number"] = 3
        if {f["home"], f["away"]} == {HOME, AWAY}:
            f["home"], f["away"] = AWAY, HOME
    second = []
    for f in first:
        n = f["round_number"]
        if n <= 2:
            day = date(2026, 11, 14)+timedelta(days=(n-1)*7)
            end, hg, ag = day, 0, 0
        else:
            day = date(2027, 2, 26)+timedelta(days=(n-3)*7)
            end, hg, ag = day+timedelta(days=3), None, None
        second.append({
            **f, "round_number": n+15, "home": f["away"], "away": f["home"],
            "window_start": day.isoformat(), "window_end": end.isoformat(),
            "home_goals": hg, "away_goals": ag,
        })
    return first+second


def admit(rows=None, **changes):
    rows = full_calendar() if rows is None else rows
    args = {
        "observed_at": NOW-timedelta(minutes=2),
        "committed_at": NOW-timedelta(minutes=1), "as_of": NOW,
        "facts": rows, "agreed_finished": sum(f["home_goals"] is not None for f in rows),
        "agreed_scheduled": sum(f["home_goals"] is None for f in rows),
        "ids": IDS, "home": HOME, "away": AWAY, "target_round": 18, "target_day": TARGET,
    }
    return admit_rpl_rest_context(**(args | changes))


def test_calendar_window_not_actual_rest_hours():
    result = admit()
    last = date(2026, 11, 21)
    expected = CalendarGap(last, (date(2027, 2, 26)-last).days, (date(2027, 3, 1)-last).days)
    assert result.home == result.away == expected
    assert result.input_cut_at == NOW
    assert admit(list(reversed(full_calendar()))) == result


def test_incomplete_team_coverage_independently_unknown():
    rows = full_calendar()
    missing = next(f for f in rows if HOME in (f["home"], f["away"])
                   and AWAY not in (f["home"], f["away"]) and f["round_number"] == 30)
    result = admit([f for f in rows if f is not missing])
    assert result.home is None and result.away is not None


def test_other_possible_match_before_target_window_refuses_gap():
    rows = full_calendar()
    moved = next(f for f in rows if HOME in (f["home"], f["away"]) and f["round_number"] == 30)
    moved.update(window_start="2027-02-25", window_end="2027-02-28")
    assert admit(rows).home is None


def test_disputed_or_unavailable_score_not_used_as_previous_result():
    rows = full_calendar()
    previous = next(f for f in rows if HOME in (f["home"], f["away"])
                    and f["round_number"] == 17)
    correction = ResultEvidence(
        previous["home"], previous["away"], date.fromisoformat(previous["window_start"]),
        "UNRESOLVED", None, None, NOW,
    )
    assert admit(rows, corrections=(correction,)).home is None
    other = previous["away"] if previous["home"] == HOME else previous["home"]
    assert admit(rows, ids={k: v for k, v in IDS.items() if k != other}).home is None


def test_target_result_or_stale_snapshot_refused():
    with pytest.raises(DataError):
        admit(corrections=(ResultEvidence(HOME, AWAY, NOW.date(), "UNRESOLVED", None, None, NOW),))
    with pytest.raises(DataError):
        admit(observed_at=NOW-timedelta(days=9), committed_at=NOW-timedelta(days=9))


def test_contradicted_later_calendar_fixture_refuses_only_affected_club():
    rows = full_calendar()
    pending = next(f for f in rows if HOME in (f["home"], f["away"])
                   and AWAY not in (f["home"], f["away"]) and f["round_number"] == 30)
    correction = ResultEvidence(
        pending["home"], pending["away"], NOW.date(), "UNRESOLVED", None, None, NOW,
    )
    result = admit(rows, corrections=(correction,))
    assert result.home is None and result.away is not None

"""Synthetic round refresh behavior; no live data."""
from datetime import UTC, date, datetime, timedelta

from football_forecast.research.m4_round_refresh import (
    RefreshAnchor,
    baseline_refresh_status,
    nearest_round_displays,
    refresh_cutoff,
    refresh_period_start,
)
from football_forecast.research.m4_window_calendar import ScheduledDisplay

NOW = datetime(2026, 12, 14, 6, 17, tzinfo=UTC)
DAY = date(2027, 2, 26)
START = datetime(2027, 2, 26, 15, tzinfo=UTC)


def display(round_number=18, day=DAY, clock="18:00"):
    return ScheduledDisplay(round_number, "zenit", "akron", day, clock)


def test_weekly_winter_and_daily_active_season():
    for delay in range(7):
        assert refresh_period_start(NOW + timedelta(days=delay)) == date(2026, 12, 14)
    assert refresh_period_start(NOW + timedelta(days=7)) == date(2026, 12, 21)
    assert refresh_period_start(datetime(2027, 2, 23, tzinfo=UTC)) == date(2027, 2, 22)
    assert refresh_period_start(START) == DAY
    assert refresh_period_start(
        START - timedelta(days=1), spring_result_seen=True,
    ) == DAY - timedelta(days=1)


def test_owner_extra_check_uses_actual_day_without_changing_default_cadence():
    tuesday = NOW + timedelta(days=1)
    assert refresh_period_start(tuesday, extra_check=True) == date(2026, 12, 15)
    assert refresh_period_start(tuesday) == date(2026, 12, 14)
    after_midnight = datetime(2026, 12, 15, 21, tzinfo=UTC)
    assert refresh_period_start(after_midnight, extra_check=True) == date(2026, 12, 16)
    assert refresh_period_start(after_midnight) == date(2026, 12, 14)
    assert refresh_period_start(START, extra_check=True) == DAY


def test_period_boundary_uses_moscow_day_and_not_scheduled_time():
    before = datetime(2026, 12, 20, 20, 59, 59, tzinfo=UTC)
    after = before + timedelta(seconds=1)
    assert refresh_period_start(before) == date(2026, 12, 14)
    assert refresh_period_start(after) == date(2026, 12, 21)
    assert refresh_period_start(datetime(2027, 1, 1, tzinfo=UTC)) == date(2026, 12, 28)
    assert refresh_period_start(datetime(2027, 2, 25, 21, tzinfo=UTC)) == DAY


def test_nearest_round_respects_calendar_and_does_not_skip_current_day():
    postponed = display(18, date(2027, 3, 10))
    near = display(19, date(2027, 3, 5))
    later = display(20, date(2027, 3, 12))
    assert nearest_round_displays((postponed, near, later), NOW) == (near,)
    current = display()
    assert nearest_round_displays((current, near), START+timedelta(hours=1)) == (current,)
    assert nearest_round_displays((current, near), START+timedelta(days=1)) == (near,)


def test_unconfirmed_window_never_crosses_conservative_cutoff():
    anchor = RefreshAnchor("original", 18, DAY, DAY+timedelta(days=3))
    assert refresh_cutoff(display(clock="TBA"), anchor, NOW) == datetime(
        2027, 2, 25, 21, tzinfo=UTC,
    )
    assert refresh_cutoff(display(), anchor, START) is None
    assert refresh_cutoff(display(day=DAY+timedelta(days=5)), anchor, NOW) is None
    assert refresh_cutoff(display(round_number=19), anchor, NOW) is None


def test_confirmed_schedule_must_match_and_still_have_fifteen_minutes():
    anchor = RefreshAnchor("original", 18, DAY, DAY+timedelta(days=3),
                           "schedule", 18, DAY, START)
    assert refresh_cutoff(display(), anchor, START-timedelta(minutes=15)) == START
    assert refresh_cutoff(display(), anchor, START-timedelta(minutes=14)) is None
    assert refresh_cutoff(display(clock="TBA"), anchor, NOW) is None
    assert refresh_cutoff(display(clock="18:30"), anchor, NOW) is None
    assert refresh_cutoff(display(day=DAY+timedelta(days=1)), anchor, NOW) is None
    moved = RefreshAnchor("original", 18, DAY, DAY+timedelta(days=3),
                          "schedule2", 19, DAY+timedelta(days=5), None)
    assert refresh_cutoff(display(19, DAY+timedelta(days=5), "TBA"), moved, NOW)
    assert refresh_cutoff(display(), moved, NOW) is None


def test_baseline_status_does_not_claim_a_new_forecast():
    forecast = ("FORECAST", None, "home", "away", .5, .3, .2, 1.2, .8)
    abstain = ("ABSTAIN", "UNKNOWN_MODEL_CLUB_ID", "home", "away", *([None]*5))
    assert baseline_refresh_status(forecast, forecast) == "UNCHANGED_FORECAST"
    assert baseline_refresh_status(abstain, abstain) == "UNCHANGED_ABSTENTION"
    assert baseline_refresh_status(abstain, forecast) == "INPUT_OR_OUTPUT_CHANGED"
    assert baseline_refresh_status(forecast, (*forecast[:4], .6, .2, .2, 1.2, .8)
                                   ) == "INPUT_OR_OUTPUT_CHANGED"

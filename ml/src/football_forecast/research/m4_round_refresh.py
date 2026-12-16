"""Round-focused rechecks of the frozen baseline, not a dynamic model.

The caller supplies current eligible calendar displays and independently
corroborated schedule lineage. No network, DB writes or clock overrides.
"""
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_window_calendar import MSK, ScheduledDisplay
from football_forecast.research.m4_window_kickoff import day_cutoff


@dataclass(frozen=True, slots=True)
class RefreshAnchor:
    original_id: str
    round_number: int
    window_start: date
    window_end: date
    schedule_id: str | None = None
    schedule_round: int | None = None
    agreed_day: date | None = None
    agreed_kickoff: datetime | None = None


def nearest_round_displays(
    displays: tuple[ScheduledDisplay, ...], observed_at: datetime,
) -> tuple[ScheduledDisplay, ...]:
    """Do not advance to the next round merely because a day cutoff passed."""
    if not isinstance(observed_at, datetime) or observed_at.tzinfo != UTC:
        raise DataError("M4_ROUND_REFRESH_CLOCK")
    today = observed_at.astimezone(MSK).date()
    eligible = tuple(row for row in displays if row.local_day >= today)
    if not eligible:
        return ()
    number = min(eligible, key=lambda row: (row.local_day, row.round_number)).round_number
    return tuple(sorted((row for row in eligible if row.round_number == number),
                        key=lambda row: row.key))


def refresh_period_start(
    observed_at: datetime, *, spring_result_seen: bool = False, extra_check: bool = False,
) -> date:
    """Start of the actual Moscow cadence period, never a backdated check.

    Before the reviewed spring restart, use Monday of the observed week.
    A delayed scheduled run can fill that week's missing original checks.
    The serialized runner excludes checks already recorded in the period;
    the database still assigns and validates the real server date.
    An explicitly owner-requested extra check uses the actual day only.
    """
    if not isinstance(observed_at, datetime) or observed_at.tzinfo != UTC:
        raise DataError("M4_ROUND_REFRESH_CLOCK")
    today = observed_at.astimezone(MSK).date()
    if extra_check or spring_result_seen or today >= date(2027, 2, 26):
        return today
    return today - timedelta(days=today.weekday())


def refresh_cutoff(
    row: ScheduledDisplay, anchor: RefreshAnchor, observed_at: datetime,
) -> datetime | None:
    """Conservative baseline recheck only; no permission for late-slot writes."""
    if not isinstance(observed_at, datetime) or observed_at.tzinfo != UTC:
        raise DataError("M4_ROUND_REFRESH_CLOCK")
    if anchor.schedule_id is None:
        if (row.round_number != anchor.round_number
                or not anchor.window_start <= row.local_day <= anchor.window_end):
            return None
        cutoff = day_cutoff(anchor.window_start)
    else:
        if row.round_number != anchor.schedule_round or row.local_day != anchor.agreed_day:
            return None
        if anchor.agreed_kickoff is not None:
            if row.candidate_kickoff != anchor.agreed_kickoff:
                return None
            cutoff = anchor.agreed_kickoff
        else:
            cutoff = day_cutoff(row.local_day)
    return cutoff if observed_at + timedelta(minutes=15) <= cutoff else None


def baseline_refresh_status(original: tuple, recalculated: tuple) -> str:
    """No copies of identical probabilities, no implicit replacement of abstentions."""
    if len(original) != 9 or len(recalculated) != 9:
        raise DataError("M4_ROUND_REFRESH_DECISION_SHAPE")
    if original[:4] != recalculated[:4]:
        return "INPUT_OR_OUTPUT_CHANGED"
    for old, new in zip(original[4:], recalculated[4:], strict=True):
        if old is None or new is None:
            if old is not new:
                return "INPUT_OR_OUTPUT_CHANGED"
        elif abs(old - new) > 1e-12:
            return "INPUT_OR_OUTPUT_CHANGED"
    if original[0] == "ABSTAIN":
        return "UNCHANGED_ABSTENTION"
    if original[0] != "FORECAST":
        raise DataError("M4_ROUND_REFRESH_DECISION_KIND")
    return "UNCHANGED_FORECAST"

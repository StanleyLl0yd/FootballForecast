"""Corroborate exact *scheduled* kickoff per already tracked match.

No result, actual kickoff, model, database or holdout reads. The MatchTV
clock alone cannot certify a time. An authenticated OpenFoot Starter
current-season response must agree on directed names, stable IDs and UTC.
"""
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_postmatch_sources import (
    OpenFootObservationRefused,
    _openfoot_rows,
)
from football_forecast.research.m4_future_rpl_identity import _club
from football_forecast.research.m4_future_rpl_source import (
    COMPETITION,
    SEASON,
    _json,
    _utc,
    future_source_rows,
)
from football_forecast.research.m4_future_shadow import PROVIDER_ID_CHARS
from football_forecast.research.m4_window_calendar import (
    MSK,
    ScheduledDisplay,
    WindowFixture,
    planned_window,
)


def _valid_id(value):
    return (type(value) is str and 2 <= len(value) <= 160
            and all(char in PROVIDER_ID_CHARS for char in value))


def corroborate_scheduled_day(
    raw: bytes, candidates: tuple[ScheduledDisplay, ...], ids: dict[str, str],
    observed_at: datetime,
) -> dict[str, str]:
    """Return only exact agreed fixture key -> provider match ID; no all-or-nothing."""
    rows = future_source_rows(raw)
    meta = _json(raw)["meta"]
    if (meta["access"].get("plan") != "starter"
            or meta.get("unavailable") not in (None, [], {})):
        raise DataError("M4_WINDOW_EXACT_SOURCE_SCOPE")
    scope = meta.get("scope")
    if scope is not None and (type(scope) is not dict or scope.get("window") is not None):
        raise DataError("M4_WINDOW_EXACT_SOURCE_SCOPE")
    pagination = meta.get("pagination")
    if pagination is not None and (
        type(pagination) is not dict or pagination.get("next_cursor") not in (None, "")
        or pagination.get("has_more") not in (None, False)
        or pagination.get("hasNextPage") not in (None, False)
    ):
        raise DataError("M4_WINDOW_EXACT_SOURCE_SCOPE")
    if not isinstance(observed_at, datetime) or observed_at.tzinfo != UTC:
        raise DataError("M4_WINDOW_EXACT_CLOCK")
    # Any duplicate provider match ID or repeated directed pair is ambiguous.
    identifiers = Counter(row.get("id") for row in rows
                          if type(row) is dict and _valid_id(row.get("id")))
    pairs = []
    for row in rows:
        if type(row) is not dict or row.get("competitionId") != COMPETITION:
            raise DataError("M4_WINDOW_EXACT_SOURCE_SCOPE")
        if row.get("season") != SEASON:
            raise DataError("M4_WINDOW_EXACT_SOURCE_SCOPE")
        try:
            home, away = row["homeTeam"], row["awayTeam"]
            pair = (_club(home["name"]), _club(away["name"]))
        except (DataError, KeyError, TypeError):
            continue
        pairs.append((pair, row))
    occurrences = Counter(pair for pair, _ in pairs)
    result = {}
    for candidate in candidates:
        target = candidate.candidate_kickoff
        pair = (candidate.home, candidate.away)
        if target is None or observed_at + timedelta(minutes=15) > target:
            continue
        if occurrences[pair] != 1:
            continue
        row = next(row for key, row in pairs if key == pair)
        match_id = row.get("id")
        if not _valid_id(match_id) or identifiers[match_id] != 1:
            continue
        if row.get("status") != "scheduled":
            continue
        score = row.get("score")
        if score is not None and (type(score) is not dict
                                  or any(score.get(k) is not None for k in ("home", "away"))):
            continue
        try:
            actual = _utc(row.get("kickoffAt"))
        except DataError:
            continue
        if actual != target:
            continue
        h, a = row["homeTeam"].get("id"), row["awayTeam"].get("id")
        if (not _valid_id(h) or not _valid_id(a) or h == a
                or h != ids.get(candidate.home) or a != ids.get(candidate.away)):
            continue
        result[candidate.key] = match_id
    return result


def pending_schedule_days(
    displays: tuple[ScheduledDisplay, ...],
    tracked: dict[str, tuple[int | None, datetime | None]],
    observed_at: datetime,
) -> dict[str, list[ScheduledDisplay]]:
    """Only changed future tracked exact clocks, at most four UTC dates."""
    days: dict[str, list[ScheduledDisplay]] = {}
    cutoff = observed_at + timedelta(minutes=15)
    for display in displays:
        target = display.candidate_kickoff
        prior = tracked.get(display.key)
        if prior is None or target is None or cutoff > target:
            continue
        if prior[1] is not None and cutoff > prior[1]:
            continue
        if prior == (display.round_number, target):
            continue
        days.setdefault(target.date().isoformat(), []).append(display)
    return {day: days[day] for day in sorted(days)[:4]}


@dataclass(frozen=True, slots=True)
class CalendarAnchor:
    original: WindowFixture
    last_round: int | None = None
    last_day: date | None = None
    last_kickoff: datetime | None = None


@dataclass(frozen=True, slots=True)
class CalendarAgreement:
    match_id: str
    scheduled_day: date
    scheduled_kickoff: datetime | None


def day_cutoff(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=MSK).astimezone(UTC)


def pending_calendar_dates(
    displays: tuple[ScheduledDisplay, ...],
    tracked: dict[str, CalendarAnchor],
    observed_at: datetime,
) -> tuple[ScheduledDisplay, ...]:
    """Only material day/round changes or otherwise uncovered next-round pairs.

    An ordinary TBA within a reviewed window requires no extra source call.
    Refuse after an earlier confirmed schedule's conservative cutoff.
    """
    cutoff = observed_at + timedelta(minutes=15)
    future = [row for row in displays if cutoff <= day_cutoff(row.local_day)]
    if not future:
        return ()
    next_round = min(row.round_number for row in future)
    result = []
    for row in future:
        prior = tracked.get(row.key)
        if prior is None:
            planned = planned_window(row)
            if row.round_number != next_round or (
                planned.window_start <= row.local_day <= planned.window_end
                and cutoff <= planned.earliest_utc
            ):
                continue
        elif prior.last_day is not None:
            if cutoff > (prior.last_kickoff or day_cutoff(prior.last_day)):
                continue
            if (prior.last_round, prior.last_day) == (row.round_number, row.local_day):
                # If an exact clock disappears, preserve the old observation
                # but allow a new explicitly date-only corroboration.
                if prior.last_kickoff is None or row.candidate_kickoff is not None:
                    continue
        elif (prior.original.round_number == row.round_number
              and prior.original.window_start <= row.local_day <= prior.original.window_end):
            continue
        result.append(row)
    return tuple(sorted(result, key=lambda row: (row.local_day, row.key)))


def corroborate_calendar_day(
    raw: bytes, display: ScheduledDisplay, home_id: str, away_id: str,
    observed_at: datetime, known_match_id: str | None = None,
) -> CalendarAgreement | None:
    """One permitted Starter current-season home club page.

    Confirm the reported Moscow calendar day, not a time unless both
    publishers explicitly agree. No played/non-target outcome interpretation.
    """
    if (not _valid_id(home_id) or not _valid_id(away_id) or home_id == away_id
            or not isinstance(observed_at, datetime) or observed_at.tzinfo != UTC
            or observed_at + timedelta(minutes=15) > day_cutoff(display.local_day)):
        return None
    try:
        rows = _openfoot_rows(raw, 30, team_page=True)
    except OpenFootObservationRefused as exc:
        if exc.category == "EMPTY":
            return None
        raise
    identifiers = set()
    matched = []
    for row in rows:
        if (type(row) is not dict or row.get("competitionId") != COMPETITION
                or row.get("season") != SEASON or not _valid_id(row.get("id"))
                or row["id"] in identifiers):
            raise DataError("M4_WINDOW_DATE_SOURCE_SCOPE")
        identifiers.add(row["id"])
        home, away = row.get("homeTeam"), row.get("awayTeam")
        if (type(home) is not dict or type(away) is not dict
                or not _valid_id(home.get("id")) or not _valid_id(away.get("id"))
                or home["id"] == away["id"] or home_id not in (home["id"], away["id"])):
            raise DataError("M4_WINDOW_DATE_SOURCE_SCOPE")
        if (home["id"], away["id"]) == (home_id, away_id):
            matched.append(row)
    if len(matched) != 1:
        return None
    row = matched[0]
    try:
        pair = (_club(row["homeTeam"].get("name")), _club(row["awayTeam"].get("name")))
        reported = _utc(row.get("kickoffAt"))
    except DataError:
        return None
    if (pair != (display.home, display.away)
            or (known_match_id is not None and row["id"] != known_match_id)
            or row.get("status") != "scheduled"
            or row.get("resultKind") is not None
            or any(row.get(k) not in (None, False) for k in (
                "awarded", "technical", "abandoned", "walkover", "cancelled",
                "annulled", "revised",
            ))
            or reported.astimezone(MSK).date() != display.local_day):
        return None
    score = row.get("score")
    if score is not None and (type(score) is not dict
                              or any(score.get(k) is not None for k in ("home", "away"))):
        return None
    exact = reported if reported == display.candidate_kickoff else None
    return CalendarAgreement(row["id"], display.local_day, exact)

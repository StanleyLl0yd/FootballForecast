"""Corroborate exact *scheduled* kickoff per already tracked match.

No result, actual kickoff, model, database or holdout reads. The MatchTV
clock alone cannot certify a time. An authenticated OpenFoot Starter
current-season response must agree on directed names, stable IDs and UTC.
"""
from collections import Counter
from datetime import UTC, datetime, timedelta

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_future_rpl_identity import _club
from football_forecast.research.m4_future_rpl_source import (
    COMPETITION,
    SEASON,
    _json,
    _utc,
    future_source_rows,
)
from football_forecast.research.m4_future_shadow import PROVIDER_ID_CHARS
from football_forecast.research.m4_window_calendar import ScheduledDisplay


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

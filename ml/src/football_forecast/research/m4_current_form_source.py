"""Admission of current-season factual snapshots for the fixed form challenger.

No network, database access, holdout rows or forecast writes. The protected
caller must select the latest immutable primary snapshot and the latest
result observations available before the input cut, not merge old snapshots.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_current_catalog import RSSSF_CLUBS
from football_forecast.research.m4_current_form import CurrentForm, CurrentScore
from football_forecast.research.m4_window_calendar import MSK, unambiguous_provider_ids

CLUBS = frozenset(RSSSF_CLUBS.values())
SEASON_START = date(2026, 7, 1)
SEASON_END = date(2027, 7, 1)
RESTART = date(2027, 2, 26)
FACT_KEYS = frozenset((
    "round_number", "home", "away", "window_start", "window_end",
    "home_goals", "away_goals",
))


@dataclass(frozen=True, slots=True)
class ResultEvidence:
    """Latest current-season result observation from either private result ledger."""

    home: str
    away: str
    day: date
    state: str
    home_goals: int | None
    away_goals: int | None
    committed_at: datetime


def _day(value: object) -> date:
    if type(value) is not str:
        raise DataError("M4 form source: invalid date")
    try:
        result = date.fromisoformat(value)
    except ValueError as exc:
        raise DataError("M4 form source: invalid date") from exc
    if result.isoformat() != value or not SEASON_START <= result < SEASON_END:
        raise DataError("M4 form source: date outside current season")
    return result


def _score(h, a) -> bool:
    return all(type(g) is int and 0 <= g <= 20 for g in (h, a))


def admit_current_form(
    *,
    observed_at: datetime,
    committed_at: datetime,
    as_of: datetime,
    facts: list,
    agreed_finished: int,
    agreed_scheduled: int,
    ids: dict[str, str],
    home: str,
    away: str,
    target_round: int,
    target_day: date,
    corrections: tuple[ResultEvidence, ...] = (),
) -> CurrentForm:
    """Build only from a prior primary snapshot; no stale or resurrected scores.

    The target must still be a scheduled fact in that snapshot. Separate
    supplements are not inputs to this first prospective method. Missing
    source agreement does not imply a result or zero goals.
    """
    if any(not isinstance(t, datetime) or t.tzinfo != UTC
           for t in (observed_at, committed_at, as_of)):
        raise DataError("M4 form source: UTC evidence required")
    if not observed_at <= committed_at <= as_of:
        raise DataError("M4 form source: future observation")
    if committed_at - observed_at > timedelta(hours=2):
        raise DataError("M4 form source: late ingestion")
    today = as_of.astimezone(MSK).date()
    observed_day = observed_at.astimezone(MSK).date()
    max_age = timedelta(days=8 if today < RESTART else 2)
    if not SEASON_START <= observed_day <= today < SEASON_END or as_of-observed_at > max_age:
        raise DataError("M4 form source: stale or out-of-season snapshot")
    if (type(ids) is not dict or unambiguous_provider_ids(ids.items()) != ids
            or home == away or home not in ids or away not in ids
            or type(target_round) is not int or not 18 <= target_round <= 30
            or type(target_day) is not date or not today < target_day < SEASON_END):
        raise DataError("M4 form source: target identity or date")
    if (type(facts) is not list or not 1 <= len(facts) <= 240
            or any(type(n) is not int or not 0 <= n <= 240
                   for n in (agreed_finished, agreed_scheduled))
            or len(facts) != agreed_finished + agreed_scheduled
            or type(corrections) is not tuple or len(corrections) > 480):
        raise DataError("M4 form source: invalid snapshot shape")
    by_pair = defaultdict(list)
    for result in corrections:
        if (not isinstance(result, ResultEvidence)
                or type(result.home) is not str or type(result.away) is not str
                or result.home not in CLUBS or result.away not in CLUBS
                or result.home == result.away or type(result.day) is not date
                or not SEASON_START <= result.day <= today
                or not isinstance(result.committed_at, datetime)
                or result.committed_at.tzinfo != UTC or result.committed_at > as_of
                or result.day > result.committed_at.astimezone(MSK).date()
                or result.state not in ("AGREED", "ADVERSE", "UNRESOLVED")
                or (result.state == "AGREED" and not _score(result.home_goals, result.away_goals))
                or (result.state != "AGREED"
                    and (result.home_goals is not None or result.away_goals is not None))):
            raise DataError("M4 form source: invalid result evidence")
        by_pair[result.home, result.away].append(result)
    if (home, away) in by_pair:
        raise DataError("M4 form source: target has result evidence")
    seen = set()
    round_clubs = Counter()
    daily = Counter()
    scores = []
    finished = 0
    target_seen = False
    for fact in facts:
        if type(fact) is not dict or set(fact) != FACT_KEYS:
            raise DataError("M4 form source: invalid fact shape")
        h, a, number = fact["home"], fact["away"], fact["round_number"]
        if (type(h) is not str or type(a) is not str or h not in CLUBS or a not in CLUBS
                or h == a or type(number) is not int or not 1 <= number <= 30
                or (h, a) in seen):
            raise DataError("M4 form source: duplicate or invalid pair")
        seen.add((h, a))
        for club in (h, a):
            round_clubs[number, club] += 1
            if round_clubs[number, club] > 1:
                raise DataError("M4 form source: conflicting round identity")
        start, end = _day(fact["window_start"]), _day(fact["window_end"])
        if not 0 <= (end-start).days <= 14:
            raise DataError("M4 form source: invalid window")
        hg, ag = fact["home_goals"], fact["away_goals"]
        scheduled = hg is None and ag is None
        if scheduled:
            if end < observed_day:
                raise DataError("M4 form source: expired scheduled fact")
        else:
            if not _score(hg, ag) or start != end or end > observed_day:
                raise DataError("M4 form source: invalid score")
            finished += 1
        if (h, a) == (home, away):
            if not scheduled or number != target_round or not start <= target_day <= end:
                raise DataError("M4 form source: target no longer agrees")
            target_seen = True
        if scheduled:
            continue
        for club in (h, a):
            daily[end, club] += 1
            if daily[end, club] > 1:
                raise DataError("M4 form source: conflicting daily identity")
        # No same-day outcomes, missing identities or disputed/revised results.
        if end >= min(today, observed_day) or h not in ids or a not in ids:
            continue
        if any((e.state, e.day, e.home_goals, e.away_goals) != ("AGREED", end, hg, ag)
               for e in by_pair[h, a]):
            continue
        scores.append(CurrentScore("2026/27", h, a, end, hg, ag, "AGREED"))
    if finished != agreed_finished:
        raise DataError("M4 form source: inconsistent result count")
    if not target_seen:
        raise DataError("M4 form source: target absent")
    return CurrentForm(
        observed_at, committed_at,
        tuple(sorted(scores, key=lambda row: (row.day, row.home, row.away))),
    )

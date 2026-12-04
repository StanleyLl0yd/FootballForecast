"""Reviewed prospective full-round schedules; no source observations or results."""
from datetime import datetime
from types import MappingProxyType

from football_forecast.data.contracts import DataError

# Round 15 is the immutable first A5 cohort; preserve its exact slots.
# Round 17 was checked on 2026-12-04 against the independent current-season
# MatchTV and Championat calendars. UTC = Moscow time minus three hours.
_ROUNDS = {
    15: (
        ("2026-11-20T16:30:00Z", "rostov", "krylya"),
        ("2026-11-21T10:00:00Z", "orenburg", "baltika"),
        ("2026-11-21T12:15:00Z", "akron", "fakel"),
        ("2026-11-21T14:30:00Z", "rubin", "zenit"),
        ("2026-11-21T16:45:00Z", "cska", "akhmat"),
        ("2026-11-22T11:00:00Z", "dynamo_moscow", "krasnodar"),
        ("2026-11-22T13:30:00Z", "dynamo_makhachkala", "spartak"),
        ("2026-11-22T16:00:00Z", "rodina", "lokomotiv"),
    ),
    17: (
        ("2026-12-04T16:30:00Z", "dynamo_makhachkala", "krylya"),
        ("2026-12-05T10:00:00Z", "akron", "orenburg"),
        ("2026-12-05T12:15:00Z", "rodina", "cska"),
        ("2026-12-05T14:30:00Z", "zenit", "baltika"),
        ("2026-12-05T16:45:00Z", "akhmat", "lokomotiv"),
        ("2026-12-06T11:30:00Z", "fakel", "rostov"),
        ("2026-12-06T14:00:00Z", "spartak", "dynamo_moscow"),
        ("2026-12-06T16:30:00Z", "krasnodar", "rubin"),
    ),
}


def round_directed(round_number: int):
    if type(round_number) is not int or round_number not in _ROUNDS:
        raise DataError("M4: unreviewed prospective round")
    rows = _ROUNDS[round_number]
    slots = {slot: (home, away) for slot, home, away in rows}
    if (len(rows) != 8 or len(slots) != 8
            or len({club for pair in slots.values() for club in pair}) != 16):
        raise DataError("M4: invalid reviewed full-round schedule")
    return MappingProxyType(slots)


def round_calendar(round_number: int) -> dict[str, tuple[str, ...]]:
    calendar: dict[str, list[str]] = {}
    for slot in sorted(round_directed(round_number)):
        calendar.setdefault(slot[:10], []).append(slot[11:16])
    return {day: tuple(times) for day, times in calendar.items()}


def round_first_kickoff(round_number: int) -> datetime:
    return datetime.fromisoformat(min(round_directed(round_number)).replace("Z", "+00:00"))

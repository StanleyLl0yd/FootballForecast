"""Corroborated private current-season facts, independent of forecast ledgers."""
import re
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_future_rpl_independent import MAX_CALENDAR_BYTES, VisibleText
from football_forecast.research.m4_rsssf_current import current_rsssf_candidates
from football_forecast.research.m4_window_calendar import (
    _DAY,
    _NAME_TO_SLUG,
    _PAIR,
    _ROUND,
    _SCORE_PAIR,
    _WINDOWS,
    MONTHS,
    MSK,
    WEEKDAYS,
)

RSSSF_CLUBS = {
    "Ahmat": "akhmat", "Akron": "akron", "Baltika": "baltika", "CSKA": "cska",
    "Dinamo Mh": "dynamo_makhachkala", "Dinamo Ms": "dynamo_moscow",
    "Fakel": "fakel", "Krasnodar": "krasnodar", "Krylja S.": "krylya",
    "Lokomotiv": "lokomotiv", "Orenburg": "orenburg", "Rodina": "rodina",
    "Rostov": "rostov", "Rubin": "rubin", "Spartak": "spartak", "Zenit": "zenit",
}
ADVERSE = re.compile(
    r"техническ|присужд|аннулир|не состоял|отмен[её]н|прерван|дисквалифиц",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class CalendarFact:
    round_number: int
    home: str
    away: str
    day: date
    goals: tuple[int, int] | None


@dataclass(frozen=True, slots=True)
class CurrentFact:
    round_number: int
    home: str
    away: str
    window_start: str
    window_end: str
    home_goals: int | None
    away_goals: int | None


def matchtv_candidates(raw: bytes, today: date) -> dict[tuple[str, str], CalendarFact]:
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_CALENDAR_BYTES:
        raise DataError("CURRENT_MATCHTV_ENVELOPE")
    parser = VisibleText()
    parser.feed(raw.decode("utf-8", "strict"))
    visible = re.sub(r"\s+", " ", " ".join(parser.fragments))
    headings = list(_ROUND.finditer(visible))
    rounds = Counter(int(m[1]) for m in headings)
    rows = []
    for index, heading in enumerate(headings):
        number = int(heading[1])
        if not 1 <= number <= 30 or rounds[number] != 1:
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(visible)
        section = visible[heading.end():end]
        days = list(_DAY.finditer(section))
        for i, marker in enumerate(days):
            month = MONTHS.index(marker[2].casefold()) + 1
            try:
                day = date(2026 if month >= 7 else 2027, month, int(marker[1]))
            except ValueError:
                continue
            if WEEKDAYS[day.weekday()] != marker[3].casefold():
                continue
            finish = days[i + 1].start() if i + 1 < len(days) else len(section)
            segment = section[marker.end():finish]
            if ADVERSE.search(segment):
                continue
            for pattern, scored in ((_SCORE_PAIR, True), (_PAIR, False)):
                for match in pattern.finditer(segment):
                    home, away = (_NAME_TO_SLUG[match[k].casefold()] for k in ("home", "away"))
                    if home == away:
                        continue
                    goals = (int(match["h"]), int(match["a"])) if scored else None
                    if goals is not None and (day > today or max(goals) > 20):
                        continue
                    rows.append(CalendarFact(number, home, away, day, goals))
    pairs = Counter((row.home, row.away) for row in rows)
    clubs = Counter((row.round_number, club) for row in rows for club in (row.home, row.away))
    return {
        (row.home, row.away): row for row in rows
        if pairs[row.home, row.away] == 1
        and clubs[row.round_number, row.home] == clubs[row.round_number, row.away] == 1
    }


def corroborate_current_catalog(rsssf: bytes, matchtv: bytes, observed_at: datetime):
    if (not isinstance(observed_at, datetime) or observed_at.tzinfo != UTC
            or not date(2026, 7, 1) <= observed_at.astimezone(MSK).date() < date(2027, 7, 1)):
        raise DataError("CURRENT_CATALOG_CLOCK")
    today = observed_at.astimezone(MSK).date()
    candidates = current_rsssf_candidates(rsssf, today)
    calendar = matchtv_candidates(matchtv, today)
    accepted = []
    for row in candidates:
        home, away = RSSSF_CLUBS[row.home], RSSSF_CLUBS[row.away]
        other = calendar.get((home, away))
        if other is None or other.round_number != row.round_number:
            continue
        if row.home_goals is not None:
            if (other.goals != (row.home_goals, row.away_goals)
                    or other.day != row.window_start or row.window_start != row.window_end):
                continue
            start, end = row.window_start, row.window_end
        else:
            if other.goals is not None or row.window_end < today:
                continue
            if not row.window_start <= other.day <= row.window_end:
                continue
            if row.round_number in _WINDOWS:
                bounds = tuple(map(date.fromisoformat, _WINDOWS[row.round_number]))
                if not bounds[0] <= row.window_start <= row.window_end <= bounds[1]:
                    continue
            start, end = row.window_start, row.window_end
        accepted.append(CurrentFact(
            row.round_number, home, away, start.isoformat(), end.isoformat(),
            row.home_goals, row.away_goals,
        ))
    if not accepted:
        raise DataError("CURRENT_CATALOG_NO_AGREEMENT")
    accepted.sort(key=lambda row: (row.round_number, row.home, row.away))
    return {
        "facts": [asdict(row) for row in accepted],
        "rsssf_unique_candidates": len(candidates),
        "matchtv_unique_candidates": len(calendar),
        "agreed_finished": sum(row.home_goals is not None for row in accepted),
        "agreed_scheduled": sum(row.home_goals is None for row in accepted),
        "excluded": 240 - len(accepted),
    }

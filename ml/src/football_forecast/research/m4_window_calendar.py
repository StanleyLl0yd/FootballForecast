"""Private prospective RPL discovery with date windows, not invented kickoffs.

The live current-season publisher supplies directed scheduled fixtures.
Published season windows are conservative metadata, not match timestamps.
No model, database, network, results, or consumed holdout access here.
"""
import re
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_future_rpl_independent import (
    MATCHTV_NAMES,
    MAX_CALENDAR_BYTES,
    VisibleText,
)

# Published 2026/27 season windows: PFC CSKA calendar announcement
# (24 June 2026), corroborated by the Sport-Express season calendar.
# These are planned ranges, NOT independently confirmed exact match times.
_WINDOWS = {
    18: ("2027-02-26", "2027-03-01"),
    19: ("2027-03-05", "2027-03-08"),
    20: ("2027-03-12", "2027-03-15"),
    21: ("2027-03-19", "2027-03-21"),
    22: ("2027-04-02", "2027-04-05"),
    23: ("2027-04-09", "2027-04-12"),
    24: ("2027-04-16", "2027-04-19"),
    25: ("2027-04-23", "2027-04-26"),
    26: ("2027-04-30", "2027-05-03"),
    27: ("2027-05-07", "2027-05-10"),
    28: ("2027-05-14", "2027-05-17"),
    29: ("2027-05-21", "2027-05-24"),
    30: ("2027-05-29", "2027-05-29"),
}
MSK = timezone(timedelta(hours=3))
MONTHS = (
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
)
WEEKDAYS = (
    "понедельник", "вторник", "среда", "четверг",
    "пятница", "суббота", "воскресенье",
)
_NAME_TO_SLUG = {name.casefold(): slug for slug, name in MATCHTV_NAMES.items()}
_NAMES = "|".join(re.escape(name) for name in sorted(
    MATCHTV_NAMES.values(), key=len, reverse=True
))
_ROUND = re.compile(r"(?<!\w)Тур\s+([1-9]\d?)(?!\d)", re.IGNORECASE)
_DAY = re.compile(
    r"(?<!\d)(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+("
    + "|".join(WEEKDAYS) + r")(?!\w)", re.IGNORECASE,
)
_PAIR = re.compile(
    rf"(?<!\w)(?P<home>{_NAMES})\s+(?P<away>{_NAMES})\s+"
    r"(?P<clock>TBA|(?:[01]\d|2[0-3]):[0-5]\d)(?![\w:])",
    re.IGNORECASE,
)


_SCORE_PAIR = re.compile(
    rf"(?<!\w)(?P<home>{_NAMES})\s+(?P<h>\d{{1,2}})\s+"
    rf"(?P<away>{_NAMES})\s+(?P<a>\d{{1,2}})(?![\w:])",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class WindowFixture:
    round_number: int
    home: str
    away: str
    window_start: date
    window_end: date

    @property
    def key(self) -> str:
        # Directed pairs occur once per double round-robin season.
        return f"rpl-2026-27-{self.home}-{self.away}"

    @property
    def earliest_utc(self) -> datetime:
        return datetime.combine(self.window_start, time.min, tzinfo=MSK).astimezone(UTC)


@dataclass(frozen=True, slots=True)
class ScheduledDisplay:
    round_number: int
    home: str
    away: str
    local_day: date
    clock: str

    @property
    def key(self) -> str:
        return f"rpl-2026-27-{self.home}-{self.away}"

    @property
    def candidate_kickoff(self) -> datetime | None:
        # Even a displayed clock is not yet a corroborated scheduled time.
        if self.clock.upper() == "TBA" or self.clock == "00:00":
            return None
        return datetime.combine(
            self.local_day, time.fromisoformat(self.clock), tzinfo=MSK,
        ).astimezone(UTC)


def scheduled_displays(raw: bytes, observed_at: datetime) -> tuple[ScheduledDisplay, ...]:
    """Parse only scheduled rows of the 2027 part of the current season."""
    if (type(raw) is not bytes or not 1 <= len(raw) <= MAX_CALENDAR_BYTES
            or not isinstance(observed_at, datetime) or observed_at.tzinfo != UTC):
        raise DataError("M4_WINDOW_INVALID_SOURCE")
    try:
        parser = VisibleText()
        parser.feed(raw.decode("utf-8", errors="strict"))
        visible = re.sub(r"\s+", " ", " ".join(parser.fragments))
    except (UnicodeError, ValueError) as exc:
        raise DataError("M4_WINDOW_INVALID_SOURCE") from exc
    headings = list(_ROUND.finditer(visible))
    rounds = Counter(int(m[1]) for m in headings)
    candidates = []
    scored_pairs = set()
    for index, heading in enumerate(headings):
        number = int(heading[1])
        if number not in _WINDOWS or rounds[number] != 1:
            continue
        section = visible[heading.end():headings[index + 1].start()
                          if index + 1 < len(headings) else len(visible)]
        days = list(_DAY.finditer(section))
        for day_index, marker in enumerate(days):
            try:
                local_day = date(2027, MONTHS.index(marker[2].casefold()) + 1, int(marker[1]))
            except ValueError:
                continue
            if (not date(2027, 1, 1) <= local_day < date(2027, 7, 1)
                    or WEEKDAYS[local_day.weekday()] != marker[3].casefold()):
                continue
            segment = section[marker.end():days[day_index + 1].start()
                              if day_index + 1 < len(days) else len(section)]
            for pair in _SCORE_PAIR.finditer(segment):
                home, away = (_NAME_TO_SLUG[pair[k].casefold()] for k in ("home", "away"))
                scored_pairs.add(f"rpl-2026-27-{home}-{away}")
            for pair in _PAIR.finditer(segment):
                home, away = (_NAME_TO_SLUG[pair[k].casefold()] for k in ("home", "away"))
                if home != away:
                    candidates.append(ScheduledDisplay(
                        number, home, away, local_day, pair["clock"],
                    ))
    by_pair = Counter(f.key for f in candidates)
    by_club = Counter((f.round_number, club) for f in candidates for club in (f.home, f.away))
    return tuple(
        f for f in candidates if by_pair[f.key] == 1 and f.key not in scored_pairs
        and by_club[f.round_number, f.home] == by_club[f.round_number, f.away] == 1
    )


def planned_window(row: ScheduledDisplay) -> WindowFixture:
    start, end = map(date.fromisoformat, _WINDOWS[row.round_number])
    return WindowFixture(row.round_number, row.home, row.away, start, end)


def discover_window_fixtures(raw: bytes, observed_at: datetime) -> tuple[WindowFixture, ...]:
    """Independently admit valid matches in the next available future round.

    Missing, scored, repeated or conflicting pairs are not admitted. No
    eight-match completeness gate. A displayed hour is not certified here.
    """
    eligible = []
    for row in scheduled_displays(raw, observed_at):
        fixture = planned_window(row)
        if (fixture.window_start <= row.local_day <= fixture.window_end
                and observed_at + timedelta(minutes=15) <= fixture.earliest_utc):
            eligible.append(fixture)
    if not eligible:
        return ()
    next_round = min(f.round_number for f in eligible)
    return tuple(sorted((f for f in eligible if f.round_number == next_round),
                        key=lambda f: f.key))


def unambiguous_provider_ids(rows) -> dict[str, str]:
    """Reuse previously verified private club-ID anchors, never infer by name."""
    by_slug: dict[str, set[str]] = {}
    by_id: dict[str, set[str]] = {}
    for slug, provider_id in rows:
        if slug not in MATCHTV_NAMES or type(provider_id) is not str or not provider_id:
            continue
        by_slug.setdefault(slug, set()).add(provider_id)
        by_id.setdefault(provider_id, set()).add(slug)
    return {
        slug: next(iter(ids)) for slug, ids in by_slug.items()
        if len(ids) == 1 and len(by_id[next(iter(ids))]) == 1
    }


def reviewed_model_ids(ids: dict[str, str], model_ids: set[str]) -> dict[str, str]:
    """Map verified current club IDs to the existing frozen model's keys.

    One reviewed Dynamo Moscow spelling alias was corroborated on 26 distinct
    directed 2024/25 matches against the pinned independent named calendar.
    No fuzzy matching, new club strengths, model bytes or holdout changes.
    Source IDs remain unchanged in the forecast ledger.
    """
    resolved = {club: provider_id for club, provider_id in ids.items()
                if provider_id in model_ids}
    current = ids.get("dynamo_moscow")
    if (current is not None and current not in model_ids
            and re.fullmatch(r"team_dynamo_moscow_[a-z]{4}", current)):
        historical = current.replace("dynamo", "dinamo", 1)
        if historical in model_ids and historical not in ids.values():
            resolved["dynamo_moscow"] = historical
    counts = Counter(resolved.values())
    return {club: key for club, key in resolved.items() if counts[key] == 1}

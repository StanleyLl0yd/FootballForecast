"""Independent per-fixture preliminary result agreement for RPL 2026/27.

Only the current-season calendar and authenticated free Starter club page.
The provider's reported kickoff is not actual-kickoff attestation. Require
the immutable original forecast before even the reported Moscow match day.
Do not score known technical/adverse outcomes or ambiguous observations.
"""
import re
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_postmatch_sources import (
    OpenFootObservationRefused,
    _openfoot_rows,
)
from football_forecast.research.m4_future_rpl_identity import _club
from football_forecast.research.m4_future_rpl_independent import MAX_CALENDAR_BYTES, VisibleText
from football_forecast.research.m4_future_rpl_source import COMPETITION, SEASON, _utc
from football_forecast.research.m4_window_calendar import (
    _DAY,
    _NAME_TO_SLUG,
    _NAMES,
    _PAIR,
    _ROUND,
    MONTHS,
    MSK,
    WEEKDAYS,
)
from football_forecast.research.m4_window_kickoff import _valid_id

_ADVERSE = re.compile(
    r"техническ|присужд|аннулир|не состоял|отмен[её]н|прерван|дисквалифиц",
    re.IGNORECASE,
)
_SCORE = re.compile(
    rf"(?<!\w)(?P<home>{_NAMES})\s+(?P<h>\d{{1,2}})\s+"
    rf"(?P<away>{_NAMES})\s+(?P<a>\d{{1,2}})(?![\w:])",
    re.IGNORECASE,
)
_ADVERSE_FIELDS = (
    "awarded", "technical", "abandoned", "walkover", "cancelled", "annulled", "revised",
)
_ADVERSE_STATUS = (
    "awarded", "technical", "abandoned", "walkover", "cancelled", "annulled",
)


@dataclass(frozen=True, slots=True)
class CalendarResult:
    home: str
    away: str
    local_day: date
    goals: tuple[int, int]
    ambiguous: bool = False

    @property
    def key(self):
        return f"rpl-2026-27-{self.home}-{self.away}"


@dataclass(frozen=True, slots=True)
class ResultAgreement:
    state: str
    reason: str
    source_match_id: str | None = None
    reported_kickoff: datetime | None = None
    goals: tuple[int, int] | None = None


def calendar_results(raw: bytes, observed_at: datetime) -> dict[str, CalendarResult]:
    if (type(raw) is not bytes or not 1 <= len(raw) <= MAX_CALENDAR_BYTES
            or not isinstance(observed_at, datetime) or observed_at.tzinfo != UTC):
        raise DataError("M4_WINDOW_RESULT_CALENDAR")
    try:
        parser = VisibleText()
        parser.feed(raw.decode("utf-8", "strict"))
        visible = re.sub(r"\s+", " ", " ".join(parser.fragments))
    except (UnicodeError, ValueError) as exc:
        raise DataError("M4_WINDOW_RESULT_CALENDAR") from exc
    headings = list(_ROUND.finditer(visible))
    rounds = Counter(int(m[1]) for m in headings)
    found = {}
    scheduled_pairs = set()
    for index, heading in enumerate(headings):
        number = int(heading[1])
        if not 18 <= number <= 30:
            continue
        section = visible[heading.end():headings[index + 1].start()
                          if index + 1 < len(headings) else len(visible)]
        days = list(_DAY.finditer(section))
        for i, marker in enumerate(days):
            try:
                local_day = date(2027, MONTHS.index(marker[2].casefold()) + 1, int(marker[1]))
            except ValueError:
                continue
            if (not date(2027, 1, 1) <= local_day < date(2027, 7, 1)
                    or local_day > observed_at.astimezone(MSK).date()
                    or WEEKDAYS[local_day.weekday()] != marker[3].casefold()):
                continue
            segment = section[marker.end():days[i + 1].start()
                              if i + 1 < len(days) else len(section)]
            for pair in _PAIR.finditer(segment):
                home, away = (_NAME_TO_SLUG[pair[k].casefold()] for k in ("home", "away"))
                scheduled_pairs.add(f"rpl-2026-27-{home}-{away}")
            for pair in _SCORE.finditer(segment):
                home, away = (_NAME_TO_SLUG[pair[k].casefold()] for k in ("home", "away"))
                if home == away:
                    continue
                goals = (int(pair["h"]), int(pair["a"]))
                row = CalendarResult(
                    home, away, local_day, goals,
                    rounds[number] != 1 or bool(_ADVERSE.search(segment))
                    or max(goals) > 30,
                )
                if row.key in found:
                    row = CalendarResult(home, away, local_day, goals, True)
                found[row.key] = row
    for key in found.keys() & scheduled_pairs:
        row = found[key]
        found[key] = CalendarResult(row.home, row.away, row.local_day, row.goals, True)
    return found


def compare_result(
    raw: bytes, calendar: CalendarResult, home_id: str, away_id: str,
    original_committed_at: datetime, calendar_observed_at: datetime,
    provider_observed_at: datetime, known_match_id: str | None = None,
) -> ResultAgreement:
    """Compare one directed fixture; never interpret non-target outcomes."""
    if calendar.ambiguous:
        return ResultAgreement("UNRESOLVED", "CALENDAR_AMBIGUITY")
    if (not _valid_id(home_id) or not _valid_id(away_id) or home_id == away_id
            or any(not isinstance(v, datetime) or v.tzinfo != UTC for v in (
                original_committed_at, calendar_observed_at, provider_observed_at,
            ))):
        raise DataError("M4_WINDOW_RESULT_ANCHOR")
    try:
        rows = _openfoot_rows(raw, 30, team_page=True)
    except OpenFootObservationRefused as exc:
        if exc.category == "EMPTY":
            return ResultAgreement("UNRESOLVED", "PROVIDER_IDENTITY")
        raise
    by_id = set()
    matched = []
    for row in rows:
        if (type(row) is not dict or row.get("competitionId") != COMPETITION
                or row.get("season") != SEASON or not _valid_id(row.get("id"))
                or row["id"] in by_id):
            raise DataError("M4_WINDOW_RESULT_SCOPE")
        by_id.add(row["id"])
        home, away = row.get("homeTeam"), row.get("awayTeam")
        if (type(home) is not dict or type(away) is not dict
                or not _valid_id(home.get("id")) or not _valid_id(away.get("id"))
                or home["id"] == away["id"] or home_id not in (home["id"], away["id"])):
            raise DataError("M4_WINDOW_RESULT_SCOPE")
        if (home["id"], away["id"]) == (home_id, away_id):
            matched.append(row)
    if len(matched) != 1:
        return ResultAgreement("UNRESOLVED", "PROVIDER_IDENTITY")
    row = matched[0]
    try:
        pair = (_club(row["homeTeam"].get("name")), _club(row["awayTeam"].get("name")))
    except DataError:
        return ResultAgreement("UNRESOLVED", "PROVIDER_IDENTITY")
    if pair != (calendar.home, calendar.away) or (
        known_match_id is not None and row["id"] != known_match_id
    ):
        return ResultAgreement("UNRESOLVED", "PROVIDER_IDENTITY")
    if (row.get("status") in _ADVERSE_STATUS
            or row.get("resultKind") in _ADVERSE_STATUS
            or any(row.get(k) is True for k in _ADVERSE_FIELDS)):
        return ResultAgreement("ADVERSE", "EXPLICIT_ADVERSE")
    if (row.get("status") != "finished" or row.get("resultKind") not in (None, "played")
            or any(row.get(k) not in (None, False) for k in _ADVERSE_FIELDS)):
        return ResultAgreement("UNRESOLVED", "PROVIDER_STATUS")
    try:
        reported = _utc(row.get("kickoffAt"))
    except DataError:
        return ResultAgreement("UNRESOLVED", "CHRONOLOGY")
    earliest = datetime.combine(calendar.local_day, time.min, tzinfo=MSK).astimezone(UTC)
    if (reported.astimezone(MSK).date() != calendar.local_day
            or original_committed_at + timedelta(minutes=15) > earliest
            or reported + timedelta(minutes=120) > calendar_observed_at
            or calendar_observed_at > provider_observed_at
            or provider_observed_at - calendar_observed_at > timedelta(hours=2)):
        return ResultAgreement("UNRESOLVED", "CHRONOLOGY")
    score = row.get("score")
    if (type(score) is not dict or set(score) != {"home", "away"}
            or any(type(score[k]) is not int or not 0 <= score[k] <= 30
                   for k in ("home", "away"))
            or (score["home"], score["away"]) != calendar.goals):
        return ResultAgreement("UNRESOLVED", "PROVIDER_DISAGREEMENT")
    return ResultAgreement("AGREED", "PROVIDER_AGREEMENT", row["id"], reported, calendar.goals)


def due_result_keys(displays, tracked, observed_at):
    """Bounded recent correction window: at most 16 tracked scored matches."""
    today = observed_at.astimezone(MSK).date()
    candidates = [
        row for key, row in displays.items()
        if key in tracked and tracked[key] != "ADVERSE"
        and 0 <= (today - row.local_day).days <= 14
    ]
    return tuple(row.key for row in sorted(
        candidates, key=lambda row: (-row.local_day.toordinal(), row.key),
    )[:16])

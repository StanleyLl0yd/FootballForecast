"""Current-season RSSSF fixture reference; never a historical/holdout reader.

Only match facts from the exact 2026/27 top-flight section. Dates are local
calendar windows, not kickoff instants; scores are provider observations,
not official settlement. No I/O, source rows in logs, or automatic publishing.
"""
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from hashlib import sha256

from football_forecast.data.contracts import DataError
from football_forecast.research.m3_rsssf_match_schedule import MONTHS, _Text

SOURCE_URL = "https://www.rsssf.org/tablesr/rus2027.html"
SOURCE_AUTHOR = "Theodore Dreiman / RSSSF"
ANCHOR = "ALFA-BANK RUSSIAN PREMIER LEAGUE 2026/27"
CLUBS = frozenset({
    "Ahmat", "Akron", "Baltika", "CSKA", "Dinamo Mh", "Dinamo Ms", "Fakel",
    "Krasnodar", "Krylja S.", "Lokomotiv", "Orenburg", "Rodina", "Rostov",
    "Rubin", "Spartak", "Zenit",
})
# Explicit current-season source spelling observed on the calendar: the
# stray closing quotation mark is part of the publisher's Baltika label.
ALIASES = {"Балтика»": "Baltika"}
ROUND = re.compile(r"Round\s+(\d{1,2})(?:\s+\[([^\]]+)\])?\s*")
MONTH = "|".join(MONTHS)
DAYS = re.compile(
    rf"({MONTH})\s+(\d{{1,2}})(?:\s*-\s*(?:({MONTH})\s+)?(\d{{1,2}}))?"
)
SCORE = re.compile(r"(.+?)\s+(\d{1,2})\s*-\s*(\d{1,2})\s+(.+?)")
FIXTURE = re.compile(r"(.+?)\s+-\s+(.+?)")


def _fail(reason: str) -> None:
    raise DataError("Current RSSSF RPL: " + reason)


def _day(month: str, day: str) -> date:
    number = MONTHS[month]
    try:
        value = date(2026 if number >= 7 else 2027, number, int(day))
    except ValueError:
        _fail("invalid calendar date")
    if not date(2026, 7, 1) <= value <= date(2027, 6, 30):
        _fail("outside current season")
    return value


def _window(label: str) -> tuple[date, date] | None:
    match = DAYS.fullmatch(label.strip())
    if not match:
        return None
    month, first, last_month, last = match.groups()
    start = _day(month, first)
    end = _day(last_month or month, last) if last else start
    if end < start or (end - start).days > 14:
        _fail("invalid calendar window")
    return start, end


@dataclass(frozen=True, slots=True)
class CurrentFixture:
    round_number: int
    home: str
    away: str
    window_start: date
    window_end: date
    home_goals: int | None
    away_goals: int | None


def _parse_current_rsssf(
    data: bytes, observed_day: date, *, require_unique_graph: bool,
) -> tuple[CurrentFixture, ...]:
    if type(data) is not bytes or not 100 <= len(data) <= 3_000_000:
        _fail("invalid source envelope")
    if not date(2026, 7, 1) <= observed_day <= date(2027, 6, 30):
        _fail("observation outside current season")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        decoded = data.decode("utf-16")
    else:
        try:
            decoded = data.decode("utf-8")
        except UnicodeDecodeError:
            decoded = data.decode("latin-1")
    html = _Text()
    html.feed(decoded)
    lines = [line.strip() for line in "".join(html.segments).splitlines()]
    # Verify the currently observed author/attribution notice, not an
    # inferred blanket permission for any other RSSSF page.
    if not any("Theodore Dreiman" in line for line in lines):
        _fail("missing source attribution")
    if not any("You are free to copy this document" in line for line in lines):
        _fail("copy notice missing")
    anchors = [i for i, line in enumerate(lines) if line == ANCHOR]
    if len(anchors) != 1:
        _fail("missing or ambiguous exact league heading")
    start = anchors[0] + 1
    rows: list[CurrentFixture] = []
    counts: Counter[int] = Counter()
    round_clubs: dict[int, set[str]] = {}
    round_number = 0
    window: tuple[date, date] | None = None
    for line in lines[start:]:
        if line.startswith("Premier League - Details") or line.startswith("Russian Cup"):
            break
        heading = ROUND.fullmatch(line)
        if heading:
            number = int(heading.group(1))
            if number == 1 and round_number == 30:
                break  # detailed match section, never consume it
            if number != round_number + 1 or number > 30:
                _fail("unexpected round sequence")
            if round_number and counts[round_number] != 8:
                _fail("incomplete previous round")
            round_number = number
            window = _window(heading.group(2) or "")
            round_clubs[number] = set()
            continue
        if not round_number:
            continue
        if line.startswith("[") and line.endswith("]"):
            label = _window(line[1:-1])
            if label:
                window = label
            continue
        if not line or line.startswith(("[", "-", "Table:", "Top scorers:")):
            continue
        score = SCORE.fullmatch(line)
        fixture = FIXTURE.fullmatch(line) if not score else None
        if score:
            home, hg, ag, away = score.groups()
            goals = (int(hg), int(ag))
        elif fixture:
            home, away = fixture.groups()
            goals = (None, None)
        else:
            continue
        home = ALIASES.get(home, home)
        away = ALIASES.get(away, away)
        if home not in CLUBS or away not in CLUBS:
            # Ignore non-fixture prose/table material, but never silently
            # accept an unknown opponent attached to a known club.
            if home in CLUBS or away in CLUBS:
                _fail("unknown club alias")
            continue
        if home == away or window is None:
            _fail("ambiguous fixture or missing calendar window")
        if home in round_clubs[round_number] or away in round_clubs[round_number]:
            _fail("club repeated within a round")
        if goals[0] is not None and (
            goals[0] > 20 or goals[1] > 20 or window[0] != window[1]
            or window[1] > observed_day
        ):
            _fail("ambiguous or future result")
        rows.append(CurrentFixture(round_number, home, away, *window, *goals))
        round_clubs[round_number].update((home, away))
        counts[round_number] += 1
        if counts[round_number] > 8:
            _fail("too many fixtures in round")
        if len(rows) == 240:
            break
    unique_pairs = len({(x.home, x.away) for x in rows})
    complete_rounds = sum(
        counts[i] == 8 and round_clubs.get(i) == CLUBS for i in range(1, 31)
    )
    if round_number != 30 or len(rows) != 240 or complete_rounds != 30 or (
        require_unique_graph and unique_pairs != 240
    ):
        # Only aggregate diagnostics; an invalid graph still fails closed.
        _fail(
            f"incomplete or duplicated fixture graph: rows={len(rows)}, "
            f"unique_pairs={unique_pairs}, complete_rounds={complete_rounds}, "
            f"last_round={round_number}, "
            f"scored={sum(x.home_goals is not None for x in rows)}"
        )
    return tuple(rows)


def parse_current_rsssf(data: bytes, observed_day: date) -> tuple[CurrentFixture, ...]:
    return _parse_current_rsssf(data, observed_day, require_unique_graph=True)


def current_rsssf_candidates(data: bytes, observed_day: date) -> tuple[CurrentFixture, ...]:
    """Only uniquely directed facts; independent corroboration still required."""
    rows = _parse_current_rsssf(data, observed_day, require_unique_graph=False)
    counts = Counter((row.home, row.away) for row in rows)
    return tuple(row for row in rows if counts[row.home, row.away] == 1)


def audit_current_rsssf(data: bytes, observed_day: date) -> dict[str, object]:
    rows = parse_current_rsssf(data, observed_day)
    scored = [x for x in rows if x.home_goals is not None]
    pending = [x for x in rows if x.home_goals is None]
    return {
        "classification": "CURRENT_PUBLIC_REFERENCE_NOT_OFFICIAL_SETTLEMENT",
        "source_sha256": sha256(data).hexdigest(),
        "season": "2026/27",
        "observed_moscow_day": observed_day.isoformat(),
        "fixtures": len(rows),
        "clubs": len(CLUBS),
        "scored": len(scored),
        "past_unscored": sum(x.window_end < observed_day for x in pending),
        "current_window_unscored": sum(
            x.window_start <= observed_day <= x.window_end for x in pending
        ),
        "future_unscored": sum(x.window_start > observed_day for x in pending),
        "last_scored_day": max((x.window_end.isoformat() for x in scored), default=None),
        "zenit_fixtures": sum("Zenit" in (x.home, x.away) for x in rows),
        "exact_kickoff_attested": False,
        "official_result_attested": False,
        "holdout_2025_26_read": False,
    }

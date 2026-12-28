"""Bounded current-season factual comparison, no storage or forecast evaluation."""
import re
from collections import Counter
from datetime import UTC, date, datetime, timedelta

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_future_rpl_identity import _club
from football_forecast.research.m4_future_rpl_independent import MAX_CALENDAR_BYTES, VisibleText
from football_forecast.research.m4_window_calendar import (
    _DAY,
    _NAME_TO_SLUG,
    _PAIR,
    _ROUND,
    _SCORE_PAIR,
    MONTHS,
    MSK,
    WEEKDAYS,
)

DAY = date(2026, 12, 5)
SEASONS = {"2026/27", "2026/2027", "2026-27", "2026-2027", "2026–27", "2026–2027"}
ADVERSE = re.compile(
    r"техническ|присужд|аннулир|не состоял|отмен[её]н|прерван|дисквалифиц",
    re.IGNORECASE,
)


def footyferret_results(rows):
    if type(rows) is not list or not 1 <= len(rows) <= 8:
        raise DataError("FF_DAY_ROWS")
    pairs = {}
    seen_ids = set()
    seen_clubs = set()
    for row in rows:
        if (type(row) is not dict or row.get("season") not in SEASONS
                or row.get("state") != "finished"):
            raise DataError("FF_DAY_SCOPE")
        if any(row.get(k) not in (None, False) for k in (
            "awarded", "technical", "abandoned", "walkover", "cancelled",
            "annulled", "revised",
        )):
            raise DataError("FF_DAY_ADVERSE")
        identity = row.get("slug")
        if type(identity) is not str or not 1 <= len(identity) <= 200 or identity in seen_ids:
            raise DataError("FF_DAY_IDENTITY")
        seen_ids.add(identity)
        try:
            kickoff = datetime.fromisoformat(row["kickoff_utc"].replace("Z", "+00:00"))
            home, away = (_club(row[side]["name"]) for side in ("home", "away"))
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            raise DataError("FF_DAY_IDENTITY") from exc
        if (kickoff.utcoffset() is None or kickoff.astimezone(UTC).date() != DAY
                or kickoff.astimezone(MSK).date() != DAY):
            raise DataError("FF_DAY_DATE")
        if home == away or home in seen_clubs or away in seen_clubs or (home, away) in pairs:
            raise DataError("FF_DAY_DUPLICATE")
        seen_clubs.update((home, away))
        score = (row.get("home_goals"), row.get("away_goals"))
        if any(type(x) is not int or not 0 <= x <= 30 for x in score):
            raise DataError("FF_DAY_SCORE")
        pairs[home, away] = score
    return pairs


def matchtv_results(raw: bytes):
    """Select only the single target Moscow day in the 2026/27 calendar."""
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_CALENDAR_BYTES:
        raise DataError("FF_REFERENCE_SIZE")
    parser = VisibleText()
    parser.feed(raw.decode("utf-8", "strict"))
    visible = re.sub(r"\s+", " ", " ".join(parser.fragments))
    headings = list(_ROUND.finditer(visible))
    rounds = Counter(int(m[1]) for m in headings)
    candidates = []
    for index, heading in enumerate(headings):
        number = int(heading[1])
        if not 1 <= number <= 17:
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(visible)
        section = visible[heading.end():end]
        days = list(_DAY.finditer(section))
        for i, marker in enumerate(days):
            if (int(marker[1]) != DAY.day or marker[2].casefold() != MONTHS[DAY.month - 1]
                    or marker[3].casefold() != WEEKDAYS[DAY.weekday()]):
                continue
            if rounds[number] != 1:
                raise DataError("FF_REFERENCE_ROUND")
            finish = days[i + 1].start() if i + 1 < len(days) else len(section)
            candidates.append(section[marker.end():finish])
    if len(candidates) != 1 or ADVERSE.search(candidates[0]) or _PAIR.search(candidates[0]):
        raise DataError("FF_REFERENCE_AMBIGUITY")
    pairs = {}
    clubs = set()
    for match in _SCORE_PAIR.finditer(candidates[0]):
        home, away = (_NAME_TO_SLUG[match[k].casefold()] for k in ("home", "away"))
        goals = int(match["h"]), int(match["a"])
        if home == away or home in clubs or away in clubs or max(goals) > 30:
            raise DataError("FF_REFERENCE_DUPLICATE")
        clubs.update((home, away))
        pairs[home, away] = goals
    if not 1 <= len(pairs) <= 8:
        raise DataError("FF_REFERENCE_ROWS")
    return pairs


def compare_day(rows, calendar, observed_at):
    if (not isinstance(observed_at, datetime) or observed_at.tzinfo != UTC
            or not DAY < observed_at.date() <= DAY + timedelta(days=14)):
        raise DataError("FF_OBSERVATION_CLOCK")
    source = footyferret_results(rows)
    reference = matchtv_results(calendar)
    matched = source.keys() & reference.keys()
    agreed = sum(source[key] == reference[key] for key in matched)
    return {
        "kind": "CURRENT_DAY_FACT_COMPARISON",
        "date": DAY.isoformat(),
        "source_rows": len(source),
        "reference_rows": len(reference),
        "matched_pairs": len(matched),
        "agreed_scores": agreed,
        "score_disagreements": len(matched) - agreed,
        "unmatched_source_pairs": len(source.keys() - reference.keys()),
        "unmatched_reference_pairs": len(reference.keys() - source.keys()),
        "day_agreement": bool(source) and source == reference,
        "upstream_independence_verified": False,
        "actual_kickoff_attested": False,
        "played_final_attested": False,
        "full_season_verified": False,
        "persisted_rows": 0,
    }

from datetime import UTC, date, datetime, timedelta

from test_m4_rsssf_current import sample

from football_forecast.research.m4_current_catalog import (
    RSSSF_CLUBS,
    corroborate_current_catalog,
    matchtv_candidates,
)
from football_forecast.research.m4_future_rpl_independent import MATCHTV_NAMES
from football_forecast.research.m4_rsssf_current import (
    current_rsssf_candidates,
    parse_current_rsssf,
)
from football_forecast.research.m4_window_calendar import (
    _WINDOWS,
    MONTHS,
    WEEKDAYS,
)

NOW = datetime(2026, 12, 10, 12, tzinfo=UTC)


def sources(*, duplicate=False):
    lines = sample().splitlines()
    result = []
    mtext = []
    round_number = 0
    day = None
    for line in lines:
        if line.startswith("Round ") and "[" in line:
            round_number = int(line.split()[1])
            day = (date(2026, 7, 24) + timedelta(days=7 * (round_number - 1))
                   if round_number <= 17 else date.fromisoformat(_WINDOWS[round_number][0]))
            line = f"Round {round_number} [{day:%b} {day.day}]"
            mtext.append(
                f"Тур {round_number} {day.day:02} {MONTHS[day.month - 1]} "
                f"{WEEKDAYS[day.weekday()]}"
            )
        elif line == "Premier League - Details":
            result.extend(lines[lines.index(line):])
            break
        elif round_number and (" 1-0 " in line or " - " in line):
            sep = " 1-0 " if " 1-0 " in line else " - "
            home, away = line.split(sep)
            h, a = (MATCHTV_NAMES[RSSSF_CLUBS[x]] for x in (home, away))
            if duplicate and round_number == 16:
                line = away + sep + home
            mtext.append(f"{h} 1 {a} 0" if sep == " 1-0 " else f"{h} {a} TBA")
        result.append(line)
    return "\n".join(result).encode(), ("<p>" + " ".join(mtext) + "</p>").encode()


def test_agreed_complete_catalog():
    rsssf, matchtv = sources()
    result = corroborate_current_catalog(rsssf, matchtv, NOW)
    assert result["agreed_finished"] == 136
    assert result["agreed_scheduled"] == 104
    assert result["excluded"] == 0
    assert len(result["facts"]) == 240
    assert all(row["home_goals"] is None for row in result["facts"] if row["round_number"] >= 18)


def test_duplicate_pairs_excluded_without_blocking_others():
    rsssf, matchtv = sources(duplicate=True)
    assert len(current_rsssf_candidates(rsssf, NOW.date())) == 224
    try:
        parse_current_rsssf(rsssf, NOW.date())
    except ValueError:
        pass
    else:
        raise AssertionError("strict full-season parser accepted duplicate graph")
    result = corroborate_current_catalog(rsssf, matchtv, NOW)
    assert result["agreed_finished"] == 120
    assert result["agreed_scheduled"] == 104
    assert result["excluded"] == 16


def test_conflicting_score_and_adverse_day_not_accepted():
    rsssf, matchtv = sources()
    # Alter one score, not a round heading.
    day = "24 июля пятница ".encode()
    position = matchtv.index(day) + len(day)
    changed = matchtv[:position] + matchtv[position:].replace(b" 1 ", b" 2 ", 1)
    assert corroborate_current_catalog(rsssf, changed, NOW)["agreed_finished"] == 135
    adverse = matchtv.replace(day, day + "технический ".encode(), 1)
    assert len(matchtv_candidates(adverse, NOW.date())) == 232
    assert corroborate_current_catalog(rsssf, adverse, NOW)["excluded"] == 8

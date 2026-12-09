from datetime import date, timedelta

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_rsssf_current import ANCHOR, CLUBS, audit_current_rsssf


def sample() -> str:
    clubs = sorted(CLUBS)
    first = clubs[0]
    rotating = clubs[1:]
    pairings = []
    for _ in range(15):
        roster = [first, *rotating]
        pairings.append(list(zip(roster[:8], reversed(roster[8:]), strict=True)))
        rotating = [rotating[-1], *rotating[:-1]]
    pairings += [[(a, h) for h, a in games] for games in pairings]
    lines = [ANCHOR]
    for i, games in enumerate(pairings, 1):
        day = date(2026, 7, 24) + timedelta(days=7 * (i - 1))
        if i >= 18:
            day = date(2027, 2, 26) + timedelta(days=7 * (i - 18))
        lines.append(f"Round {i} [{day:%b} {day.day}]")
        lines.extend(f"{h} 1-0 {a}" if i <= 17 else f"{h} - {a}" for h, a in games)
    lines += ["Premier League - Details", "Round 1", "Zenit 2-1 Fakel",
              "Theodore Dreiman", "You are free to copy this document in whole or part"]
    return "<html><pre>" + "\n".join(lines) + "</pre></html>"


def test_current_complete_calendar_and_result_counts():
    report = audit_current_rsssf(sample().encode("utf-16"), date(2026, 12, 9))
    assert report["fixtures"] == 240
    assert report["scored"] == 136
    assert report["future_unscored"] == 104
    assert report["past_unscored"] == 0
    assert report["zenit_fixtures"] == 30
    assert not report["exact_kickoff_attested"]
    assert not report["holdout_2025_26_read"]


@pytest.mark.parametrize("old,new", [
    (ANCHOR, "RUSSIAN PREMIER LEAGUE 2025/26"),
    ("Round 2", "Round 3"),
    ("You are free to copy this document", "Notice unavailable"),
    ("Round 18 [Feb 26]", "Round 18 [Feb 27 - Mar 1]"),
])
def test_bad_heading_notice_or_round_and_valid_cross_month_window(old, new):
    data = sample().replace(old, new, 1).encode()
    if old.startswith("Round 18"):
        assert audit_current_rsssf(data, date(2026, 12, 9))["fixtures"] == 240
    else:
        with pytest.raises(DataError):
            audit_current_rsssf(data, date(2026, 12, 9))


def test_future_results_rejected():
    with pytest.raises(DataError, match="future result"):
        audit_current_rsssf(sample().encode(), date(2026, 8, 1))


def test_missing_fixture_rejected():
    source = sample()
    line = next(line for line in source.splitlines() if " 1-0 " in line)
    with pytest.raises(DataError, match="incomplete"):
        audit_current_rsssf(source.replace(line+"\n", "", 1).encode(), date(2026, 12, 9))


def test_duplicate_directed_pair_reports_only_aggregate_failure():
    source = sample()
    lines = source.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("Round 16 "))
    # Reverse all eight home/away pairings in the mirrored round; the
    # round roster remains valid, but the directed graph has duplicates.
    for i in range(start + 1, start + 9):
        home, away = lines[i].split(" 1-0 ")
        lines[i] = f"{away} 1-0 {home}"
    with pytest.raises(DataError, match=r"rows=240, unique_pairs=232, complete_rounds=30"):
        audit_current_rsssf("\n".join(lines).encode(), date(2026, 12, 9))

from datetime import UTC, datetime

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_footyferret_current import compare_day, footyferret_results

OBSERVED = datetime(2026, 12, 10, 7, tzinfo=UTC)
ROW = {
    "season": "2026/27", "state": "finished", "slug": "synthetic-match",
    "home": {"name": "Zenit"}, "away": {"name": "Rostov"},
    "kickoff_utc": "2026-12-05T12:00:00Z", "home_goals": 2, "away_goals": 1,
}
CALENDAR = (
    "<p>Тур 17 05 декабря суббота Зенит 2 Ростов 1 "
    "06 декабря воскресенье ЦСКА 1 Рубин 0 Тур 18</p>"
).encode()


def test_agreement_and_score_disagreement():
    result = compare_day([ROW], CALENDAR, OBSERVED)
    assert result["day_agreement"]
    assert result["agreed_scores"] == 1
    assert not result["played_final_attested"]
    different = compare_day([dict(ROW, home_goals=3)], CALENDAR, OBSERVED)
    assert not different["day_agreement"]
    assert different["score_disagreements"] == 1


@pytest.mark.parametrize("changes", [
    {"season": "2024/25"}, {"state": "scheduled"}, {"home_goals": True},
    {"away_goals": None}, {"kickoff_utc": "2026-12-05T22:00:00Z"},
    {"kickoff_utc": "2026-12-05T12:00:00"}, {"technical": True},
    {"away": {"name": "Zenit"}},
])
def test_invalid_scope_score_and_identity(changes):
    with pytest.raises(DataError):
        footyferret_results([dict(ROW, **changes)])


def test_duplicate_and_ambiguous_reference():
    with pytest.raises(DataError):
        footyferret_results([ROW, ROW])
    with pytest.raises(DataError):
        compare_day([ROW], CALENDAR.replace("Зенит 2 Ростов 1".encode(),
                    "Зенит 2 Ростов 1 технический".encode()), OBSERVED)


def test_unmatched_and_wrong_clock():
    result = compare_day([dict(ROW, away={"name": "Rubin"})], CALENDAR, OBSERVED)
    assert not result["day_agreement"]
    assert result["unmatched_source_pairs"] == result["unmatched_reference_pairs"] == 1
    with pytest.raises(DataError):
        compare_day([ROW], CALENDAR, datetime(2026, 12, 5, tzinfo=UTC))

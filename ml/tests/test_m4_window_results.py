from datetime import UTC, datetime, timedelta
from json import dumps

from football_forecast.evaluation.m4_window_results import (
    calendar_results,
    compare_result,
    due_result_keys,
)

NOW = datetime(2027, 2, 27, 8, tzinfo=UTC)
ISSUED = datetime(2026, 12, 9, tzinfo=UTC)
KEY = "rpl-2026-27-zenit-fakel"


def calendar(text="Зенит 2 Факел 1 Ростов ЦСКА 18:30"):
    return calendar_results(
        ("<p>Тур 18 26 февраля пятница " + text
         + " Тур 19 05 марта пятница Балтика Родина TBA</p>").encode(), NOW,
    )


def match(**changes):
    row = {
        "competitionId": "comp_premier_league_rus", "season": "2026/27",
        "id": "match-z", "status": "finished", "kickoffAt": "2027-02-26T15:00:00Z",
        "homeTeam": {"name": "Zenit", "id": "club-z"},
        "awayTeam": {"name": "Fakel", "id": "club-f"},
        "score": {"home": 2, "away": 1},
    }
    row.update(changes)
    return row


def envelope(*rows):
    return dumps({"data": rows, "meta": {"count": len(rows),
                 "access": {"authenticated": True, "plan": "starter"}}}).encode()


def compare(row, *, display=None, issued=ISSUED, known=None):
    return compare_result(
        envelope(row), display or calendar()[KEY], "club-z", "club-f",
        issued, NOW, NOW + timedelta(seconds=1), known,
    )


def test_one_match_agrees_without_full_round_or_exact_schedule():
    assert set(calendar()) == {KEY}
    result = compare(match())
    assert result.state == "AGREED"
    assert result.goals == (2, 1)
    assert result.reported_kickoff == datetime(2027, 2, 26, 15, tzinfo=UTC)
    assert due_result_keys(calendar(), {KEY: None}, NOW) == (KEY,)
    assert due_result_keys(calendar(), {KEY: "ADVERSE"}, NOW) == ()
    assert due_result_keys(calendar(), {KEY: None}, NOW + timedelta(days=15)) == ()


def test_disagreement_adverse_and_temporal_leakage_are_not_scored():
    assert compare(match(score={"home": 0, "away": 1})).reason == "PROVIDER_DISAGREEMENT"
    assert compare(match(technical=True)).state == "ADVERSE"
    assert compare(match(status="scheduled")).reason == "PROVIDER_STATUS"
    assert compare(match(), issued=datetime(2027, 2, 26, 0, tzinfo=UTC)).reason == "CHRONOLOGY"
    assert compare(match(kickoffAt="2027-02-25T15:00:00Z")).reason == "CHRONOLOGY"
    assert compare(match(), known="different-match").reason == "PROVIDER_IDENTITY"


def test_duplicate_and_calendar_adverse_scope():
    duplicated = calendar("Зенит 2 Факел 1 Зенит 3 Факел 1")
    assert duplicated[KEY].ambiguous
    marked = calendar("Зенит 2 Факел 1 техническое поражение")
    assert compare(match(), display=marked[KEY]).state == "UNRESOLVED"
    assert calendar("Зенит 2 Факел 18:30") == {}


def test_empty_provider_or_duplicate_scheduled_and_scored_pair_are_unresolved():
    display = calendar("Зенит 2 Факел 1 Зенит Факел TBA")[KEY]
    assert display.ambiguous
    assert compare(match(status=["invalid"])).reason == "PROVIDER_STATUS"
    result = compare_result(
        envelope(), calendar()[KEY], "club-z", "club-f", ISSUED, NOW, NOW,
    )
    assert result.reason == "PROVIDER_IDENTITY"

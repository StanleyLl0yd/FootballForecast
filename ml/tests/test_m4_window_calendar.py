"""Synthetic date-window discovery, with no live source or private data."""
from datetime import UTC, date, datetime

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_window_calendar import (
    discover_window_fixtures,
    reviewed_model_ids,
    unambiguous_provider_ids,
)

NOW = datetime(2026, 12, 9, tzinfo=UTC)


def page(*sections):
    return ("<html><body>" + " ".join(sections) + "</body></html>").encode()


def test_partial_round_and_placeholder_clock_never_becomes_kickoff():
    rows = discover_window_fixtures(page(
        "Тур 18 26 февраля пятница Зенит Акрон TBA Краснодар Рубин 19:00",
        "Тур 19 05 марта пятница Балтика Родина TBA",
    ), NOW)
    assert len(rows) == 2
    assert {row.key for row in rows} == {
        "rpl-2026-27-zenit-akron", "rpl-2026-27-krasnodar-rubin",
    }
    assert all(row.window_start == date(2027, 2, 26) for row in rows)
    assert all(row.window_end == date(2027, 3, 1) for row in rows)
    assert all(row.earliest_utc == datetime(2027, 2, 25, 21, tzinfo=UTC) for row in rows)


def test_duplicate_and_conflicting_clubs_do_not_block_other_matches():
    rows = discover_window_fixtures(page(
        "Тур 18 26 февраля пятница Зенит Акрон TBA Зенит Факел TBA "
        "Ростов Балтика TBA Ростов Балтика TBA Краснодар Рубин TBA",
        "Тур 19 05 марта пятница Краснодар Рубин TBA",
        "Тур 20 12 марта пятница ЦСКА Оренбург TBA",
    ), NOW)
    assert [row.key for row in rows] == ["rpl-2026-27-cska-orenburg"]


def test_played_outside_window_and_old_rounds_never_admitted():
    rows = discover_window_fixtures(page(
        "Тур 17 04 декабря пятница Зенит Акрон TBA",
        "Тур 18 25 февраля четверг Зенит Акрон TBA "
        "26 февраля пятница Ростов 2 Балтика 1 Краснодар Рубин TBA",
    ), NOW)
    assert [row.key for row in rows] == ["rpl-2026-27-krasnodar-rubin"]
    assert discover_window_fixtures(page(
        "Тур 18 26 февраля пятница Зенит Акрон TBA",
    ), datetime(2027, 2, 25, 20, 46, tzinfo=UTC)) == ()


def test_bounded_input_and_clock():
    for raw, clock in ((b"", NOW), (b"\xff", NOW), (b"valid", NOW.replace(tzinfo=None))):
        with pytest.raises(DataError):
            discover_window_fixtures(raw, clock)


def test_mapping_refuses_ambiguous_names_and_ids():
    assert unambiguous_provider_ids([
        ("zenit", "known"), ("zenit", "known"), ("akron", "shared"),
        ("baltika", "shared"), ("rostov", "old"), ("rostov", "new"),
        ("rubin", "other"), ("unknown", "bad"),
    ]) == {"zenit": "known", "rubin": "other"}


def test_scored_and_scheduled_conflict_never_creates_forecast():
    rows = discover_window_fixtures(page(
        "Тур 18 26 февраля пятница Зенит Акрон TBA Зенит 2 Акрон 1 "
        "Краснодар Рубин TBA",
    ), NOW)
    assert [row.key for row in rows] == ["rpl-2026-27-krasnodar-rubin"]


def test_reviewed_model_spelling_alias_preserves_source_identity():
    current = {"dynamo_moscow": "team_dynamo_moscow_test",
               "dynamo_makhachkala": "other-dynamo",
               "zenit": "known-z", "rodina": "unknown-r"}
    original = dict(current)
    strengths = {"team_dinamo_moscow_test", "other-dynamo", "known-z"}
    resolved = reviewed_model_ids(current, strengths)
    assert resolved == {"dynamo_moscow": "team_dinamo_moscow_test",
                        "dynamo_makhachkala": "other-dynamo", "zenit": "known-z"}
    assert current == original
    assert "rodina" not in resolved
    assert reviewed_model_ids(current, strengths | {current["dynamo_moscow"]})[
        "dynamo_moscow"
    ] == current["dynamo_moscow"]


def test_model_alias_never_guesses_other_clubs_or_ambiguous_identity():
    old = "team_dinamo_moscow_test"
    new = "team_dynamo_moscow_test"
    assert reviewed_model_ids({"rodina": new}, {old}) == {}
    assert reviewed_model_ids({"dynamo_moscow": new}, {"different-model-team"}) == {}
    assert reviewed_model_ids({"dynamo_moscow": new, "rostov": old}, {old}) == {
        "rostov": old,
    }
    assert reviewed_model_ids({"dynamo_moscow": "team_dynamo_moscow_wrong"}, {old}) == {}
    assert reviewed_model_ids({"zenit": "shared", "rostov": "shared"}, {"shared"}) == {}

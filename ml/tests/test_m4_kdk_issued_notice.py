"""Synthetic visible-text layouts only; never fetch or archive RFS content."""
from datetime import date

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_kdk_issued_notice import (
    END,
    MAX_TEXT_CHARS,
    NOTICE_URL,
    START,
    parse_rfs_225665_visible_section,
)

# Synthetic money, references and names; the headings describe the pinned
# current-round cases, not real result or disciplinary evidence.
PREFIX = "– В соответствии со статьей 999 – "
LINES = (
    "12:34, 26 ноября 2026",
    START,
    "«Оренбург» – «Балтика»",
    PREFIX + "оштрафовать ФК «Оренбург» г. Оренбург на 1 000 рублей.",
    PREFIX + "оштрафовать ФК «Балтика» г. Калининград на 2 000 рублей.",
    "«Акрон» – «Факел»",
    PREFIX + "оштрафовать ФК «Акрон» г. Тольятти на 3 000 рублей.",
    "ПФК ЦСКА – «Ахмат»",
    PREFIX + "оштрафовать главного тренера РФК «Ахмат» г. Грозный "
    "Тестова А.Б. на 4 000 рублей.",
    "«Динамо-Москва» – «Краснодар»",
    PREFIX + "оштрафовать ФК «Динамо-Москва» г. Москва на 5 000 рублей.",
    "Разное",
    PREFIX + "отказать ФК «Динамо-Москва» г. Москва в удовлетворении заявления "
    "об отмене удаления, примененного судьей к футболисту "
    "ФК «Динамо-Москва» г. Москва Тестову Тесту.",
    "Дисциплинарные нарушения",
    PREFIX + "не применять в отношении футболиста ФК «Акрон» г. Тольятти "
    "Тестова Теста дополнительную дисквалификацию помимо автоматической.",
    PREFIX + "дисквалифицировать футболиста ФК «Динамо-Москва» г. Москва "
    "Тестова Теста на 2 матча РПЛ.",
    END,
    "synthetic unrelated section",
)


def parse(lines=LINES, locator=NOTICE_URL):
    return parse_rfs_225665_visible_section(locator, "\n".join(lines))


def test_recognizes_only_the_pinned_section_without_clearance():
    result = parse()
    assert result.locator == NOTICE_URL
    assert result.published_date == date(2026, 11, 26)
    assert result.fixture_sanction_counts == (
        ("rpl-2026-27-r15-20261121-1000", 2),
        ("rpl-2026-27-r15-20261121-1215", 1),
        ("rpl-2026-27-r15-20261121-1645", 1),
        ("rpl-2026-27-r15-20261122-1100", 1),
    )
    assert result.other_sanction_count == 3
    assert result.classification == "PRIVATE_KDK_ISSUED_NOTICE_SANCTIONS_ONLY_CLAIMS"
    for flag in (
        "publisher_authenticated", "scope_complete", "kdk_clearance_attested",
        "settlement_authorized", "scoring_authorized",
    ):
        assert getattr(result, flag) is False
    assert "Тестова" not in repr(result)
    assert parse(tuple("  " + line.replace(" ", "\u00a0") for line in LINES)) == result


@pytest.mark.parametrize("locator", [
    "https://www.rfs.ru/news/225644",
    NOTICE_URL + "?mobile=no",
    "https://example.invalid/news/225665",
])
def test_unpinned_locator_refused(locator):
    with pytest.raises(DataError):
        parse(locator=locator)


@pytest.mark.parametrize("index,replacement", [
    (0, "12:34, 26 ноября 2025"),
    (0, "26 ноября 2026"),
    (1, "РПЛ"),
    (2, "«Балтика» – «Оренбург»"),
    (3, PREFIX + "присудить техническое поражение."),
    (3, PREFIX + "оштрафовать ФК «Балтика» г. Калининград на 1 000 рублей."),
    (4, LINES[4] + " Изменить результат."),
    (6, PREFIX + "отложить рассмотрение."),
    (8, LINES[8].replace("Ахмат", "ЦСКА")),
    (10, LINES[10].replace("999", "999; аннулировать результат")),
    (12, LINES[12].replace("отказать", "удовлетворить")),
    (13, "Другие решения"),
    (14, LINES[14].replace("не применять", "применить")),
    (15, LINES[15].replace("РПЛ", "Первой лиги")),
    (16, "Кубок России"),
])
def test_modified_scope_or_unrecognized_action_refused(index, replacement):
    lines = list(LINES)
    lines[index] = replacement
    with pytest.raises(DataError):
        parse(lines)


@pytest.mark.parametrize("lines", [
    LINES[:4] + LINES[5:],
    LINES[:4] + (LINES[3],) + LINES[4:],
    LINES[:16] + ("– неизвестное решение",) + LINES[16:],
    LINES + (START,),
    LINES + (END,),
    LINES + (LINES[0],),
    LINES[:3] + (LINES[3] * 100,) + LINES[4:],
])
def test_incomplete_duplicate_or_expanded_section_refused(lines):
    with pytest.raises(DataError):
        parse(lines)


@pytest.mark.parametrize("text", [None, b"wrong type", "", "\x00", "x" * (MAX_TEXT_CHARS + 1)])
def test_invalid_projection_refused(text):
    with pytest.raises(DataError):
        parse_rfs_225665_visible_section(NOTICE_URL, text)

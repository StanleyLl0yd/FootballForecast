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


# Synthetic money and names. The legal reference identifiers and categories
# describe the pinned notice shape, not real disciplinary evidence.
def prefix(article, *, part=None, annex=None, reason=""):
    citation = f"с частью {part} статьи {article}" if part else f"со статьей {article}"
    citation += " дисциплинарного регламента РФС"
    if annex:
        citation += f" и пунктом {annex} приложения № 1 дисциплинарного регламента РФС"
    return "– В соответствии " + citation + (" " + reason if reason else "") + " – "


PREFIX = prefix(
    111, part=1, annex=33,
    reason="за иные нарушения регламента соревнования (пункт 12.16. регламента)",
)
AKRON_PREFIX = prefix(
    111, part=1, annex=33,
    reason="за иные нарушения регламента соревнования (пункт 4.7. технического регламента)",
)
CSKA_PREFIX = prefix(90, annex=7, reason="за выход за пределы технической зоны")
DYNAMO_PREFIX = prefix(112, annex=34, reason="за скандирование зрителями оскорбительных выражений")
RED_CARD_PREFIX = prefix(52, part=1)
NO_EXTRA_PREFIX = prefix(16)
DENIAL_PREFIX = prefix(94, part=1, reason="за лишение соперника явной возможности забить гол")

LINES = (
    "12:34, 26 ноября 2026",
    START,
    "«Оренбург» – «Балтика»",
    PREFIX + "оштрафовать ФК «Оренбург» г. Оренбург на 1 000 рублей.",
    PREFIX + "оштрафовать ФК «Балтика» г. Калининград на 2 000 рублей.",
    "«Акрон» – «Факел»",
    AKRON_PREFIX + "оштрафовать ФК «Акрон» г. Тольятти на 3 000 рублей.",
    "ПФК ЦСКА – «Ахмат»",
    CSKA_PREFIX + "оштрафовать главного тренера РФК «Ахмат» г. Грозный "
    "Тестова А.Б. на 4 000 рублей.",
    "«Динамо-Москва» – «Краснодар»",
    DYNAMO_PREFIX + "оштрафовать ФК «Динамо-Москва» г. Москва на 5 000 рублей.",
    "Разное",
    RED_CARD_PREFIX + "отказать ФК «Динамо-Москва» г. Москва в удовлетворении заявления "
    "об отмене удаления, примененного судьей к футболисту "
    "ФК «Динамо-Москва» г. Москва Тестову Тесту.",
    "Дисциплинарные нарушения",
    NO_EXTRA_PREFIX + "не применять в отношении футболиста ФК «Акрон» г. Тольятти "
    "Тестова Теста дополнительную дисквалификацию помимо автоматической.",
    DENIAL_PREFIX + "дисквалифицировать футболиста ФК «Динамо-Москва» г. Москва "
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
    (10, LINES[10].replace("112", "112; аннулировать результат")),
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


@pytest.mark.parametrize("index,old,new", [
    (3, "12.16.", "12.17."),
    (4, "статьи 111", "статьи 112"),
    (6, "4.7.", "4.8."),
    (8, "технической зоны", "технической зоны и отменить итог матча"),
    (10, "34 приложения", "33 приложения"),
    (12, "статьи 52", "статьи 53"),
    (14, "статьей 16", "статьей 17"),
    (15, "статьи 94", "статьи 95"),
])
def test_unrecognized_or_injected_legal_ground_refused(index, old, new):
    lines = list(LINES)
    assert old in lines[index]
    lines[index] = lines[index].replace(old, new, 1)
    with pytest.raises(DataError):
        parse(lines)


def test_swapped_legal_grounds_refused_even_when_operatives_are_unchanged():
    lines = list(LINES)
    lines[6] = lines[6].replace(AKRON_PREFIX, PREFIX, 1)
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

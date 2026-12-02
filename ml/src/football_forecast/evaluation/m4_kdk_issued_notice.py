"""Narrow, offline review of the visible RPL section of RFS notice 225665.

The input is a caller-supplied visible-text projection, NOT original HTML or
authenticated extraction. This recognizes one published notice layout only;
unknown clauses or revisions are refused. No access, fetch, clearance or I/O.
"""
import re
from dataclasses import dataclass, field
from datetime import date

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_club_report_review import PENDING_KDK_FIXTURES

NOTICE_URL = "https://www.rfs.ru/news/225665"
NOTICE_DATE = date(2026, 11, 26)
START = "Альфа-Банк Чемпионат России"
END = "PARI Первая лига"
MAX_TEXT_CHARS = 100_000

_AMOUNT = r"[1-9][0-9]{0,2}(?: [0-9]{3}){0,3}"
_NAME = r"[А-ЯЁ][а-яё]+(?:-[А-ЯЁ][а-яё]+)? [А-ЯЁ][а-яё]+"
_INITIALS = r"[А-ЯЁ][а-яё]+ [А-ЯЁ][.] ?[А-ЯЁ][.]"
_DYNAMO = r'ФК «Динамо-Москва» г[.] Москва'
_AKRON = r'ФК «Акрон» г[.] Тольятти'
_DATE_LINE = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9], 26 ноября 2026")
_UNEXPECTED = re.compile(
    r"присуд|аннулир|переигров|техническ(?:ое|ого) поражен|"
    r"измен(?:ить|ение) (?:итог|результат)|отложить|оставить без рассмотрения",
    re.IGNORECASE,
)


def _fine(recipient):
    return rf"оштрафовать {recipient} на {_AMOUNT} рублей[.]"


def _ground(article, *, part=None, annex=None, reason=""):
    """Match only the reviewed legal reference and reason, never free prose."""
    reference = (
        rf"с частью {part} статьи {article}" if part is not None
        else rf"со стать[её]й {article}"
    )
    reference += " дисциплинарного регламента РФС"
    if annex is not None:
        reference += rf" и пунктом {annex} приложения № 1 дисциплинарного регламента РФС"
    return "В соответствии " + reference + (" " + re.escape(reason) if reason else "")


def _rule_violation(rule, regulation="регламента"):
    return _ground(
        111, part=1, annex=33,
        reason=f"за иные нарушения регламента соревнования (пункт {rule}. {regulation})",
    )


_RULE_12_16 = _rule_violation("12.16")
_RULE_4_7 = _rule_violation("4.7", "технического регламента")


# Fixed section sequence from the published notice. A different notice or a
# changed count/recipient/operative clause is not automatically equivalent.
_GROUPS = (
    (
        "«Оренбург» – «Балтика»", "rpl-2026-27-r15-20261121-1000",
        ((_RULE_12_16, _fine(r'ФК «Оренбург» г[.] Оренбург')),
         (_RULE_12_16, _fine(r'ФК «Балтика» г[.] Калининград'))),
    ),
    (
        "«Акрон» – «Факел»", "rpl-2026-27-r15-20261121-1215",
        ((_RULE_4_7, _fine(_AKRON)),),
    ),
    (
        "ПФК ЦСКА – «Ахмат»", "rpl-2026-27-r15-20261121-1645",
        ((_ground(90, annex=7, reason="за выход за пределы технической зоны"),
          _fine(rf'главного тренера РФК «Ахмат» г[.] Грозный {_INITIALS}')),),
    ),
    (
        "«Динамо-Москва» – «Краснодар»", "rpl-2026-27-r15-20261122-1100",
        ((_ground(112, annex=34, reason="за скандирование зрителями оскорбительных выражений"),
          _fine(_DYNAMO)),),
    ),
    (
        "Разное", None,
        ((_ground(52, part=1),
          rf"отказать {_DYNAMO} в удовлетворении заявления об отмене удаления, "
          rf"примененного судьей к футболисту {_DYNAMO} {_NAME}[.]"),),
    ),
    (
        "Дисциплинарные нарушения", None,
        ((_ground(16),
          rf"не применять в отношении футболиста {_AKRON} {_NAME} "
          r"дополнительную дисквалификацию помимо автоматической[.]"),
         (_ground(94, part=1, reason="за лишение соперника явной возможности забить гол"),
          rf"дисквалифицировать футболиста {_DYNAMO} {_NAME} "
          r"на [1-9][0-9]? матч(?:а|ей)? РПЛ[.]")),
    ),
)
assert frozenset(key for _, key, _ in _GROUPS if key) == PENDING_KDK_FIXTURES


@dataclass(frozen=True, slots=True)
class IssuedNoticeSectionReview:
    """Only the recognized visible-section claims, not a KDK clearance."""

    locator: str
    published_date: date
    fixture_sanction_counts: tuple[tuple[str, int], ...]
    other_sanction_count: int
    classification: str = field(
        default="PRIVATE_KDK_ISSUED_NOTICE_SANCTIONS_ONLY_CLAIMS", init=False,
    )
    publisher_authenticated: bool = field(default=False, init=False)
    scope_complete: bool = field(default=False, init=False)
    kdk_clearance_attested: bool = field(default=False, init=False)
    settlement_authorized: bool = field(default=False, init=False)
    scoring_authorized: bool = field(default=False, init=False)


def _deny():
    raise DataError("M4-A6 RFS issued-notice section refused")


def parse_rfs_225665_visible_section(
    locator: str, visible_text: str,
) -> IssuedNoticeSectionReview:
    """Check all expected RPL clauses; retain only a small candidate summary.

    A future source-specific HTML extractor must independently select the
    article and preserve block boundaries. Neither a hash of this projection
    nor this result can substitute for original-body evidence. The printed
    publication date is not a trusted issuance time or UTC timestamp.
    """
    if (
        type(locator) is not str or locator != NOTICE_URL
        or type(visible_text) is not str
        or not 1 <= len(visible_text) <= MAX_TEXT_CHARS
        or "\x00" in visible_text
    ):
        _deny()
    lines = [" ".join(line.split()) for line in visible_text.splitlines()]
    lines = [line for line in lines if line]
    if lines.count(START) != 1 or lines.count(END) != 1:
        _deny()
    start, end = lines.index(START), lines.index(END)
    dates = [i for i, line in enumerate(lines) if _DATE_LINE.fullmatch(line)]
    if len(dates) != 1 or not dates[0] < start < end:
        _deny()
    section = lines[start + 1:end]
    if len(section) != sum(1 + len(patterns) for _, _, patterns in _GROUPS):
        _deny()
    cursor = 0
    counts = []
    other_count = 0
    for heading, key, patterns in _GROUPS:
        if section[cursor] != heading:
            _deny()
        cursor += 1
        for ground, pattern in patterns:
            line = section[cursor]
            cursor += 1
            if len(line) > 2_000 or _UNEXPECTED.search(line):
                _deny()
            parts = re.split(r" [–—] ", line)
            if (
                len(parts) != 2 or not parts[0].startswith(("– ", "— "))
                or not re.fullmatch(ground, parts[0][2:])
                or not re.fullmatch(pattern, parts[1])
            ):
                _deny()
        if key is None:
            other_count += len(patterns)
        else:
            counts.append((key, len(patterns)))
    return IssuedNoticeSectionReview(
        NOTICE_URL, NOTICE_DATE, tuple(counts), other_count,
    )

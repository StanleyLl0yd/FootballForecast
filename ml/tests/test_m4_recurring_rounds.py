"""Synthetic only: repeat the reviewed round without altering first A5."""
from datetime import UTC, datetime, timedelta

import pytest
from test_m4_future_rpl_identity import _RU, _encode

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_future_rpl_identity import (
    DIRECTED,
    verify_directed_future_identities,
)
from football_forecast.research.m4_future_rpl_independent import (
    MATCHTV_NAMES,
    verify_live_matchtv_calendar,
)
from football_forecast.research.m4_future_rpl_source import (
    COMPETITION,
    inspect_future_rpl_source,
)
from football_forecast.research.m4_future_shadow import future_fixtures_from_validated_source
from football_forecast.research.m4_rpl_rounds import (
    round_calendar,
    round_directed,
    round_first_kickoff,
)

OBSERVED = datetime(2026, 12, 4, 12, tzinfo=UTC)


def _rows():
    rows = {day: [] for day in round_calendar(17)}
    for index, (slot, (home, away)) in enumerate(round_directed(17).items()):
        rows[slot[:10]].append({
            "id": f"synthetic_round17_{index}", "competitionId": COMPETITION,
            "season": "2026/27", "status": "scheduled", "kickoffAt": slot,
            "score": None, "homeTeam": {"name": _RU[home], "id": f"team_{home}"},
            "awayTeam": {"name": _RU[away], "id": f"team_{away}"},
        })
    return rows


def _matchtv():
    parts = ["Тур 17"]
    markers = ("04 декабря пятница", "05 декабря суббота", "06 декабря воскресенье")
    for day, marker in zip(round_calendar(17), markers, strict=True):
        parts.append(marker)
        for slot, (home, away) in round_directed(17).items():
            if slot.startswith(day):
                local = datetime.fromisoformat(slot.replace("Z", "+00:00")) + timedelta(hours=3)
                parts.extend((MATCHTV_NAMES[home], MATCHTV_NAMES[away], local.strftime("%H:%M")))
    parts.append("Тур 18")
    return ("<html><body>" + " ".join(parts) + " " * 512 + "</body></html>").encode()


def test_round17_separate_exact_identity_and_private_keys():
    data = _encode(_rows())
    receipt = inspect_future_rpl_source(data, OBSERVED, round_number=17)
    assert (receipt.days, receipt.fixtures, receipt.club_identities) == (3, 8, 16)
    assert not receipt.forecast_written and not receipt.model_approved
    verify_directed_future_identities(data, round_number=17)
    fixtures = future_fixtures_from_validated_source(data, round_number=17)
    assert fixtures[0].fixture_key == "rpl-2026-27-r17-20261204-1630"
    assert fixtures[-1].fixture_key == "rpl-2026-27-r17-20261206-1630"
    assert len({fixture.mapping_sha256 for fixture in fixtures}) == 8
    assert len(verify_live_matchtv_calendar(_matchtv(), OBSERVED, round_number=17)) == 64
    assert next(iter(DIRECTED)) == "2026-11-20T16:30:00Z"
    with pytest.raises(DataError):
        inspect_future_rpl_source(data, OBSERVED)
    with pytest.raises(DataError):
        future_fixtures_from_validated_source(data)


@pytest.mark.parametrize("number", [16, 18, 30, "17", True])
def test_unreviewed_round_refuses(number):
    with pytest.raises(DataError):
        round_directed(number)


def test_late_clock_and_revised_or_played_fixture_refuse():
    data = _encode(_rows())
    late = round_first_kickoff(17) - timedelta(minutes=14)
    with pytest.raises(DataError):
        inspect_future_rpl_source(data, late, round_number=17)
    with pytest.raises(DataError):
        verify_live_matchtv_calendar(_matchtv(), late, round_number=17)
    for old, new in (("19:30", "19:35"), ("Зенит Балтика", "Балтика Зенит"),
                     ("Зенит Балтика", "Зенит 2 Балтика 0"), ("Тур 17", "Тур 16")):
        with pytest.raises(DataError):
            verify_live_matchtv_calendar(
                _matchtv().decode().replace(old, new).encode(), OBSERVED, round_number=17,
            )
    rows = _rows()
    rows["2026-12-05"][0]["status"] = "finished"
    with pytest.raises(DataError):
        inspect_future_rpl_source(_encode(rows), OBSERVED, round_number=17)
    rows = _rows()
    row = rows["2026-12-05"][0]
    row["homeTeam"], row["awayTeam"] = row["awayTeam"], row["homeTeam"]
    with pytest.raises(DataError):
        verify_directed_future_identities(_encode(rows), round_number=17)

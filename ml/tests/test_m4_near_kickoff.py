"""Synthetic D4 candidate evidence only. No live source or forecast write."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from json import dumps

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_future_rpl_source import COMPETITION, SEASON
from football_forecast.research.m4_near_kickoff import (
    ExactSchedule,
    PrematchStatus,
    StartingXI,
    admit_near_kickoff,
    admit_openfoot_prematch,
    slot_state,
)
from football_forecast.research.m4_window_calendar import MATCHTV_NAMES

KICKOFF = datetime(2027, 2, 26, 15, tzinfo=UTC)
ANCHOR = ExactSchedule(
    "rpl-2026-27-zenit-akron", "zenit", "akron", "team_zenit", "team_akron",
    "synthetic-fixture", KICKOFF, KICKOFF-timedelta(days=2),
    KICKOFF-timedelta(hours=18),
)
T60 = KICKOFF-timedelta(hours=1)
T1 = KICKOFF-timedelta(minutes=1)


def match():
    return {
        "id": ANCHOR.source_match_id,
        "competitionId": COMPETITION, "season": SEASON,
        "homeTeam": {"id": ANCHOR.home_provider_id, "name": MATCHTV_NAMES[ANCHOR.home]},
        "awayTeam": {"id": ANCHOR.away_provider_id, "name": MATCHTV_NAMES[ANCHOR.away]},
        "kickoffAt": KICKOFF.isoformat().replace("+00:00", "Z"),
        "status": "scheduled", "score": {"home": None, "away": None},
    }


def raw(rows=None, **meta):
    rows = [match()] if rows is None else rows
    return dumps({
        "data": rows,
        "meta": {"count": len(rows), "access": {"authenticated": True, "plan": "starter"},
                 **meta},
    }).encode()


def status_claims(now):
    return {
        "openfoot": admit_openfoot_prematch(raw(), ANCHOR, now-timedelta(seconds=2)),
        "matchtv": PrematchStatus(
            "matchtv", ANCHOR.fixture_key, KICKOFF, now-timedelta(seconds=1),
            "b"*64, "NOT_STARTED",
        ),
    }


def xis(observed_at=KICKOFF-timedelta(minutes=70)):
    return tuple(
        StartingXI(
            "official_club", ANCHOR.fixture_key, KICKOFF, club,
            tuple(f"{club}_player_{i}" for i in range(11)),
            observed_at, digest*64,
        )
        for club, digest in (("zenit", "c"), ("akron", "d"))
    )


def admit(slot="T60", now=T60, **overrides):
    args = {
        "checked_at": now, "known_play_or_result": False, **status_claims(now),
        "lineups": xis(now-timedelta(seconds=2)) if slot == "T1" else xis(),
    }
    return admit_near_kickoff(ANCHOR, slot, **(args | overrides))


@pytest.mark.parametrize(("slot", "lead", "expected"), [
    ("T60", 3901, "EARLY"), ("T60", 3900, "DUE"), ("T60", 3300, "DUE"),
    ("T60", 3299, "MISSED"), ("T1", 76, "EARLY"), ("T1", 75, "DUE"),
    ("T1", 45, "DUE"), ("T1", 44, "MISSED"), ("T1", 0, "MISSED"),
    ("T1", -1, "MISSED"),
])
def test_actual_slot_boundaries(slot, lead, expected):
    assert slot_state(ANCHOR, slot, KICKOFF-timedelta(seconds=lead)) == expected


def test_both_slots_keep_actual_time_and_confirmed_lineups():
    initial = admit()
    assert initial.checked_at == initial.target_at == T60
    assert initial.lead_seconds == 3600 and initial.lineups_observed
    later = admit("T1", T1+timedelta(seconds=7))
    assert later.target_at == T1
    assert later.checked_at == T1+timedelta(seconds=7)
    assert later.lead_seconds == 53 and later.lineups_observed


def test_no_reopening_late_schedule_or_known_play():
    late = replace(ANCHOR, confirmed_at=ANCHOR.prior_possible_play_at)
    with pytest.raises(DataError):
        slot_state(late, "T1", T1)
    for value in (True, None, 0):
        with pytest.raises(DataError):
            admit(known_play_or_result=value)
    with pytest.raises(DataError):
        slot_state(ANCHOR, "T1", T1.replace(tzinfo=None))
    with pytest.raises(DataError):
        admit("T1", KICKOFF-timedelta(seconds=30))


@pytest.mark.parametrize("changes", [
    {"status": "live"}, {"status": "finished"}, {"status": "postponed"},
    {"resultKind": "played"}, {"technical": True}, {"revised": True},
    {"cancelled": True}, {"awarded": 0}, {"score": {"home": 0, "away": 0}},
    {"score": {}}, {"score": {"home": None}},
    {"id": "rekeyed-fixture"}, {"season": "2025/26"},
    {"kickoffAt": "2027-02-26T16:00:00Z"},
])
def test_openfoot_refuses_conflicting_status_identity_or_scope(changes):
    with pytest.raises(DataError):
        admit_openfoot_prematch(raw([match() | changes]), ANCHOR, T60)


def test_openfoot_refuses_duplicate_pairs_wrong_ids_and_nonstarter():
    other = match() | {"id": "duplicate-fixture"}
    for body in (
        raw([match(), other]), raw([match(), match()]), raw([]),
        raw(access={"authenticated": True, "plan": "developer"}),
        raw(access={"authenticated": False, "plan": "starter"}),
        raw(pagination={"has_more": True}), raw(scope={"window": "partial"}),
        raw([match() | {"homeTeam": {"id": "other-team", "name": MATCHTV_NAMES["zenit"]}}]),
    ):
        with pytest.raises(DataError):
            admit_openfoot_prematch(body, ANCHOR, T60)


def test_two_fresh_independent_status_claims_required():
    claims = status_claims(T1)
    tv = claims["matchtv"]
    for bad in (
        replace(tv, status="SCHEDULED"), replace(tv, issuer="openfoot"),
        replace(tv, observed_at=T1-timedelta(seconds=11)),
        replace(tv, observed_at=T1+timedelta(seconds=1)),
        replace(tv, kickoff_at=KICKOFF+timedelta(minutes=1)),
        replace(tv, response_sha256=claims["openfoot"].response_sha256),
        replace(tv, fixture_key="different-fixture"),
    ):
        with pytest.raises(DataError):
            admit("T1", T1, matchtv=bad)
    with pytest.raises(DataError):
        admit(matchtv=replace(status_claims(T60)["matchtv"],
                              observed_at=T60-timedelta(seconds=121)))


@pytest.mark.parametrize(("slot", "now"), [("T60", T60), ("T1", T1)])
def test_official_lineups_are_required_at_both_slots(slot, now):
    home, away = xis(now-timedelta(seconds=2))
    with pytest.raises(DataError, match="M4_NEAR_KICKOFF_LINEUP_REQUIRED"):
        admit(slot, now, lineups=None)
    for bad in (
        (home,), (),
        (replace(home, issuer="prediction"), away),
        (replace(home, player_ids=home.player_ids[:10]), away),
        (replace(home, player_ids=(home.player_ids[0],)*11), away),
        (home, replace(away, player_ids=home.player_ids)),
        (replace(home, observed_at=KICKOFF-timedelta(minutes=91)), away),
        (away, home),
    ):
        with pytest.raises(DataError, match="M4_NEAR_KICKOFF_LINEUP_EVIDENCE"):
            admit(slot, now, lineups=bad)
    with pytest.raises(DataError, match="M4_NEAR_KICKOFF_LINEUP_EVIDENCE"):
        admit(slot, now, lineups=(home, replace(away, club="zenit")))


def test_t1_requires_fresh_reconfirmation_of_both_official_xis():
    home, away = xis(T1-timedelta(seconds=10))
    assert admit("T1", T1, lineups=(home, away)).lineups_observed
    for bad in (
        xis(),
        (replace(home, observed_at=T1-timedelta(seconds=11)), away),
        (home, replace(away, observed_at=T1-timedelta(seconds=11))),
        (home, replace(away, observed_at=T1+timedelta(seconds=1))),
    ):
        with pytest.raises(DataError, match="M4_NEAR_KICKOFF_LINEUP_EVIDENCE"):
            admit("T1", T1, lineups=bad)
    changed = replace(home, player_ids=(*home.player_ids[:10], "zenit_late_replacement"))
    assert admit("T1", T1, lineups=(changed, away)).lineups_observed

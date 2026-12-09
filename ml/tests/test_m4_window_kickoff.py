from datetime import UTC, date, datetime
from json import dumps

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_window_calendar import planned_window, scheduled_displays
from football_forecast.research.m4_window_kickoff import (
    CalendarAnchor,
    corroborate_calendar_day,
    corroborate_scheduled_day,
    pending_calendar_dates,
    pending_schedule_days,
)

NOW = datetime(2026, 12, 9, tzinfo=UTC)
IDS = {"zenit": "club-z", "fakel": "club-f", "rostov": "club-r", "cska": "club-c"}


def displays():
    return scheduled_displays(
        "<p>Тур 18 26 февраля пятница Зенит Факел 18:30 Ростов ЦСКА 20:45</p>"
        "<p>Тур 19 05 марта пятница Балтика Родина TBA</p>".encode(), NOW,
    )


def row(home, away, home_id, away_id, kickoff, match_id):
    return {
        "competitionId": "comp_premier_league_rus", "season": "2026/27",
        "status": "scheduled", "id": match_id, "kickoffAt": kickoff,
        "homeTeam": {"name": home, "id": home_id},
        "awayTeam": {"name": away, "id": away_id}, "score": None,
    }


def envelope(*rows, plan="starter"):
    return dumps({"data": rows, "meta": {"count": len(rows),
                 "access": {"authenticated": True, "plan": plan}}}).encode()


def test_only_two_source_agreement_and_no_full_round_gate():
    match = row("Zenit", "Fakel", "club-z", "club-f", "2027-02-26T15:30:00Z", "match-z")
    other = row("Rostov", "CSKA", "club-r", "club-c", "2027-02-26T18:00:00Z", "match-r")
    assert corroborate_scheduled_day(envelope(match, other), displays(), IDS, NOW) == {
        "rpl-2026-27-zenit-fakel": "match-z",
    }
    assert displays()[-1].candidate_kickoff is None


def test_revised_date_and_moscow_clock_are_candidates_not_confirmations():
    rows = scheduled_displays(
        "<p>Тур 18 02 марта вторник Зенит Факел 17:00 Ростов ЦСКА 00:00</p>".encode(),
        NOW,
    )
    assert rows[0].candidate_kickoff == datetime(2027, 3, 2, 14, tzinfo=UTC)
    assert rows[1].candidate_kickoff is None
    assert corroborate_scheduled_day(envelope(), rows, IDS, NOW) == {}


def test_wrong_ids_duplicate_played_or_stale_never_admitted():
    match = row("Zenit", "Fakel", "club-z", "club-f", "2027-02-26T15:30:00Z", "match-z")
    assert corroborate_scheduled_day(envelope(match, match), displays(), IDS, NOW) == {}
    assert corroborate_scheduled_day(envelope(match), displays(), {}, NOW) == {}
    assert corroborate_scheduled_day(
        envelope(match), displays(), IDS, datetime(2027, 2, 26, 15, 16, tzinfo=UTC),
    ) == {}
    match["status"] = "finished"
    assert corroborate_scheduled_day(envelope(match), displays(), IDS, NOW) == {}


def test_paid_or_wrong_season_scope_refused():
    with pytest.raises(DataError):
        corroborate_scheduled_day(envelope(plan="pro"), displays(), IDS, NOW)
    match = row("Zenit", "Fakel", "club-z", "club-f", "2027-02-26T15:30:00Z", "match-z")
    match["season"] = "other"
    with pytest.raises(DataError):
        corroborate_scheduled_day(envelope(match), displays(), IDS, NOW)


def test_source_requests_only_for_changed_tracked_exact_clocks():
    first, second, tba = displays()
    assert pending_schedule_days((first, second, tba), {
        first.key: (first.round_number, first.candidate_kickoff),
        tba.key: (None, None),
    }, NOW) == {}
    assert pending_schedule_days((first, second, tba), {
        first.key: (None, None), second.key: (None, None), tba.key: (None, None),
    }, NOW) == {"2027-02-26": [first, second]}
    assert pending_schedule_days((first,), {
        first.key: (18, datetime(2026, 12, 8, tzinfo=UTC)),
    }, NOW) == {}


def test_date_change_requires_agreement_but_ordinary_tba_does_not():
    rows = scheduled_displays(
        "<p>Тур 18 02 марта вторник Зенит Факел TBA "
        "26 февраля пятница Ростов ЦСКА TBA</p>".encode(), NOW,
    )
    moved, ordinary = rows
    assert pending_calendar_dates(rows, {}, NOW) == (moved,)
    tracked = {moved.key: CalendarAnchor(planned_window(moved))}
    assert pending_calendar_dates(rows, tracked, NOW) == (moved,)
    same = {moved.key: CalendarAnchor(planned_window(moved), 18, moved.local_day)}
    assert pending_calendar_dates(rows, same, NOW) == ()
    # Missing initial forecast can still be issued before a later actual day
    # when the reviewed round's original conservative cutoff has passed.
    later = scheduled_displays(
        "<p>Тур 18 01 марта понедельник Зенит Факел TBA</p>".encode(), NOW,
    )
    assert pending_calendar_dates(
        later, {}, datetime(2027, 2, 27, tzinfo=UTC),
    ) == later
    assert pending_calendar_dates((ordinary,), {}, datetime(2027, 2, 26, tzinfo=UTC)) == ()


def test_date_only_team_agreement_never_invents_exact_time():
    display, = scheduled_displays(
        "<p>Тур 18 02 марта вторник Зенит Факел TBA</p>".encode(), NOW,
    )
    match = row("Zenit", "Fakel", "club-z", "club-f", "2027-03-02T15:30:00Z", "match-z")
    agreement = corroborate_calendar_day(envelope(match), display, "club-z", "club-f", NOW)
    assert agreement is not None
    assert agreement.scheduled_day == date(2027, 3, 2)
    assert agreement.scheduled_kickoff is None
    assert corroborate_calendar_day(
        envelope(match), display, "club-z", "club-f", NOW, "other-match",
    ) is None
    assert corroborate_calendar_day(
        envelope(match), display, "club-z", "club-f", datetime(2027, 3, 2, tzinfo=UTC),
    ) is None
    assert corroborate_calendar_day(envelope(), display, "club-z", "club-f", NOW) is None
    match["kickoffAt"] = "2027-03-01T15:30:00Z"
    assert corroborate_calendar_day(envelope(match), display, "club-z", "club-f", NOW) is None
    match["kickoffAt"] = "2027-03-02T15:30:00Z"
    match["status"] = "finished"
    assert corroborate_calendar_day(envelope(match), display, "club-z", "club-f", NOW) is None


def test_exact_time_and_disappearing_clock_are_separate_schedule_observations():
    display, = scheduled_displays(
        "<p>Тур 18 02 марта вторник Зенит Факел 18:30</p>".encode(), NOW,
    )
    match = row("Zenit", "Fakel", "club-z", "club-f", "2027-03-02T15:30:00Z", "match-z")
    agreement = corroborate_calendar_day(envelope(match), display, "club-z", "club-f", NOW)
    assert agreement.scheduled_kickoff == display.candidate_kickoff
    match["kickoffAt"] = "2027-03-02T16:30:00Z"
    assert corroborate_calendar_day(
        envelope(match), display, "club-z", "club-f", NOW,
    ).scheduled_kickoff is None
    tba, = scheduled_displays(
        "<p>Тур 18 02 марта вторник Зенит Факел TBA</p>".encode(), NOW,
    )
    tracked = {display.key: CalendarAnchor(
        planned_window(display), 18, display.local_day, display.candidate_kickoff,
    )}
    assert pending_calendar_dates((tba,), tracked, NOW) == (tba,)

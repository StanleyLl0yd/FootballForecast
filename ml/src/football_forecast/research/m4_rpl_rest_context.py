"""D3a: conservative RPL calendar separation, not total physical rest.

Fixed observation contract in #304 comment 7691579015. No model coefficient,
source request, database write, or access to historical evaluation outcomes.
"""
from dataclasses import dataclass
from datetime import date, datetime

from football_forecast.research.m4_current_form_source import (
    CLUBS,
    ResultEvidence,
    admit_current_form,
)


@dataclass(frozen=True, slots=True)
class CalendarGap:
    previous_match_day: date
    earliest_days: int
    latest_days: int


@dataclass(frozen=True, slots=True)
class RPLRestContext:
    observed_at: datetime
    committed_at: datetime
    input_cut_at: datetime
    window_start: date
    window_end: date
    home: CalendarGap | None
    away: CalendarGap | None


def admit_rpl_rest_context(
    *,
    observed_at: datetime,
    committed_at: datetime,
    as_of: datetime,
    facts: list,
    agreed_finished: int,
    agreed_scheduled: int,
    ids: dict[str, str],
    home: str,
    away: str,
    target_round: int,
    target_day: date,
    corrections: tuple[ResultEvidence, ...] = (),
) -> RPLRestContext:
    """Return bounded calendar-day gaps or unknown, never actual rest hours.

    Caller must provide the latest immutable primary snapshot and latest
    as-of result observations, as for D2. Require the complete directed
    fixture set for each reported club, not guessed missing matches.
    """
    admitted = admit_current_form(
        observed_at=observed_at, committed_at=committed_at, as_of=as_of,
        facts=facts, agreed_finished=agreed_finished, agreed_scheduled=agreed_scheduled,
        ids=ids, home=home, away=away, target_round=target_round,
        target_day=target_day, corrections=corrections,
    )
    target = next(f for f in facts if (f["home"], f["away"]) == (home, away))
    start = date.fromisoformat(target["window_start"])
    end = date.fromisoformat(target["window_end"])
    scored = {(s.home, s.away): s.day for s in admitted.scores}
    result_pairs = {(s.home, s.away) for s in corrections}

    def gap(team: str) -> CalendarGap | None:
        club_facts = [f for f in facts if team in (f["home"], f["away"])]
        expected = {(team, other) for other in CLUBS if other != team}
        expected |= {(other, team) for other in CLUBS if other != team}
        if {(f["home"], f["away"]) for f in club_facts} != expected:
            return None
        previous = []
        for f in club_facts:
            pair = f["home"], f["away"]
            if pair == (home, away):
                continue
            if f["home_goals"] is None:
                # A pending match might be played before or within the target
                # window. Contradicted schedule evidence is also unknown.
                if pair in result_pairs or date.fromisoformat(f["window_start"]) <= end:
                    return None
            else:
                if pair not in scored:
                    return None
                previous.append(scored[pair])
        if not previous:
            return None
        last = max(previous)
        if last >= start:
            return None
        return CalendarGap(last, (start-last).days, (end-last).days)

    return RPLRestContext(
        observed_at, committed_at, as_of, start, end, gap(home), gap(away),
    )

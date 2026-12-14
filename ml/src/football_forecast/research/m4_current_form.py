"""Fixed exploratory current-season venue-form challenger; no writes or fitting.

Pre-registered in #304, comment 7678562530. Existing 12-match shrinkage
uses the frozen historical venue means as priors. Current factual scores
are preliminary observations, not strict played-final attestations.
"""
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from football_forecast.data.contracts import DataError
from football_forecast.models.poisson import ScoreDistribution, poisson_score_distribution
from football_forecast.research.m3_synthetic_team_poisson import (
    MAX_RATE,
    MIN_RATE,
    TEAM_PSEUDO_MATCHES,
)
from football_forecast.research.m4_private_candidate import (
    PrivateCandidate,
    _validated_candidate_data,
)
from football_forecast.research.m4_window_calendar import (
    MSK,
    reviewed_model_ids,
    unambiguous_provider_ids,
)

METHOD = "m4-current-venue-form-shrink12-v1"


@dataclass(frozen=True, slots=True)
class CurrentScore:
    season: str
    home: str
    away: str
    day: date
    home_goals: int
    away_goals: int
    state: str


@dataclass(frozen=True, slots=True)
class CurrentForm:
    observed_at: datetime
    committed_at: datetime
    scores: tuple[CurrentScore, ...]


def current_form_distribution(
    candidate: PrivateCandidate,
    ids: dict[str, str],
    home: str,
    away: str,
    form: CurrentForm,
    *,
    issued_at: datetime,
    cutoff: datetime,
) -> ScoreDistribution:
    """Forecast known teams only from a prior immutable current-season snapshot.

    The caller must attest source agreement, provenance and latest snapshot
    selection; the helper does not establish those facts or authorize writes.
    """
    data = _validated_candidate_data(candidate)
    if not isinstance(form, CurrentForm) or any(
        not isinstance(t, datetime) or t.tzinfo != UTC
        for t in (form.observed_at, form.committed_at, issued_at, cutoff)
    ):
        raise DataError("M4 form: UTC evidence required")
    if not form.observed_at <= form.committed_at <= issued_at < cutoff:
        raise DataError("M4 form: non-prospective evidence")
    if form.committed_at - form.observed_at > timedelta(hours=2):
        raise DataError("M4 form: stale ingestion")
    today = issued_at.astimezone(MSK).date()
    if not date(2026, 7, 1) <= today < date(2027, 7, 1):
        raise DataError("M4 form: season scope")
    if type(form.scores) is not tuple or len(form.scores) > 240:
        raise DataError("M4 form: bounded snapshot required")
    if type(ids) is not dict or unambiguous_provider_ids(ids.items()) != ids:
        raise DataError("M4 form: ambiguous provider identity")
    teams = {row[0]: row[1:] for row in data["teams"]}
    resolved = reviewed_model_ids(ids, set(teams))
    if home == away or home not in resolved or away not in resolved:
        raise DataError("M4 form: unknown identity: ABSTAIN")
    prior = TEAM_PSEUDO_MATCHES
    mu_h, mu_a = data["leagueHome"], data["leagueAway"]
    h, a = teams[resolved[home]], teams[resolved[away]]
    home_attack = (h[2] + prior * mu_h) / (h[0] + prior)
    home_defence = (h[3] + prior * mu_a) / (h[0] + prior)
    away_attack = (a[4] + prior * mu_a) / (a[1] + prior)
    away_defence = (a[5] + prior * mu_h) / (a[1] + prior)
    seen = set()
    daily = Counter()
    hn = an = hs = hc = away_scored = ac = 0
    observed_day = form.observed_at.astimezone(MSK).date()
    for row in form.scores:
        if (not isinstance(row, CurrentScore) or row.season != "2026/27"
                or type(row.day) is not date or row.home == row.away
                or row.home not in ids or row.away not in ids
                or not date(2026, 7, 1) <= row.day < min(today, observed_day)
                or row.state not in ("AGREED", "ADVERSE", "UNRESOLVED")
                or any(type(g) is not int or not 0 <= g <= 20
                       for g in (row.home_goals, row.away_goals))):
            raise DataError("M4 form: invalid current-season evidence")
        key = row.home, row.away
        if key in seen or key == (home, away):
            raise DataError("M4 form: repeated pair or target already observed")
        seen.add(key)
        for club in key:
            daily[row.day, club] += 1
            if daily[row.day, club] > 1:
                raise DataError("M4 form: conflicting daily identity")
        if row.state != "AGREED" or not all(club in resolved for club in key):
            continue
        if row.home == home:
            hn += 1
            hs += row.home_goals
            hc += row.away_goals
        if row.away == away:
            an += 1
            away_scored += row.away_goals
            ac += row.home_goals
    home_attack = (prior * home_attack + hs) / (prior + hn) if hn else home_attack
    home_defence = (prior * home_defence + hc) / (prior + hn) if hn else home_defence
    away_attack = (prior * away_attack + away_scored) / (prior + an) if an else away_attack
    away_defence = (prior * away_defence + ac) / (prior + an) if an else away_defence
    lambda_h = max(MIN_RATE, min(MAX_RATE, home_attack * away_defence / mu_h))
    lambda_a = max(MIN_RATE, min(MAX_RATE, away_attack * home_defence / mu_a))
    return poisson_score_distribution(lambda_h, lambda_a, cutoff=8)

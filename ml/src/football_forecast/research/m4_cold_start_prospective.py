"""Research-only admission and paired predictions for a cold-start study.

No database, network, clock or publication access. A protected caller must
still prove original revision, fresh calendar, server-time cutoff and
immutability before any prospective record can be captured.
"""
from dataclasses import dataclass

from football_forecast.models.poisson import ScoreDistribution
from football_forecast.research.m4_private_candidate import (
    PrivateCandidate,
    _validated_candidate_data,
    _venue_distribution,
    private_cold_start_distribution,
)
from football_forecast.research.m4_window_calendar import (
    reviewed_model_ids,
    unambiguous_provider_ids,
)
from football_forecast.research.m4_window_kickoff import _valid_id


@dataclass(frozen=True, slots=True)
class ColdStartPair:
    model_keys: tuple[str, str]
    unseen_ids: frozenset[str]
    challenger: ScoreDistribution
    league: ScoreDistribution


def prospective_pair(
    candidate: PrivateCandidate,
    verified_ids: dict[str, str],
    home: str,
    away: str,
    *,
    original_provider_ids: tuple[str | None, str | None],
    original_reason: str | None,
) -> ColdStartPair | None:
    """Return matched predictions only for a true model-coverage abstention."""
    if (original_reason != "UNKNOWN_MODEL_CLUB_ID" or home == away
            or unambiguous_provider_ids(verified_ids.items()) != verified_ids
            or not all(_valid_id(value) for value in verified_ids.values())
            or home not in verified_ids or away not in verified_ids
            or (verified_ids[home], verified_ids[away]) != original_provider_ids):
        return None

    data = _validated_candidate_data(candidate)
    model_ids = {row[0] for row in data["teams"]}
    resolved = reviewed_model_ids(verified_ids, model_ids)
    keys = []
    unseen = set()
    for club in (home, away):
        provider = verified_ids[club]
        key = resolved.get(club)
        if key is not None:
            keys.append(key)
        elif reviewed_model_ids({club: provider}, model_ids):
            # A known key/alias suppressed by the full map is ambiguous,
            # not evidence that the club lacks historical training data.
            return None
        else:
            keys.append(provider)
            unseen.add(provider)
    if not unseen or keys[0] == keys[1]:
        return None
    missing = frozenset(unseen)
    challenger = private_cold_start_distribution(
        candidate, keys[0], keys[1], verified_unseen_ids=missing,
    )
    neutral = (0, 0, 0, 0, 0, 0)
    league = _venue_distribution(data, neutral, neutral)
    return ColdStartPair((keys[0], keys[1]), missing, challenger, league)

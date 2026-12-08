"""Pure preliminary provider-agreement metrics, not final played results."""
from dataclasses import dataclass
from datetime import datetime
from math import fsum

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_postmatch_sources import postmatch_round_ids
from football_forecast.evaluation.m4_private_prospective import (
    UNIFORM_1X2_BASELINE,
    ShadowVersion,
    summarize_private_shadow,
)
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)
from football_forecast.evaluation.m4_unattested_digest import (
    _utc,
    _validate_untrusted_score_claim,
)
from football_forecast.evaluation.scoring import (
    brier_score,
    log_loss,
    ranked_probability_score,
)
from football_forecast.research.m4_rpl_rounds import round_directed

FROZEN_MODEL_SHA = "b3eeb4cf950c38507572c6c6b4e3db7f133cf7cc2ee0593b2d940c66394b0a0c"


@dataclass(frozen=True, slots=True, repr=False)
class ProviderPair:
    """Untrusted comparison inputs; never a receipt or capability."""

    fixture: FrozenFixtureIdentity
    primary: ProviderResultClaim
    corroboration: ProviderResultClaim
    compared_at: datetime


@dataclass(frozen=True, slots=True, repr=False)
class PreliminarySummary:
    classification: str
    tracked_fixtures: int
    forecasts: int
    abstentions: int
    preliminary_scored: int
    excluded_forecasts: int
    forecast_coverage: float
    evaluated_forecast_fraction: float
    mean_log_loss: float | None
    mean_brier: float | None
    mean_rps: float | None
    prior_log_loss: float | None
    prior_brier: float | None
    prior_rps: float | None
    played_final_attested: bool = False
    kdk_clearance_attested: bool = False
    provider_receipts_authenticated: bool = False
    settlement_authorized: bool = False
    model_approved: bool = False
    publication_authorized: bool = False
    holdout_2025_26_read: bool = False
    round_number: int = 15


def _deny():
    raise DataError("M4 preliminary provider evaluation refused")


def summarize_provider_agreement(
    versions: tuple[ShadowVersion, ...],
    pairs: tuple[ProviderPair, ...],
    known_exclusions: tuple[str, ...],
    inspected_at: datetime,
    *,
    round_number=15,
) -> PreliminarySummary:
    """No I/O. Protected caller must verify A5 and fresh provider receipts.

    The explicit exclusion list conveys known adverse evidence, not clearance.
    Keep every forecast in the denominator even when no pair is available.
    """
    if (
        type(versions) is not tuple or len(versions) != 8
        or type(pairs) is not tuple or len(pairs) > 8
        or type(known_exclusions) is not tuple or len(known_exclusions) > 8
        or not _utc(inspected_at)
    ):
        _deny()
    ids = postmatch_round_ids(round_number)
    directed = round_directed(round_number)
    validated = summarize_private_shadow(versions, (), inspected_at)
    forecasts, abstentions = validated.final_forecasts, validated.final_abstentions
    if forecasts + abstentions != 8 or (round_number == 15 and (forecasts, abstentions) != (6, 2)):
        _deny()
    rows = {row.fixture_key: row for row in versions}
    if set(rows) != set(ids):
        _deny()
    for row in rows.values():
        slot = row.kickoff_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        if (
            row.revision != 1 or row.model_sha256 != FROZEN_MODEL_SHA
            or row.fixture_key !=
                f"rpl-2026-27-r{round_number}-" + row.kickoff_at.strftime("%Y%m%d-%H%M")
            or slot not in directed
            or (row.kind == "FORECAST" and row.prior != UNIFORM_1X2_BASELINE)
        ):
            _deny()
    if any(type(key) is not str or key not in rows for key in known_exclusions):
        _deny()
    excluded = set(known_exclusions)
    if len(excluded) != len(known_exclusions):
        _deny()

    seen = set()
    model_scores = []
    baseline_scores = []
    for pair in pairs:
        if type(pair) is not ProviderPair or type(pair.fixture) is not FrozenFixtureIdentity:
            _deny()
        fixture = pair.fixture
        key = fixture.fixture_key
        if type(key) is not str or key not in rows or key in seen:
            _deny()
        seen.add(key)
        row = rows[key]
        slot = row.kickoff_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        if (
            fixture.kickoff_at != row.kickoff_at
            or (fixture.home_club_key, fixture.away_club_key) != directed[slot]
            or fixture.competition != "RPL" or fixture.season != "2026/27"
            or not _utc(pair.compared_at) or pair.compared_at > inspected_at
        ):
            _deny()
        if key in excluded or row.kind == "ABSTAIN":
            continue
        primary, other = pair.primary, pair.corroboration
        try:
            _validate_untrusted_score_claim(
                fixture, primary, "openfoot", pair.compared_at, round_number=round_number,
            )
            _validate_untrusted_score_claim(
                fixture, other, "matchtv", pair.compared_at, round_number=round_number,
            )
        except DataError:
            continue
        if (
            primary.source_response_sha256 == other.source_response_sha256
            or primary.observed_at > other.observed_at
            or (primary.home_goals, primary.away_goals) != (other.home_goals, other.away_goals)
        ):
            continue
        outcome = (
            0 if primary.home_goals > primary.away_goals
            else 1 if primary.home_goals == primary.away_goals else 2
        )
        model_scores.append((
            log_loss(row.probs, outcome),
            brier_score(row.probs, outcome),
            ranked_probability_score(row.probs, outcome),
        ))
        baseline_scores.append((
            log_loss(UNIFORM_1X2_BASELINE, outcome),
            brier_score(UNIFORM_1X2_BASELINE, outcome),
            ranked_probability_score(UNIFORM_1X2_BASELINE, outcome),
        ))

    def mean(scores, index):
        return fsum(row[index] for row in scores) / len(scores) if scores else None

    n = len(model_scores)
    return PreliminarySummary(
        classification="PRIVATE_PRELIMINARY_PROVIDER_AGREEMENT_UNVERIFIED",
        tracked_fixtures=8, forecasts=forecasts, abstentions=abstentions,
        preliminary_scored=n, excluded_forecasts=forecasts - n,
        forecast_coverage=forecasts / 8,
        evaluated_forecast_fraction=n / forecasts if forecasts else 0.0,
        mean_log_loss=mean(model_scores, 0), mean_brier=mean(model_scores, 1),
        mean_rps=mean(model_scores, 2), prior_log_loss=mean(baseline_scores, 0),
        prior_brier=mean(baseline_scores, 1), prior_rps=mean(baseline_scores, 2),
        round_number=round_number,
    )

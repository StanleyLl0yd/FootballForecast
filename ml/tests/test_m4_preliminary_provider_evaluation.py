"""Synthetic provider-agreement metrics; no actual outcomes or I/O."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from math import log

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_postmatch_sources import MATCHTV_MATCH_IDS
from football_forecast.evaluation.m4_preliminary_provider_evaluation import (
    FROZEN_MODEL_SHA,
    ProviderPair,
    summarize_provider_agreement,
)
from football_forecast.evaluation.m4_private_prospective import (
    UNIFORM_1X2_BASELINE,
    ShadowVersion,
)
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)
from football_forecast.research.m4_future_rpl_identity import DIRECTED

NOW = datetime(2026, 12, 4, 9, tzinfo=UTC)
CAPTURE = datetime(2026, 11, 12, 12, tzinfo=UTC)


def _cohort():
    versions, pairs = [], []
    for i, (slot, (home, away)) in enumerate(DIRECTED.items()):
        kickoff = datetime.fromisoformat(slot.replace("Z", "+00:00"))
        key = "rpl-2026-27-r15-" + kickoff.strftime("%Y%m%d-%H%M")
        forecast = i < 6
        versions.append(ShadowVersion(
            fixture_key=key, revision=1, kickoff_at=kickoff,
            observed_at=CAPTURE, committed_at=CAPTURE + timedelta(minutes=1),
            model_sha256=FROZEN_MODEL_SHA, input_sha256="b" * 64,
            kind="FORECAST" if forecast else "ABSTAIN",
            probs=(.5, .3, .2) if forecast else None,
            prior=UNIFORM_1X2_BASELINE if forecast else None,
            abstention_reason=None if forecast else "INPUT_UNVERIFIED",
        ))
        fixture = FrozenFixtureIdentity(key, f"synthetic:{i}", kickoff, home, away)
        primary = ProviderResultClaim(
            issuer="openfoot", source_fixture_ref=fixture.source_match_id,
            fixture_key=key, kickoff_at=kickoff, home_club_key=home, away_club_key=away,
            observed_at=NOW - timedelta(seconds=2), source_response_sha256="c" * 64,
            status="score_displayed_unverified", result_kind="unknown",
            home_goals=2, away_goals=1,
        )
        other = replace(
            primary, issuer="matchtv", source_fixture_ref="matchtv:" + MATCHTV_MATCH_IDS[key],
            observed_at=NOW - timedelta(seconds=1), source_response_sha256="d" * 64,
        )
        pairs.append(ProviderPair(fixture, primary, other, NOW))
    return tuple(versions), tuple(pairs)


def test_unknown_played_agreement_is_preliminary_not_settlement():
    versions, pairs = _cohort()
    s = summarize_provider_agreement(versions, pairs, (), NOW)
    assert (s.tracked_fixtures, s.forecasts, s.abstentions, s.preliminary_scored) == (8, 6, 2, 6)
    assert s.forecast_coverage == .75 and s.evaluated_forecast_fraction == 1
    assert s.mean_log_loss == pytest.approx(-log(.5))
    assert s.mean_brier == pytest.approx(.38)
    assert s.mean_rps == pytest.approx(.29)
    assert s.prior_log_loss == pytest.approx(log(3))
    for flag in (
        "played_final_attested", "kdk_clearance_attested", "provider_receipts_authenticated",
        "settlement_authorized", "model_approved", "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(s, flag) is False


def test_known_adverse_missing_and_disagreeing_pairs_stay_in_denominator():
    versions, pairs = _cohort()
    changed = replace(pairs[1], corroboration=replace(pairs[1].corroboration, home_goals=0))
    s = summarize_provider_agreement(
        versions, (pairs[0], changed, *pairs[3:]), (versions[0].fixture_key,), NOW,
    )
    assert s.preliminary_scored == 3
    assert s.excluded_forecasts == 3
    assert s.evaluated_forecast_fraction == .5


@pytest.mark.parametrize("changes", [
    {"status": "awarded", "result_kind": "technical"},
    {"home_club_key": "wrong"},
    {"observed_at": NOW - timedelta(minutes=6)},
    {"source_response_sha256": "d" * 64},
])
def test_bad_pair_does_not_contribute(changes):
    versions, pairs = _cohort()
    first = replace(pairs[0], primary=replace(pairs[0].primary, **changes))
    s = summarize_provider_agreement(versions, (first, *pairs[1:]), (), NOW)
    assert s.preliminary_scored == 5


def test_empty_evidence_is_not_skill():
    versions, _ = _cohort()
    s = summarize_provider_agreement(versions, (), (), NOW)
    assert s.preliminary_scored == 0
    assert s.excluded_forecasts == 6
    assert s.mean_log_loss is None and s.prior_log_loss is None


def test_wrong_model_duplicate_pair_and_wrong_cohort_refused():
    versions, pairs = _cohort()
    with pytest.raises(DataError):
        summarize_provider_agreement((replace(versions[0], model_sha256="e" * 64),
                                      *versions[1:]), pairs, (), NOW)
    with pytest.raises(DataError):
        summarize_provider_agreement(versions, (pairs[0], pairs[0]), (), NOW)
    with pytest.raises(DataError):
        summarize_provider_agreement(versions[:-1], pairs, (), NOW)

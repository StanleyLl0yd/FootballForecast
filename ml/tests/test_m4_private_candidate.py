"""M4 model lock: reproducible *synthetic* 1673-row training and refusal."""
from dataclasses import replace
from hashlib import sha256
from json import dumps, loads
from math import isfinite

import pytest
from test_rpl_development_folds import synthetic_corpus

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_cold_start_prospective import prospective_pair
from football_forecast.research.m4_private_candidate import (
    MODEL_VERSION,
    SourceSnapshot,
    fit_private_shadow_candidate,
    private_candidate_distribution,
    private_cold_start_distribution,
)
from football_forecast.research.rpl_temporal_features import DEVELOPMENT_SEASONS


def _snapshot_manifest() -> tuple[SourceSnapshot, ...]:
    return tuple(
        SourceSnapshot(
            s,
            sha256(("source-" + s).encode()).hexdigest(),
            sha256(("rows-" + s).encode()).hexdigest(),
        )
        for s in DEVELOPMENT_SEASONS
    )


def _synthetic_eligible():
    # Fictional topology matching reviewed historical 26 distinct club IDs,
    # 16 per season, adjacent overlap 14/14/14/13/14/13.
    original = synthetic_corpus()
    aliases = list(range(16))
    updates = {
        1: {14: 16, 15: 17},
        2: {12: 18, 13: 19},
        3: {10: 20, 11: 21},
        4: {8: 22, 9: 23, 11: 24},
        5: {6: 25, 7: 14},
        6: {4: 13, 5: 15, 10: 21},
    }
    exclusions = (0, 4, 2, 0, 1, 0, 0)
    result = []
    for i, season in enumerate(DEVELOPMENT_SEASONS):
        for index, club in updates.get(i, {}).items():
            aliases[index] = club
        year = [row for row in original if row.season == season]
        assert len(year) == 240
        for row in year[exclusions[i]:]:
            h = int(row.home_team_id.removeprefix("club_"))
            a = int(row.away_team_id.removeprefix("club_"))
            result.append(replace(
                row,
                home_team_id=f"club_{aliases[h]}",
                away_team_id=f"club_{aliases[a]}",
            ))
    assert len(result) == 1673
    assert len(set([team for r in result for team in
                    (r.home_team_id, r.away_team_id)])) == 26
    return tuple(result)


@pytest.fixture(scope="module")
def corpus():
    return _synthetic_eligible()


@pytest.fixture(scope="module")
def model(corpus):
    return fit_private_shadow_candidate(corpus, _snapshot_manifest())


def test_frozen_model_matches_m3_parameters_and_no_holdout(model):
    assert MODEL_VERSION == "m4-team-poisson-shrink12-shadow-v1"
    assert model.eligible_matches == 1673
    assert model.distinct_clubs == 26
    assert model.classification == "NON_STRICT_RETROSPECTIVE"
    assert model.state == "SHADOW_CANDIDATE_UNAPPROVED"
    assert model.production_approved is False
    assert model.public_forecasts_authorized is False
    assert model.holdout_2025_26_read is False
    assert sha256(model.artifact_bytes).hexdigest() == model.artifact_sha256
    assert len(model.artifact_bytes) < 32768
    assert len(model.source_manifest_sha256) == 64


def test_private_distribution_is_normalized_without_unseen_identity(model):
    outcome = private_candidate_distribution(model, "club_0", "club_1")
    outcome.validate()
    assert sum((outcome.home_win, outcome.draw, outcome.away_win)) == pytest.approx(1)
    assert all(isfinite(x) and x > 0 for x in (
        outcome.expected_home, outcome.expected_away,
    ))
    with pytest.raises(DataError, match="ABSTAIN"):
        private_candidate_distribution(model, "unreviewed", "club_1")
    with pytest.raises(DataError, match="ABSTAIN"):
        private_candidate_distribution(model, "club_0", "club_0")


def test_input_permutation_is_stable(corpus, model):
    rev = fit_private_shadow_candidate(tuple(reversed(corpus)), _snapshot_manifest())
    assert rev == model


def test_historical_played_score_change_changes_artifact(corpus, model):
    first = corpus[10]
    altered = (corpus[:10] + (replace(first, home_goals=19),) + corpus[11:])
    other = fit_private_shadow_candidate(altered, _snapshot_manifest())
    assert other.artifact_sha256 != model.artifact_sha256
    assert other.eligible_rows_sha256 != model.eligible_rows_sha256


@pytest.mark.parametrize("changes", [
    {"season": "2025/26"}, {"status": "awarded"},
    {"result_kind": "awarded"}, {"result_kind": "unverified"},
    {"home_goals": -1}, {"away_goals": 21},
    {"home_team_id": "club_999"},
])
def test_refuses_invalid_heldout_unplayed_and_unknown_teams(corpus, changes):
    modified = (replace(corpus[0], **changes), *corpus[1:])
    with pytest.raises(DataError):
        fit_private_shadow_candidate(modified, _snapshot_manifest())


def test_incomplete_duplicates_and_wrong_container_fail(corpus):
    for bad in (corpus[:-1], corpus[:-2] + corpus[:2], list(corpus)):
        with pytest.raises(DataError):
            fit_private_shadow_candidate(bad, _snapshot_manifest())


def test_manifest_rejects_reordered_bad_and_identical_hashes(corpus):
    manifest = _snapshot_manifest()
    for bad in (
        tuple(reversed(manifest)),
        (replace(manifest[0], source_sha256="bad"), *manifest[1:]),
        (replace(manifest[0], normalized_sha256=manifest[0].source_sha256),
         *manifest[1:]),
    ):
        with pytest.raises(DataError):
            fit_private_shadow_candidate(corpus, bad)


def test_source_digest_change_changes_locked_artifact(corpus, model):
    manifest = _snapshot_manifest()
    altered = (replace(manifest[0], source_sha256="f" * 64), *manifest[1:])
    assert (fit_private_shadow_candidate(corpus, altered).artifact_sha256
            != model.artifact_sha256)


def test_no_output_can_be_claimed_public_or_authenticated_as_of(model):
    assert b'"productionApproved":false' in model.artifact_bytes
    assert b'"publicForecastsAuthorized":false' in model.artifact_bytes
    assert b'"holdout2025_26Read":false' in model.artifact_bytes
    assert b'"classification":"NON_STRICT_RETROSPECTIVE"' in model.artifact_bytes


def test_cold_start_uses_neutral_unseen_venue_and_keeps_known_opponent(model):
    data = loads(model.artifact_bytes)
    teams = {row[0]: row[1:] for row in data["teams"]}
    home = teams["club_0"]
    away = teams["club_1"]
    mu_h, mu_a = data["leagueHome"], data["leagueAway"]
    pseudo = data["teamPseudoMatches"]

    def bound(rate):
        return max(data["minRate"], min(data["maxRate"], rate))

    unknown_home = private_cold_start_distribution(
        model, "new_home", "club_1", verified_unseen_ids=frozenset({"new_home"}),
    )
    unknown_away = private_cold_start_distribution(
        model, "club_0", "new_away", verified_unseen_ids=frozenset({"new_away"}),
    )
    assert unknown_home.expected_home == pytest.approx(
        bound((away[5] + pseudo * mu_h) / (away[1] + pseudo)),
    )
    assert unknown_home.expected_away == pytest.approx(
        bound((away[4] + pseudo * mu_a) / (away[1] + pseudo)),
    )
    assert unknown_away.expected_home == pytest.approx(
        bound((home[2] + pseudo * mu_h) / (home[0] + pseudo)),
    )
    assert unknown_away.expected_away == pytest.approx(
        bound((home[3] + pseudo * mu_a) / (home[0] + pseudo)),
    )
    both = private_cold_start_distribution(
        model, "new_home", "new_away",
        verified_unseen_ids=frozenset({"new_home", "new_away"}),
    )
    assert both.expected_home == pytest.approx(bound(mu_h))
    assert both.expected_away == pytest.approx(bound(mu_a))
    for outcome in (unknown_home, unknown_away, both):
        outcome.validate()
        assert outcome.home_win + outcome.draw + outcome.away_win == pytest.approx(1)


@pytest.mark.parametrize(("home", "away", "verified"), [
    ("club_0", "club_1", frozenset()),
    ("new_home", "club_1", frozenset()),
    ("new_home", "club_1", frozenset({"new_home", "club_1"})),
    ("new_home", "new_away", frozenset({"new_home"})),
    ("new_home", "new_home", frozenset({"new_home"})),
    ("", "club_1", frozenset({""})),
    ("new_home", "club_1", {"new_home"}),
])
def test_cold_start_refuses_unverified_or_ambiguous_identity(model, home, away, verified):
    with pytest.raises(DataError, match="cold-start"):
        private_cold_start_distribution(model, home, away, verified_unseen_ids=verified)


def test_cold_start_does_not_change_frozen_candidate_or_bypass_artifact_gate(model):
    before = private_candidate_distribution(model, "club_0", "club_1")
    private_cold_start_distribution(
        model, "club_0", "new_away", verified_unseen_ids=frozenset({"new_away"}),
    )
    assert private_candidate_distribution(model, "club_0", "club_1") == before
    assert sha256(model.artifact_bytes).hexdigest() == model.artifact_sha256
    with pytest.raises(DataError, match="ABSTAIN"):
        private_candidate_distribution(model, "club_0", "new_away")
    with pytest.raises(DataError, match="artifact digest"):
        private_cold_start_distribution(
            replace(model, artifact_sha256="0" * 64), "club_0", "new_away",
            verified_unseen_ids=frozenset({"new_away"}),
        )


def test_prospective_pair_requires_verified_unchanged_original_identity(model):
    pair = prospective_pair(
        model, {"zenit": "club_0", "akron": "new_club"}, "zenit", "akron",
        original_provider_ids=("club_0", "new_club"),
        original_reason="UNKNOWN_MODEL_CLUB_ID",
    )
    assert pair is not None
    assert pair.unseen_ids == frozenset({"new_club"})
    assert pair.model_keys == ("club_0", "new_club")
    assert pair.challenger == private_cold_start_distribution(
        model, "club_0", "new_club", verified_unseen_ids=frozenset({"new_club"}),
    )
    data = loads(model.artifact_bytes)
    assert pair.league.expected_home == pytest.approx(data["leagueHome"])
    assert pair.league.expected_away == pytest.approx(data["leagueAway"])
    pair.league.validate()


@pytest.mark.parametrize(("ids", "original", "reason"), [
    ({"zenit": "club_0"}, ("club_0", "new_club"), "UNKNOWN_MODEL_CLUB_ID"),
    ({"zenit": "club_0", "akron": "club_0"}, ("club_0", "club_0"), "UNKNOWN_MODEL_CLUB_ID"),
    ({"zenit": "club_0", "akron": "new_club"}, ("club_0", "old_club"), "UNKNOWN_MODEL_CLUB_ID"),
    ({"zenit": "club_0", "akron": "new_club"},
     ("club_0", "new_club"), "UNKNOWN_OR_AMBIGUOUS_CLUB_ID"),
    ({"zenit": "club_0", "akron": "club_1"}, ("club_0", "club_1"), "UNKNOWN_MODEL_CLUB_ID"),
    ({"zenit": "club_0", "akron": "bad id"}, ("club_0", "bad id"), "UNKNOWN_MODEL_CLUB_ID"),
])
def test_prospective_pair_refuses_unqualified_anchors(model, ids, original, reason):
    assert prospective_pair(
        model, ids, "zenit", "akron",
        original_provider_ids=original, original_reason=reason,
    ) is None


def test_prospective_pair_uses_reviewed_alias_and_never_treats_collision_as_unseen(model):
    # Synthetic artifact with the reviewed historical spelling in its model keys.
    data = loads(model.artifact_bytes)
    for row in data["teams"]:
        if row[0] == "club_0":
            row[0] = "team_dinamo_moscow_test"
    artifact = dumps(data, sort_keys=True, separators=(",", ":")).encode()
    synthetic = replace(
        model, artifact_bytes=artifact, artifact_sha256=sha256(artifact).hexdigest(),
    )
    ids = {"dynamo_moscow": "team_dynamo_moscow_test", "akron": "new_club"}
    pair = prospective_pair(
        synthetic, ids, "dynamo_moscow", "akron",
        original_provider_ids=(ids["dynamo_moscow"], ids["akron"]),
        original_reason="UNKNOWN_MODEL_CLUB_ID",
    )
    assert pair is not None
    assert pair.model_keys == ("team_dinamo_moscow_test", "new_club")
    assert pair.unseen_ids == frozenset({"new_club"})
    # The historical ID assigned to another current club blocks the alias.
    ids["zenit"] = "team_dinamo_moscow_test"
    assert prospective_pair(
        synthetic, ids, "dynamo_moscow", "akron",
        original_provider_ids=(ids["dynamo_moscow"], ids["akron"]),
        original_reason="UNKNOWN_MODEL_CLUB_ID",
    ) is None

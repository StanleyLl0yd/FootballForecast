"""Synthetic-only A6 parsing and identity refusal; no HTTP/DB/live scores."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from hashlib import sha256
from json import dumps, loads

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_manual_ledger_prepare import prepare_manual_ledger_record
from football_forecast.evaluation.m4_manual_result_review import make_manual_review_template
from football_forecast.evaluation.m4_postmatch_sources import (
    MATCHTV_MATCH_IDS,
    A5PostmatchAnchor,
    OpenFootObservationRefused,
    parse_matchtv_result_candidate,
    parse_openfoot_result_candidate,
    parse_openfoot_score_observation,
    parse_openfoot_team_score_observation,
)
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    compare_provisional_played_claims,
)
from football_forecast.evaluation.m4_result_oidc import (
    CORROBORATION_AUDIENCE,
    PRIMARY_AUDIENCE,
)
from football_forecast.research.m4_future_rpl_identity import DIRECTED
from football_forecast.research.m4_future_rpl_independent import (
    MATCHTV_DAYS,
    MATCHTV_NAMES,
)
from football_forecast.research.m4_github_time_attestation import (
    ACTOR,
    ACTOR_ID,
    ENVIRONMENT,
    ISSUER,
    POSTMATCH_WORKFLOW,
    REPO,
    REPO_ID,
)

KICKOFF = datetime(2026, 11, 21, 14, 30, tzinfo=UTC)
OBSERVED = datetime(2026, 11, 23, 8, 0, tzinfo=UTC)


def _anchor(*, fixture_changes=None, **changes):
    fixture = FrozenFixtureIdentity(
        fixture_key="rpl-" + "2026-27-r15-20261121-1430",
        source_match_id="match:synthetic.rubin-zenit",
        kickoff_at=KICKOFF,
        home_club_key="rubin",
        away_club_key="zenit",
    )
    return replace(A5PostmatchAnchor(
        fixture=replace(fixture, **(fixture_changes or {})),
        home_provider_id="provider:rubin",
        away_provider_id="provider:zenit",
    ), **changes)


def _openfoot_row():
    return {
        "id": "match:synthetic.rubin-zenit",
        "competitionId": "comp_premier_league_rus",
        "season": "2026/27",
        "kickoffAt": "2026-11-21T14:30:00Z",
        "status": "finished",
        "resultKind": "played",
        "score": {"home": 3, "away": 1},
        "homeTeam": {"id": "provider:rubin", "name": "Рубин Казань"},
        "awayTeam": {"id": "provider:zenit", "name": "Зенит Санкт-Петербург"},
    }


def _openfoot_blob(row=None, *, authenticated=True, count=1):
    return dumps({
        "data": [row if row is not None else _openfoot_row()],
        "meta": {"count": count, "access": {"authenticated": authenticated}},
    }, ensure_ascii=False, separators=(",", ":")).encode()


def _matchtv_blob():
    known = {
        "2026-11-20T16:30:00Z": (3, 0),
        "2026-11-21T10:00:00Z": (0, 2),
        "2026-11-21T12:15:00Z": (0, 2),
        "2026-11-21T14:30:00Z": (3, 1),
        "2026-11-21T16:45:00Z": (1, 2),
        "2026-11-22T11:00:00Z": (1, 1),
        "2026-11-22T13:30:00Z": (1, 1),
        "2026-11-22T16:00:00Z": (0, 1),
    }
    rows = ["<h3>Тур 15</h3>"]
    for marker, day in MATCHTV_DAYS:
        rows.append("<h4>" + marker + "</h4>")
        for kickoff, (home, away) in DIRECTED.items():
            if not kickoff.startswith(day):
                continue
            h, a = known[kickoff]
            rows.append(
                "<a>" + MATCHTV_NAMES[home] + " " + str(h) + " " +
                MATCHTV_NAMES[away] + " " + str(a) + "</a>"
            )
    return ("<html><body>" + "".join(rows) + "<h3>Тур 16</h3>" +
            "x" * 2048 + "</body></html>").encode()


def _parsed():
    a = _anchor()
    openfoot = _openfoot_blob()
    matchtv = _matchtv_blob()
    return (
        parse_openfoot_result_candidate(openfoot, a, OBSERVED),
        parse_matchtv_result_candidate(matchtv, a, OBSERVED),
    )


def test_two_synthetic_score_claims_never_prove_independent_played_final():
    source, independent = _parsed()
    assert source.source_fixture_ref == _anchor().fixture.source_match_id
    assert independent.source_fixture_ref == "matchtv:552665047"
    assert (source.home_goals, source.away_goals) == (3, 1)
    assert (independent.home_goals, independent.away_goals) == (3, 1)
    assert source.source_response_sha256 == sha256(_openfoot_blob()).hexdigest()
    assert independent.source_response_sha256 == sha256(_matchtv_blob()).hexdigest()
    assert source.status == "finished"
    assert source.result_kind == "played"
    assert independent.status == "score_displayed_unverified"
    assert independent.result_kind == "unknown"
    # Identical scores are NEVER grounds to fabricate MatchTV played-final.
    with pytest.raises(DataError):
        compare_provisional_played_claims(
            _anchor().fixture, source, independent, OBSERVED,
        )

@pytest.mark.parametrize("change", [
    {"id": "other-fixture"},
    {"competitionId": "other"},
    {"season": "2025/26"},
    {"kickoffAt": "2026-11-21T14:45:00Z"},
    {"status": "live"},
    {"status": "postponed"},
    {"status": "awarded"},
    {"resultKind": "technical"},
    {"resultKind": None},
    {"awarded": True},
    {"technical": True},
    {"walkover": True},
    {"abandoned": True},
    {"score": None},
    {"score": {"home": 3, "away": 1, "penalties": "5:4"}},
    {"score": {"home": True, "away": 1}},
    {"score": {"home": 21, "away": 1}},
    {"score": {"home": -1, "away": 1}},
    {"homeTeam": {"id": "provider:rubin", "name": "Зенит"}},
    {"homeTeam": {"id": "wrong-team", "name": "Рубин"}},
    {"awayTeam": {"id": "wrong-team", "name": "Зенит"}},
])
def test_openfoot_rejects_all_unverified_technical_or_wrong_id_forms(change):
    with pytest.raises(DataError):
        parse_openfoot_result_candidate(
            _openfoot_blob(_openfoot_row() | change), _anchor(), OBSERVED,
        )


@pytest.mark.parametrize("override", [
    {"authenticated": False},
    {"count": 2},
])
def test_openfoot_envelope_must_be_one_authenticated_exact_match(override):
    with pytest.raises(DataError):
        parse_openfoot_result_candidate(
            _openfoot_blob(**override), _anchor(), OBSERVED,
        )


@pytest.mark.parametrize("before,after", [
    ("Рубин 3 Зенит 1", "Зенит 1 Рубин 3"),
    ("Рубин 3 Зенит 1", "Рубин Зенит 17:30"),
    ("Рубин 3 Зенит 1", "Рубин 30 Зенит 1"),
    ("Рубин 3 Зенит 1", "Рубин 3 Зенит 1 Рубин 3 Зенит 1"),
    ("Рубин 3 Зенит 1", "Рубин 3 Зенит 0 Рубин 3 Зенит 1"),
    ("Рубин 3 Зенит 1", "Рубин 3 Ахмат 1"),
    ("Тур 15", "Тур 14"),
    ("21 ноября суббота", "20 ноября пятница"),
    ("21 ноября суббота", "21 ноября суббота техническая победа"),
])
def test_matchtv_calendar_rejects_wrong_round_status_direction_or_goals(
    before, after,
):
    html = _matchtv_blob().decode()
    assert before in html
    with pytest.raises(DataError):
        parse_matchtv_result_candidate(
            html.replace(before, after).encode(), _anchor(), OBSERVED,
        )


def test_matchtv_cannot_use_old_or_hidden_scheduled_kickoff_as_final_score():
    html = _matchtv_blob().decode()
    html = html.replace("Рубин 3 Зенит 1", "Рубин Зенит 17:30")
    # A hidden script showing a fabricated played result is not evidence.
    html = html.replace(
        "</body>", "<script>Рубин 3 Зенит 1</script></body>",
    )
    with pytest.raises(DataError):
        parse_matchtv_result_candidate(html.encode(), _anchor(), OBSERVED)


@pytest.mark.parametrize("body", [
    "<html><h1>Рубин - Зенит</h1><div>Завершён 3:1</div></html>".encode(),
    b"x" * 8_000_001,
    b"\xff" * 1024,
])
def test_matchtv_calendar_rejects_invalid_or_bounded_html(body):
    with pytest.raises(DataError):
        parse_matchtv_result_candidate(body, _anchor(), OBSERVED)


@pytest.mark.parametrize("fixture_changes", [
    {"source_match_id": "other-match"},
    {"fixture_key": "rpl-another"},
    {"season": "2025/26"},
    {"competition": "CUP"},
    {"kickoff_at": datetime(2026, 11, 21, 15, tzinfo=UTC)},
    {"home_club_key": "zenit"},
    {"away_club_key": "rubin"},
])
def test_openfoot_a5_identity_anchor_tampering_is_denied(fixture_changes):
    with pytest.raises(DataError):
        parse_openfoot_result_candidate(
            _openfoot_blob(), _anchor(fixture_changes=fixture_changes), OBSERVED,
        )


def test_untrusted_local_clock_and_early_postgame_denied():
    for observed in (
        KICKOFF + timedelta(minutes=30),
        OBSERVED.replace(tzinfo=None),
        OBSERVED.astimezone(timezone(timedelta(hours=3))),
    ):
        with pytest.raises(DataError):
            parse_openfoot_result_candidate(_openfoot_blob(), _anchor(), observed)


def test_eight_fixed_independent_ids_have_no_cross_fixture_reuse():
    assert len(MATCHTV_MATCH_IDS) == 8
    assert len(set(MATCHTV_MATCH_IDS.values())) == 8


def test_no_network_database_or_public_prediction_side_effects():
    from pathlib import Path

    path = (Path(__file__).resolve().parents[1] /
            "src/football_forecast/evaluation/m4_postmatch_sources.py")
    source = path.read_text()
    for forbidden in ("psycopg.connect", "urllib.request", "requests.get",
                      "public.ff_forecasts", "openfootapi.com/v1", "season=2025/26"):
        assert forbidden not in source


def test_independent_score_disagreement_is_denied_before_candidate_settlement():
    a = parse_openfoot_result_candidate(_openfoot_blob(), _anchor(), OBSERVED)
    b = parse_matchtv_result_candidate(
        _matchtv_blob().replace("Рубин 3 Зенит 1".encode(), "Рубин 3 Зенит 0".encode()),
        _anchor(), OBSERVED,
    )
    with pytest.raises(DataError):
        compare_provisional_played_claims(_anchor().fixture, a, b, OBSERVED)



def test_matchtv_calendar_score_stays_unverified_even_when_both_scores_agree():
    matchtv = parse_matchtv_result_candidate(_matchtv_blob(), _anchor(), OBSERVED)
    assert matchtv.status != "finished"
    assert matchtv.result_kind != "played"
    assert matchtv.home_goals == 3 and matchtv.away_goals == 1


def test_openfoot_missing_played_metadata_is_only_an_unverified_score():
    row = _openfoot_row()
    del row["resultKind"]
    body = _openfoot_blob(row)
    observation = parse_openfoot_score_observation(body, _anchor(), OBSERVED)
    assert observation.source_response_sha256 == sha256(body).hexdigest()
    assert observation.status == "score_displayed_unverified"
    assert observation.result_kind == "unknown"
    assert (observation.home_goals, observation.away_goals) == (3, 1)
    with pytest.raises(DataError):
        parse_openfoot_result_candidate(body, _anchor(), OBSERVED)


def test_openfoot_score_observation_rejects_administrative_award():
    body = _openfoot_blob(_openfoot_row() | {
        "resultKind": "awarded", "awarded": True,
    })
    with pytest.raises(DataError):
        parse_openfoot_score_observation(body, _anchor(), OBSERVED)


def _ledger_preparation_case(*, signed_changes=None, route=None, disagree=False):
    """Local ephemeral synthetic signer only; never a real GitHub receipt."""
    now = datetime.now(UTC).replace(microsecond=0)
    anchor = _anchor()
    primary_row = _openfoot_row()
    if route is not None:
        slot, names, score = {
            "clubs": ("2026-11-21T10:00:00Z", ("Оренбург", "Балтика"), (0, 2)),
            "protocol": ("2026-11-22T13:30:00Z", ("Динамо Мх", "Спартак"), (1, 1)),
        }[route]
        kickoff = datetime.fromisoformat(slot.replace("Z", "+00:00"))
        home, away = DIRECTED[slot]
        fixture = FrozenFixtureIdentity(
            "rpl-2026-27-r15-" + kickoff.strftime("%Y%m%d-%H%M"),
            "synthetic:ledger." + route, kickoff, home, away,
        )
        anchor = A5PostmatchAnchor(fixture, "provider:" + home, "provider:" + away)
        primary_row = primary_row | {
            "id": fixture.source_match_id, "kickoffAt": slot,
            "homeTeam": {"id": anchor.home_provider_id, "name": names[0]},
            "awayTeam": {"id": anchor.away_provider_id, "name": names[1]},
            "score": {"home": score[0], "away": score[1]},
        }
    if disagree:
        primary_row["score"] = {"home": 9, "away": 9}
    body1, body2 = _openfoot_blob(primary_row), _matchtv_blob()
    template = make_manual_review_template()
    row = next(r for r in template["reviews"]
               if r["fixtureKey"] == anchor.fixture.fixture_key)
    if route is None:
        row["witnesses"] = []
        row["discipline"] = None
    else:
        def clock(value):
            return value.strftime("%Y-%m-%dT%H:%M:%SZ")

        # Synthetic goal sequence only, consistent with the synthetic calendar.
        credited = [row["homeClub"]] * score[0] + [row["awayClub"]] * score[1]
        running = [0, 0]
        goals = []
        for club in credited:
            running[int(club == row["awayClub"])] += 1
            goals.append([club, *running])
        row["publisherProvenance"] = "REVIEWED_INDEPENDENT"
        for witness in row["witnesses"]:
            witness.update({
                "reviewedAt": clock(now - timedelta(minutes=2)),
                "status": "PLAYED_FULL_TIME", "score": list(score),
                "events": ["KICKOFF", "HALF_TIME", "SECOND_HALF", "FULL_TIME"],
                "goals": goals,
            })
        discipline = row["discipline"]
        through = clock(now - timedelta(minutes=1))
        discipline.update({
            "scopeThrough": through, "reviewedAt": through,
            "coverage": "COMPLETE_AS_OF_REVIEW",
        })
        for document in discipline["documents"]:
            document["disposition"] = (
                "HEARING_ANNOUNCED" if document["kind"] == "AGENDA" else "SANCTIONS_ONLY"
            )
    template["reviews"] = [row]
    template["reviewerConfirmed"] = True
    env = {
        "GITHUB_REPOSITORY": REPO, "GITHUB_REF": "refs/heads/main",
        "GITHUB_ACTOR": ACTOR, "GITHUB_ACTOR_ID": ACTOR_ID,
        "GITHUB_TRIGGERING_ACTOR": ACTOR, "GITHUB_EVENT_NAME": "issue_comment",
        "GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "45123456789",
        "GITHUB_RUN_ATTEMPT": "1",
    }
    signer = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = loads(RSAAlgorithm.to_jwk(signer.public_key()))
    jwk.update({"kid": "synthetic-ledger-preparation", "alg": "RS256", "use": "sig"})

    def token(audience):
        issued = int(now.timestamp())
        claims = {
            "iss": ISSUER, "aud": audience, "iat": issued, "nbf": issued,
            "exp": issued + 300, "jti": "synthetic-ledger-" + audience[-24:],
            "sub": f"repo:{REPO}:environment:{ENVIRONMENT}",
            "repository": REPO, "repository_id": REPO_ID,
            "actor": ACTOR, "actor_id": ACTOR_ID, "ref": "refs/heads/main",
            "sha": env["GITHUB_SHA"], "run_id": env["GITHUB_RUN_ID"],
            "run_attempt": env["GITHUB_RUN_ATTEMPT"], "environment": ENVIRONMENT,
            "workflow_ref": POSTMATCH_WORKFLOW, "event_name": "issue_comment",
        }
        claims.update(signed_changes or {})
        return jwt.encode(claims, signer, algorithm="RS256", headers={"kid": jwk["kid"]})

    return {
        "anchor": anchor, "manual_batch": dumps(template),
        "primary_body": body1, "corroboration_body": body2,
        "primary_observed_at": now - timedelta(seconds=3),
        "corroboration_observed_at": now - timedelta(seconds=2),
        "primary_token": token(PRIMARY_AUDIENCE + sha256(body1).hexdigest()),
        "corroboration_token": token(CORROBORATION_AUDIENCE + sha256(body2).hexdigest()),
        "trusted_github_jwks": (jwk,), "github_env": env,
        "verified_at": now + timedelta(seconds=1),
    }


def test_ledger_preparation_binds_parsed_bytes_receipts_and_manual_manifest():
    args = _ledger_preparation_case()
    record = prepare_manual_ledger_record(**args)
    assert record.import_actor == ACTOR
    assert record.import_actor_id == int(ACTOR_ID)
    assert record.github_run_id == 45123456789
    assert record.github_run_attempt == 1
    assert record.manual.classification == "PRIVATE_MANUAL_WITNESS_INCOMPLETE"
    assert record.manual.manifest_sha256 == sha256(record.manual.manifest_bytes).hexdigest()
    manifest = loads(record.manual.manifest_bytes)
    assert manifest["manualFacts"]["witnesses"] == []
    for index, provider in enumerate((record.primary, record.corroboration)):
        slot = ("primary", "corroboration")[index]
        assert provider.claim.source_response_sha256 == sha256(args[slot + "_body"]).hexdigest()
        assert provider.source_token_sha256 == sha256(args[slot + "_token"].encode()).hexdigest()
        assert (manifest["providerClaims"][index]["bodySha256"] ==
                provider.claim.source_response_sha256)
        assert provider.source_oidc_jwt not in repr(provider)
        assert provider.source_oidc_jwt not in repr(record)
    assert record.manual.github_digest_time_attested is False
    assert record.manual.settlement_authorized is False
    assert record.manual.scoring_authorized is False
    assert record.manual.publication_authorized is False


@pytest.mark.parametrize("change", [
    {"actor_id": "0"}, {"actor": "other"}, {"run_attempt": "2"},
    {"run_id": "1"}, {"sha": "b" * 40}, {"environment": "other"},
])
def test_ledger_preparation_refuses_wrong_signed_owner_or_run(change):
    with pytest.raises(DataError):
        prepare_manual_ledger_record(**_ledger_preparation_case(signed_changes=change))


@pytest.mark.parametrize("change", [
    {"GITHUB_ACTOR_ID": "0"}, {"GITHUB_TRIGGERING_ACTOR": "other"},
    {"GITHUB_RUN_ID": "0"}, {"GITHUB_RUN_ATTEMPT": "2147483648"},
])
def test_ledger_preparation_refuses_wrong_local_owner_or_id_range(change):
    args = _ledger_preparation_case()
    args["github_env"] = args["github_env"] | change
    with pytest.raises(DataError):
        prepare_manual_ledger_record(**args)


def test_ledger_preparation_refuses_changed_provider_body_or_manual_input():
    args = _ledger_preparation_case()
    with pytest.raises(DataError):
        prepare_manual_ledger_record(**(args | {"primary_body": args["primary_body"] + b" "}))
    batch = loads(args["manual_batch"])
    batch["reviewerConfirmed"] = False
    with pytest.raises(DataError):
        prepare_manual_ledger_record(**(args | {"manual_batch": dumps(batch)}))


@pytest.mark.parametrize("route,witness_count", [("clubs", 2), ("protocol", 1)])
def test_ledger_preparation_complete_routes_remain_unattested(route, witness_count):
    args = _ledger_preparation_case(route=route)
    record = prepare_manual_ledger_record(**args)
    assert record.manual.classification == "PRIVATE_MANUAL_RESULT_REVIEW_CANDIDATE"
    manifest = loads(record.manual.manifest_bytes)
    assert len(manifest["manualFacts"]["witnesses"]) == witness_count
    assert record.manual.manifest_bytes == dumps(
        manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")
    assert record.manual.manifest_sha256 == sha256(record.manual.manifest_bytes).hexdigest()
    for flag in (
        "publisher_authenticated", "github_digest_time_attested",
        "played_final_attested", "kdk_clearance_attested", "settlement_authorized",
        "scoring_authorized", "model_approved", "publication_authorized",
        "holdout_2025_26_read",
    ):
        assert getattr(record.manual, flag) is False


def test_ledger_preparation_rejects_even_correctly_signed_disagreeing_providers():
    with pytest.raises(DataError):
        prepare_manual_ledger_record(**_ledger_preparation_case(disagree=True))


def test_ledger_preparation_keeps_contradictory_manual_facts_as_exclusion():
    args = _ledger_preparation_case(route="clubs")
    batch = loads(args["manual_batch"])
    batch["reviews"][0]["witnesses"][0]["score"] = [1, 2]
    record = prepare_manual_ledger_record(**(args | {"manual_batch": dumps(batch)}))
    assert record.manual.classification == "PRIVATE_MANUAL_WITNESS_CONTRADICTORY"
    assert record.manual.settlement_authorized is False


def test_ledger_preparation_refuses_unpinned_manual_locator():
    args = _ledger_preparation_case(route="protocol")
    batch = loads(args["manual_batch"])
    batch["reviews"][0]["witnesses"][0]["locator"] = "https://synthetic.invalid/other"
    with pytest.raises(DataError):
        prepare_manual_ledger_record(**(args | {"manual_batch": dumps(batch)}))

def _team_blob(*rows, **meta_changes):
    return dumps({
        "data": list(rows),
        "meta": {"count": len(rows),
                 "access": {"authenticated": True, "plan": "starter"}} | meta_changes,
    }).encode()


def test_team_route_selects_exact_anchor_from_bounded_season_response():
    row = _openfoot_row()
    other = row | {"id": "synthetic-other", "kickoffAt": "2027-03-21T16:45:00Z",
                   "status": "postponed", "score": None}
    body = _team_blob(other, row)
    claim = parse_openfoot_team_score_observation(body, _anchor(), OBSERVED)
    assert claim.source_fixture_ref == row["id"]
    assert claim.source_response_sha256 == sha256(body).hexdigest()
    assert (claim.home_goals, claim.away_goals) == (3, 1)
    with pytest.raises(DataError):
        parse_openfoot_score_observation(body, _anchor(), OBSERVED)


@pytest.mark.parametrize("changes,category", [
    ({"id": "synthetic-other"}, "IDENTITY_REKEY_CANDIDATE"),
    ({"id": "synthetic-other", "kickoffAt": "2027-03-21T16:45:00Z"},
     "IDENTITY_ID_ABSENT"),
    ({"resultKind": "technical"}, "STATUS"),
    ({"revised": True}, "STATUS"),
    ({"score": None}, "SCORE"),
    ({"season": "2025/26"}, "SCOPE"),
    ({"kickoffAt": "2026-11-22T11:00:00Z"}, "IDENTITY_KICKOFF"),
    ({"kickoffAt": None}, "IDENTITY_KICKOFF"),
    ({"awayTeam": {"id": "provider:other", "name": "Зенит"}}, "IDENTITY_TEAM_IDS"),
    ({"awayTeam": {"id": "provider:zenit", "name": "Рубин"}}, "IDENTITY_TEAM_NAMES"),
    ({"awayTeam": {"id": "provider:zenit", "name": "unmapped synthetic"}},
     "IDENTITY_TEAM_NAMES"),
])
def test_team_route_refuses_bad_target_without_disclosing_payload(changes, category):
    with pytest.raises(OpenFootObservationRefused) as exc:
        parse_openfoot_team_score_observation(
            _team_blob(_openfoot_row() | changes), _anchor(), OBSERVED,
        )
    assert exc.value.category == category


def test_team_route_never_admits_ambiguous_replacement_ids():
    row = _openfoot_row()
    body = _team_blob(row | {"id": "synthetic-one"}, row | {"id": "synthetic-two"})
    with pytest.raises(OpenFootObservationRefused) as exc:
        parse_openfoot_team_score_observation(body, _anchor(), OBSERVED)
    assert exc.value.category == "IDENTITY_ID_AMBIGUOUS"


def test_strict_route_keeps_original_identity_category():
    row = _openfoot_row() | {"kickoffAt": "2026-11-22T11:00:00Z"}
    with pytest.raises(OpenFootObservationRefused) as exc:
        parse_openfoot_score_observation(_openfoot_blob(row), _anchor(), OBSERVED)
    assert exc.value.category == "IDENTITY"


@pytest.mark.parametrize("changes", [
    {"season": "2025/26"}, {"competitionId": "other"},
    {"kickoffAt": "2026-06-30T23:59:00Z"},
    {"kickoffAt": "2027-07-01T00:00:00Z"},
    {"homeTeam": {"id": "provider:other"}},
    {"id": "match:synthetic.rubin-zenit"},
])
def test_team_route_refuses_mixed_scope_and_duplicate_identity(changes):
    row = _openfoot_row()
    other = (row | {"id": "synthetic-other"}) | changes
    with pytest.raises(OpenFootObservationRefused) as exc:
        parse_openfoot_team_score_observation(_team_blob(row, other), _anchor(), OBSERVED)
    assert exc.value.category == "SCOPE"


@pytest.mark.parametrize("meta_changes,category", [
    ({"count": 2}, "COUNT"),
    ({"access": {"authenticated": False, "plan": "starter"}}, "ACCESS"),
    ({"access": {"authenticated": True, "plan": "developer"}}, "SCOPE"),
    ({"pagination": {"next_cursor": "synthetic"}}, "SCOPE"),
    ({"pagination": {"has_more": True}}, "SCOPE"),
    ({"pagination": {"hasNextPage": True}}, "SCOPE"),
    ({"scope": {"window": "limited"}}, "SCOPE"),
    ({"unavailable": ["synthetic"]}, "SCOPE"),
])
def test_team_route_refuses_untrusted_envelope(meta_changes, category):
    with pytest.raises(OpenFootObservationRefused) as exc:
        parse_openfoot_team_score_observation(
            _team_blob(_openfoot_row(), **meta_changes), _anchor(), OBSERVED,
        )
    assert exc.value.category == category


def test_team_route_distinguishes_empty_from_invalid_count():
    with pytest.raises(OpenFootObservationRefused) as exc:
        parse_openfoot_team_score_observation(_team_blob(), _anchor(), OBSERVED)
    assert exc.value.category == "EMPTY"
    with pytest.raises(OpenFootObservationRefused) as strict:
        parse_openfoot_score_observation(_team_blob(), _anchor(), OBSERVED)
    assert strict.value.category == "COUNT"
    with pytest.raises(OpenFootObservationRefused) as oversized:
        parse_openfoot_team_score_observation(
            _team_blob(*[_openfoot_row() for _ in range(31)]), _anchor(), OBSERVED,
        )
    assert oversized.value.category == "COUNT"

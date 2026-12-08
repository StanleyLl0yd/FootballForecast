"""Synthetic-only M4-A6 owner read-only workflow authorization/side-effect tests."""
import importlib.util
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import dumps, loads
from pathlib import Path
from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlsplit

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_manual_result_review import make_manual_review_template
from football_forecast.evaluation.m4_result_admission import ProviderResultClaim
from football_forecast.research.m4_future_rpl_identity import DIRECTED
from football_forecast.research.m4_future_rpl_independent import MATCHTV_DAYS, MATCHTV_NAMES
from football_forecast.research.m4_github_time_attestation import (
    ACTOR,
    ACTOR_ID,
    ENVIRONMENT,
    ISSUER,
    POSTMATCH_WORKFLOW,
    REPO,
    REPO_ID,
)

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/m4-owner-postmatch-observe.py"
WORKFLOW = ROOT / ".github/workflows/m4-owner-postmatch-observe.yml"


def _load():
    spec = importlib.util.spec_from_file_location("m4_a6_readonly_probe", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _owner_env(monkeypatch):
    expected = {
        "GITHUB_REPOSITORY": "StanleyLl0yd/FootballForecast",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_ACTOR": "StanleyLl0yd",
        "GITHUB_ACTOR_ID": "131160519",
        "GITHUB_TRIGGERING_ACTOR": "StanleyLl0yd",
        "GITHUB_EVENT_NAME": "issue_comment",
        "GITHUB_RUN_ID": "44512345678",
        "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_SHA": "a" * 40,
        "M4_RESULT_READONLY_GATE": "true",
        "M4_RESULT_READONLY_MODE": "M4_RESULT_READONLY",
        "OPENFOOT_API_KEY": "of_live_" + "synthetic-only-not-a-secret",
        "PGHOST": "localhost",
        "PGDATABASE": "synthetic-db",
        "PGUSER": "synthetic-owner",
        "PGPASSWORD": "fake-local-only",
        "PGSSLROOTCERT": "/tmp/synthetic-ca-path",
    }
    for k, v in expected.items():
        monkeypatch.setenv(k, v)
    return expected


def test_exact_owner_gate_accepts_only_readonly_context(monkeypatch):
    _owner_env(monkeypatch)
    assert _load()._gate().startswith("of_live_")


@pytest.mark.parametrize("key,value", [
    ("GITHUB_REPOSITORY", "attacker/other"),
    ("GITHUB_REF", "refs/heads/feature"),
    ("GITHUB_ACTOR", "other"),
    ("GITHUB_ACTOR_ID", "42"),
    ("GITHUB_TRIGGERING_ACTOR", "other"),
    ("GITHUB_EVENT_NAME", "pull_request"),
    ("GITHUB_RUN_ID", "not-a-number"),
    ("GITHUB_RUN_ATTEMPT", ""),
    ("GITHUB_SHA", "short"),
    ("M4_RESULT_READONLY_GATE", "false"),
    ("M4_RESULT_READONLY_MODE", "M4_RESULT_WRITE"),
    ("OPENFOOT_API_KEY", "wrong-key"),
    ("PGHOST", ""),
    ("PGPASSWORD", ""),
    ("PGSSLROOTCERT", ""),
])
def test_owner_gate_denies_ref_event_spoof_and_unavailable_creds(
    monkeypatch, key, value,
):
    _owner_env(monkeypatch)
    monkeypatch.setenv(key, value)
    with pytest.raises(DataError):
        _load()._gate()


def test_readonly_connection_enforces_verify_full_and_transaction_read_only(
    monkeypatch,
):
    _owner_env(monkeypatch)
    driver = MagicMock()
    monkeypatch.setitem(__import__("sys").modules, "psycopg", driver)
    _load()._connection()
    args = driver.connect.call_args.kwargs
    assert args["sslmode"] == "verify-full"
    assert args["sslrootcert"] == "/tmp/synthetic-ca-path"
    assert "default_transaction_read_only=on" in args["options"]
    assert args["connect_timeout"] == 10


def test_owner_private_workflow_has_fixed_permissions_environment_and_no_writes():
    script = SCRIPT.read_text(encoding="utf-8")
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "environment: m1-source-import" in workflow
    assert "permissions: {contents: read, id-token: write}" in workflow
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "github.event.issue.number == 304" in workflow
    assert "github.event.comment.body == '/m4-result-readonly'" in workflow
    assert "github.event.comment.author_association == 'OWNER'" in workflow
    assert "github.triggering_actor == 'StanleyLl0yd'" in workflow
    assert "M4_RESULT_MANUAL_REVIEW_READONLY" in workflow
    assert "secrets.M4_MANUAL_REVIEW_JSON" in workflow
    assert "persist-credentials: false" in workflow
    assert "807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa" in workflow
    assert "default_transaction_read_only=on" in script
    assert "REPEATABLE READ READ ONLY" in script
    assert "c.fixture_key like %s" in script
    assert 'f"rpl-2026-27-r{round_number}-%"' in script
    assert "where c.competition='RPL' and c.season='2026/27'" in script
    assert "databaseWrite" in script
    assert "publisherAuthenticityAttested" in script
    assert "playedFinalAttested" in script
    assert "scoringAuthorized" in script
    assert "publicationAuthorized" in script
    assert "holdout2025_26Read" in script
    assert "psycopg.connect(" in script
    for forbidden in (
        "insert into", "update ff_private", "delete from",
        "alter table", "create table", "drop table",
        "public.ff_forecasts", "M4_PRIVATE_CAPTURE_COMMIT",
    ):
        assert forbidden.lower() not in script.lower()


def _synthetic_openfoot_claim(*, kind: str, status: str) -> ProviderResultClaim:
    instant = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)
    return ProviderResultClaim(
        issuer="openfoot",
        source_fixture_ref="synthetic:fixture.1",
        fixture_key="rpl-" + "synthetic-readonly",
        kickoff_at=instant,
        home_club_key="test_home",
        away_club_key="test_away",
        observed_at=instant,
        source_response_sha256="a" * 64,
        status=status,
        result_kind=kind,
        home_goals=2,
        away_goals=1,
    )


@pytest.mark.parametrize(("status", "kind", "expected"), [
    ("finished", "played", "explicit_played_field"),
    ("score_displayed_unverified", "unknown", "unknown_played_field"),
])
def test_source_capability_only_records_explicit_or_absent_field(
    status, kind, expected,
):
    classification = _load()._source_status_capability(
        _synthetic_openfoot_claim(status=status, kind=kind),
    )
    assert classification == expected


@pytest.mark.parametrize(("status", "kind"), [
    ("finished", "unknown"),
    ("finished", "awarded"),
    ("score_displayed_unverified", "played"),
    ("awarded", "technical"),
    ("live", "unknown"),
])
def test_source_capability_never_upgrades_technical_or_ambiguous_final(
    status, kind,
):
    with pytest.raises(DataError):
        _load()._source_status_capability(
            _synthetic_openfoot_claim(status=status, kind=kind),
        )


def test_capability_receipt_is_aggregate_only_and_does_not_attest_truth():
    source = SCRIPT.read_text(encoding="utf-8")
    workflow = WORKFLOW.read_text(encoding="utf-8")
    for field in (
        "openfootExplicitPlayedFieldCount", "openfootUnknownPlayedFieldCount",
        "matchtvUnknownPlayedFieldCount", "sourceStatusSchemaOnly",
    ):
        assert f'"{field}"' in source
        assert f"'{field}'" in workflow
    assert "openfoot_played_field_count + openfoot_unknown_field_count != 8" in source
    assert "row['openfootExplicitPlayedFieldCount']+" in workflow
    assert "row['matchtvUnknownPlayedFieldCount']!=8" in workflow
    assert "row['sourceStatusSchemaOnly'] is not True" in workflow
    assert "playedFinalAttested" in source
    assert "row['githubDigestTimeVerified'] is not True" in workflow


def test_result_fetch_cannot_follow_external_redirect():
    source = SCRIPT.read_text()
    assert "HTTPRedirectHandler" in source
    assert "def redirect_request(" in source
    assert "HTTPSHandler(context=ssl.create_default_context())" in source
    assert '"https://openfootapi.com/v1/matches?"' in source
    assert "MATCHTV_URL" in source
    assert "MATCHTV_PATHS" not in source
    assert '"https://matchtv.ru" + matchtv_path' not in source
    assert "set(ids)" in source
    assert "parse_matchtv_result_candidate(" in source
    assert "verify_unattested_postmatch_score_digests(" in source
    assert "verify_postmatch_digest_clock(" not in source
    assert "parse_openfoot_score_observation(" in source
    assert "parse_openfoot_result_candidate(" not in source
    assert "independent_played_final_attested" in source


def test_manual_mode_requires_private_valid_input_before_any_io(monkeypatch):
    _owner_env(monkeypatch)
    module = _load()
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.MANUAL_MODE)
    assert module._gate().startswith("of_live_")
    monkeypatch.delenv("M4_MANUAL_REVIEW_JSON", raising=False)
    read = MagicMock()
    monkeypatch.setattr(module, "_read_immutable_a5", read)
    with pytest.raises(DataError):
        module.main()
    read.assert_not_called()
    monkeypatch.setenv("M4_MANUAL_REVIEW_JSON", "{broken}")
    with pytest.raises(DataError):
        module.main()
    read.assert_not_called()
    assert "M4_MANUAL_REVIEW_JSON" not in __import__("os").environ


def test_legacy_mode_refuses_unexpected_private_input(monkeypatch):
    _owner_env(monkeypatch)
    module = _load()
    monkeypatch.setenv("M4_MANUAL_REVIEW_JSON", "{}")
    with pytest.raises(DataError):
        module._manual_input()
    monkeypatch.delenv("M4_MANUAL_REVIEW_JSON", raising=False)
    assert module._manual_input() == {}


def test_manual_coverage_never_counts_abstain_as_forecast():
    from types import SimpleNamespace

    module = _load()
    anchors = tuple(
        SimpleNamespace(fixture=SimpleNamespace(fixture_key=str(i))) for i in range(8)
    )
    kinds = ("FORECAST",) * 6 + ("ABSTAIN",) * 2
    reviews = {
        "0": SimpleNamespace(classification=module.CANDIDATE),
        "6": SimpleNamespace(classification=module.CANDIDATE),
        "1": SimpleNamespace(classification="PRIVATE_MANUAL_KDK_UNRESOLVED"),
    }
    assert module._manual_review_counts(anchors, kinds, reviews) == {
        "manualReviewedFixtures": 3,
        "manualCandidateFixtures": 2,
        "manualForecastCandidates": 1,
        "manualExcludedForecasts": 5,
    }
    with pytest.raises(DataError):
        module._manual_review_counts(anchors, kinds, {"not-a-fixture": reviews["0"]})

@pytest.fixture
def synthetic_readonly_run(monkeypatch, request):
    """Actual worker, with only external I/O replaced by synthetic fixtures."""
    env = _owner_env(monkeypatch)
    monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_URL", "https://synthetic.invalid/oidc")
    monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_TOKEN", "synthetic-only")
    monkeypatch.delenv("M4_MANUAL_REVIEW_JSON", raising=False)
    module = _load()
    monkeypatch.delenv("M4_PRELIMINARY_ROUND", raising=False)
    round_number = getattr(request, "param", 15)
    directed, days = DIRECTED, MATCHTV_DAYS
    forecast_count = 6
    if round_number == 18:
        from football_forecast.evaluation import m4_postmatch_sources
        from football_forecast.research import m4_rpl_rounds
        from football_forecast.research.m4_future_rpl_independent import matchtv_round_days

        # Synthetic shifted dates, never an actual R18 calendar or results.
        shifted = tuple(
            ((datetime.fromisoformat(slot.replace("Z", "+00:00")) + timedelta(days=11))
             .strftime("%Y-%m-%dT%H:%M:%SZ"), home, away)
            for slot, (home, away) in DIRECTED.items()
        )
        monkeypatch.setitem(m4_rpl_rounds._ROUNDS, 18, shifted)
        directed = m4_rpl_rounds.round_directed(18)
        ids = {
            "rpl-2026-27-r18-" +
            datetime.fromisoformat(slot.replace("Z", "+00:00")).strftime("%Y%m%d-%H%M"):
            str(900001 + i) for i, slot in enumerate(directed)
        }
        monkeypatch.setitem(m4_postmatch_sources._FUTURE_MATCHTV_IDS, 18, ids)
        monkeypatch.setitem(module._REVIEWED_PRELIMINARY_EXCLUSIONS, 18, (next(iter(ids)),))
        days = matchtv_round_days(18)
        forecast_count = 5
    now = datetime.now(UTC).replace(microsecond=0)
    provider_names = MATCHTV_NAMES | {"dynamo_moscow": "Динамо Москва"}
    rows, responses, scores = [], {}, {}
    for i, (slot, (home, away)) in enumerate(sorted(directed.items())):
        kickoff = datetime.fromisoformat(slot.replace("Z", "+00:00"))
        key = f"rpl-2026-27-r{round_number}-" + kickoff.strftime("%Y%m%d-%H%M")
        source_id = f"synthetic:round{round_number}." + str(i)
        home_id, away_id = "synthetic:" + home, "synthetic:" + away
        committed = kickoff - timedelta(hours=2)
        kind = "FORECAST" if i < forecast_count else "ABSTAIN"
        rows.append((
            key, kickoff, home, away, source_id, home_id, away_id,
            committed, committed, kind, "PRIVATE_SHADOW_UNAPPROVED",
            committed, False, False, 1, module.FROZEN_MODEL_SHA,
            "SHADOW_CANDIDATE_UNAPPROVED", False, False, False,
        ))
        score = (4 + i % 3, 3 + i % 2)
        scores[slot] = score
        match = {
            "id": source_id, "competitionId": module.COMPETITION,
            "season": "2026/27", "kickoffAt": slot, "status": "finished",
            "homeTeam": {"id": home_id, "name": provider_names[home]},
            "awayTeam": {"id": away_id, "name": provider_names[away]},
            "score": {"home": score[0], "away": score[1]},
        }
        if i % 2 == 0:
            match["resultKind"] = "played"
        responses[home_id] = match

    calendar = [f"<h3>Тур {round_number}</h3>"]
    for marker, day in days:
        calendar.append("<h4>" + marker + "</h4>")
        for slot, (home, away) in sorted(directed.items()):
            if slot.startswith(day):
                h, a = scores[slot]
                calendar.append(
                    f"<a>{MATCHTV_NAMES[home]} {h} {MATCHTV_NAMES[away]} {a}</a>"
                )
    calendar_body = (
        "<html><body>" + "".join(calendar) + f"<h3>Тур {round_number + 1}</h3>"
        + "x" * 2048 + "</body></html>"
    ).encode()

    driver = MagicMock()
    connection = driver.connect.return_value.__enter__.return_value
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (False,)
    cursor.fetchall.return_value = rows
    monkeypatch.setitem(sys.modules, "psycopg", driver)
    opener = MagicMock()
    requests, tokens = [], []
    fault = {"kind": None}

    def open_response(request, timeout):
        assert timeout == 15
        url = request.full_url
        requests.append(url)
        if url == module.MATCHTV_URL:
            body, content_type = calendar_body, "text/html"
        else:
            parts = urlsplit(url)
            assert parts.scheme == "https"
            assert parts.netloc == "openfootapi.com"
            assert parts.path == "/v1/matches"
            query = parse_qs(parts.query, strict_parsing=True)
            match = responses[query["team"][0]]
            expected = {"competition": [module.COMPETITION], "season": ["2026/27"],
                        "team": [match["homeTeam"]["id"]]}
            if "date" in query:
                assert query == expected | {"date": [match["kickoffAt"][:10]]}
                if fault["kind"] == "disagreement" and len(requests) == 15:
                    match = match | {"score": {"home": 19, "away": 19}}
                result_rows = [match]
            else:
                assert query == expected
                other = match | {"id": "synthetic:other", "kickoffAt": "2027-03-21T16:45:00Z",
                                 "status": "scheduled", "score": None}
                result_rows = [other, match]
                if fault["kind"] == "empty_team":
                    result_rows = []
                elif fault["kind"] == "rekey_team":
                    result_rows = [other, match | {"id": "synthetic:rekeyed"}]
                elif fault["kind"] == "missing_team":
                    result_rows = [other]
                elif fault["kind"] == "changed_kickoff":
                    result_rows = [other, match | {"kickoffAt": "2027-03-22T16:45:00Z"}]
            assert request.get_header("Authorization") == "Bearer " + env["OPENFOOT_API_KEY"]
            count = len(result_rows) + (fault["kind"] == "invalid_count")
            body = dumps({
                "data": result_rows,
                "meta": {"count": count, "access": {"authenticated": True, "plan": "starter"}},
            }).encode()
            content_type = "application/json"
        response = MagicMock()
        response.__enter__.return_value = response
        response.status = 200
        response.headers = {"Content-Type": content_type}
        response.read.side_effect = lambda limit: body[:limit]
        return response

    opener.open.side_effect = open_response
    monkeypatch.setattr(module, "build_opener", lambda *args: opener)
    signer = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = loads(RSAAlgorithm.to_jwk(signer.public_key()))
    jwk.update({"kid": "synthetic-readonly-e2e", "alg": "RS256", "use": "sig"})
    monkeypatch.setattr(module, "_keys_from_github", lambda: (jwk,))

    def issue_token(audience, github_env):
        assert github_env["GITHUB_SHA"] == env["GITHUB_SHA"]
        issued = int(datetime.now(UTC).timestamp())
        claims = {
            "iss": ISSUER, "aud": audience, "iat": issued, "nbf": issued,
            "exp": issued + 300, "jti": "synthetic-readonly-" + str(len(tokens)),
            "sub": f"repo:{REPO}:environment:{ENVIRONMENT}",
            "repository": REPO, "repository_id": REPO_ID, "actor": ACTOR,
            "actor_id": ACTOR_ID, "ref": "refs/heads/main", "sha": env["GITHUB_SHA"],
            "run_id": env["GITHUB_RUN_ID"], "run_attempt": env["GITHUB_RUN_ATTEMPT"],
            "environment": ENVIRONMENT, "workflow_ref": POSTMATCH_WORKFLOW,
            "event_name": env["GITHUB_EVENT_NAME"],
        }
        if fault["kind"] == "signed_identity" and len(tokens) == 15:
            claims["run_attempt"] = "2"
        token = jwt.encode(claims, signer, algorithm="RS256", headers={"kid": jwk["kid"]})
        tokens.append(token)
        return token

    monkeypatch.setattr(module, "_token_for_audience", issue_token)

    def private_batch(state):
        template = make_manual_review_template()
        selected = []
        for i in ((1, 3, 6) if state == "mixed" else (6,)):
            row = template["reviews"][i]
            if i == 3:
                row["witnesses"] = []
                row["discipline"] = None
                selected.append(row)
                continue
            score = scores[row["kickoffAt"]]
            home, away = row["homeClub"], row["awayClub"]
            goals, running = [], [0, 0]
            for credited in [home] * score[0] + [away] * score[1]:
                running[int(credited == away)] += 1
                goals.append([credited, *running])
            row["publisherProvenance"] = (
                "REVIEWED_INDEPENDENT" if state == "mixed" else "UNRESOLVED"
            )
            for witness in row["witnesses"]:
                witness.update({
                    "reviewedAt": (now - timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "status": "PLAYED_FULL_TIME", "score": list(score),
                    "events": ["KICKOFF", "HALF_TIME", "SECOND_HALF", "FULL_TIME"],
                    "goals": goals,
                })
            through = (now - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
            row["discipline"].update({
                "scopeThrough": through, "reviewedAt": through,
                "coverage": "COMPLETE_AS_OF_REVIEW" if state == "mixed" else "INCOMPLETE",
            })
            for document in row["discipline"]["documents"]:
                document["disposition"] = (
                    "HEARING_ANNOUNCED" if document["kind"] == "AGENDA" else "SANCTIONS_ONLY"
                )
            selected.append(row)
        template.update({"reviewerConfirmed": True, "reviews": selected})
        return dumps(template)

    return module, driver, connection, cursor, requests, tokens, fault, private_batch


@pytest.mark.parametrize("state,expected", [
    ("ordinary", (0, 0, 0, 6)),
    ("mixed", (3, 2, 1, 5)),
    ("unresolved", (1, 0, 0, 6)),
])
def test_actual_readonly_main_aggregate_and_privacy(
    synthetic_readonly_run, monkeypatch, capsys, state, expected,
):
    module, driver, connection, cursor, requests, tokens, _, batch = synthetic_readonly_run
    if state != "ordinary":
        monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.MANUAL_MODE)
        monkeypatch.setenv("M4_MANUAL_REVIEW_JSON", batch(state))
    module.main()
    output = capsys.readouterr()
    assert output.err == ""
    receipt = loads(output.out)
    assert receipt["manualReviewMode"] is (state != "ordinary")
    assert tuple(receipt[k] for k in (
        "manualReviewedFixtures", "manualCandidateFixtures",
        "manualForecastCandidates", "manualExcludedForecasts",
    )) == expected
    assert (receipt["fixtures"], receipt["forecasts"], receipt["abstentions"]) == (8, 6, 2)
    assert receipt["openfootExplicitPlayedFieldCount"] == 4
    assert receipt["openfootUnknownPlayedFieldCount"] == 4
    assert receipt["matchtvUnknownPlayedFieldCount"] == 8
    assert receipt["githubDigestTimeVerified"] is True
    assert receipt["sourceStatusSchemaOnly"] is True
    assert all(receipt[key] is False for key in (
        "publisherAuthenticityAttested", "playedFinalAttested", "databaseWrite",
        "settlementAuthorized", "scoringAuthorized", "publicationAuthorized",
        "holdout2025_26Read",
    ))
    assert len(requests) == len(tokens) == len(set(tokens)) == 16
    digests = [sha256(token.encode()).hexdigest() for token in tokens]
    pairs = [sha256((digests[i] + digests[i + 1]).encode()).hexdigest()
             for i in range(0, 16, 2)]
    assert receipt["batchTokenDigestSha256"] == sha256("|".join(pairs).encode()).hexdigest()
    assert not any(token in output.out for token in tokens)
    assert "synthetic:round15" not in output.out
    assert "synthetic-only" not in output.out
    assert "manualFacts" not in output.out
    assert "M4_MANUAL_REVIEW_JSON" not in __import__("os").environ
    assert "default_transaction_read_only=on" in driver.connect.call_args.kwargs["options"]
    assert cursor.execute.call_count == 2
    assert cursor.execute.call_args_list[0].args[0] == (
        "set transaction isolation level REPEATABLE READ READ ONLY"
    )
    assert cursor.execute.call_args_list[1].args[0].lstrip().startswith("select ")
    assert cursor.execute.call_args_list[1].args[1] == ("rpl-2026-27-r15-%",)
    connection.rollback.assert_called_once_with()


@pytest.mark.parametrize("failure", ["disagreement", "signed_identity"])
def test_actual_readonly_main_late_failure_emits_no_partial_receipt(
    synthetic_readonly_run, monkeypatch, capsys, failure,
):
    module, _, _, _, requests, tokens, fault, batch = synthetic_readonly_run
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.MANUAL_MODE)
    monkeypatch.setenv("M4_MANUAL_REVIEW_JSON", batch("mixed"))
    fault["kind"] = failure
    with pytest.raises(DataError):
        module.main()
    assert len(requests) == len(tokens) == 16
    output = capsys.readouterr()
    assert output.out == output.err == ""
    assert "M4_MANUAL_REVIEW_JSON" not in __import__("os").environ

def test_preliminary_protected_computation_uses_only_eligible_verified_pairs(
    synthetic_readonly_run, monkeypatch, capsys,
):
    module, driver, connection, cursor, requests, tokens, _, _ = synthetic_readonly_run
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.PRELIMINARY_MODE)
    rows = cursor.fetchall.return_value
    cursor.fetchall.return_value = [
        (*row, row[0], None, "b" * 64,
         .5 if row[9] == "FORECAST" else None,
         .3 if row[9] == "FORECAST" else None,
         .2 if row[9] == "FORECAST" else None,
         None if row[9] == "FORECAST" else "INPUT_UNVERIFIED",
         row[7] - timedelta(minutes=1))
        for row in rows
    ]
    summaries = []
    actual = module.summarize_provider_agreement

    def capture(*args, **kwargs):
        summary = actual(*args, **kwargs)
        summaries.append(summary)
        return summary

    monkeypatch.setattr(module, "summarize_provider_agreement", capture)
    module.main()
    output = capsys.readouterr()
    receipt = loads(output.out)
    assert output.err == ""
    assert receipt == {
        "kind": "M4_PRIVATE_PRELIMINARY_COMPUTED_NOT_EXPORTED",
        "runId": "44512345678", "codeSha": "a" * 40,
        "databaseWrite": False, "playedFinalAttested": False,
        "settlementAuthorized": False, "publicationAuthorized": False,
        "holdout2025_26Read": False,
    }
    assert len(summaries) == 2
    assert summaries[0].preliminary_scored == 0
    assert summaries[1].preliminary_scored == 2
    assert summaries[1].mean_log_loss is not None
    assert len(requests) == len(tokens) == 4
    assert "mean_log_loss" not in output.out
    assert "preliminary_scored" not in output.out
    assert "home_win" in cursor.execute.call_args_list[2].args[0]
    assert "default_transaction_read_only=on" in driver.connect.call_args.kwargs["options"]
    connection.rollback.assert_called_once_with()


@pytest.mark.parametrize("mode", ["M4_PRELIMINARY_METRICS_READONLY",
                                  "M4_PRELIMINARY_METRICS_STORE"])
def test_completed_preliminary_cohort_refuses_before_forecast_read_or_network(
    synthetic_readonly_run, monkeypatch, capsys, mode,
):
    module, _, _, cursor, requests, tokens, _, _ = synthetic_readonly_run
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", mode)
    cursor.fetchone.return_value = (True,)
    store = MagicMock()
    monkeypatch.setattr(module, "store_summary", store)
    with pytest.raises(DataError):
        module.main()
    assert cursor.execute.call_count == 2
    assert "where cohort=%s" in cursor.execute.call_args_list[1].args[0]
    assert cursor.execute.call_args_list[1].args[1] == ("RPL_2026_27_R15",)
    cursor.fetchall.assert_not_called()
    assert not requests and not tokens
    store.assert_not_called()
    output = capsys.readouterr()
    assert output.out == output.err == ""


def test_preliminary_candidate_not_exposed_in_workflow():
    assert "M4_PRELIMINARY_METRICS_READONLY" not in WORKFLOW.read_text(encoding="utf-8")

def test_store_mode_reuses_verified_computation_without_public_metrics(
    synthetic_readonly_run, monkeypatch, capsys,
):
    module, _, _, cursor, requests, tokens, _, _ = synthetic_readonly_run
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.STORE_MODE)
    rows = cursor.fetchall.return_value
    cursor.fetchall.return_value = [
        (*row, row[0], None, "b" * 64,
         .5 if row[9] == "FORECAST" else None,
         .3 if row[9] == "FORECAST" else None,
         .2 if row[9] == "FORECAST" else None,
         None if row[9] == "FORECAST" else "INPUT_UNVERIFIED",
         row[7] - timedelta(minutes=1))
        for row in rows
    ]
    from football_forecast.evaluation.m4_preliminary_metrics_store import store_receipt

    saved = []

    def store(_connection, summary, run, attempt, sha):
        saved.append(summary)
        return store_receipt(run, attempt, sha)

    monkeypatch.setattr(module, "store_summary", store)
    module.main()
    output = capsys.readouterr()
    assert output.err == ""
    assert len(saved) == 1 and saved[0].preliminary_scored == 2
    assert len(requests) == 4
    assert len(tokens) == 4
    assert loads(output.out) == store_receipt("44512345678", "1", "a" * 40)

@pytest.mark.parametrize("failure,category,request_count", [
    ("empty_team", "EMPTY", 2),
    ("invalid_count", "COUNT", 2),
    ("rekey_team", "IDENTITY_REKEY_CANDIDATE", 2),
    ("missing_team", "IDENTITY_ID_ABSENT", 2),
    ("changed_kickoff", "IDENTITY_KICKOFF", 2),
])
def test_preliminary_team_refuses_with_fixed_category_and_no_write(
    synthetic_readonly_run, monkeypatch, capsys, failure, category, request_count,
):
    module, _, _, cursor, requests, tokens, fault, _ = synthetic_readonly_run
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.STORE_MODE)
    rows = cursor.fetchall.return_value
    cursor.fetchall.return_value = [
        (*row, row[0], None, "b" * 64,
         .5 if row[9] == "FORECAST" else None,
         .3 if row[9] == "FORECAST" else None,
         .2 if row[9] == "FORECAST" else None,
         None if row[9] == "FORECAST" else "INPUT_UNVERIFIED",
         row[7] - timedelta(minutes=1))
        for row in rows
    ]
    fault["kind"] = failure
    store = MagicMock()
    monkeypatch.setattr(module, "store_summary", store)
    with pytest.raises(DataError):
        module.main()
    output = capsys.readouterr()
    assert output.out == output.err == ""
    assert module.STAGE == "PRELIMINARY_NO_ELIGIBLE_OPENFOOT_" + category
    assert len(requests) == request_count and not tokens
    store.assert_not_called()


@pytest.mark.parametrize("synthetic_readonly_run", [18], indirect=True)
def test_future_round_worker_uses_actual_coverage_and_no_r15_data(
    synthetic_readonly_run, monkeypatch, capsys,
):
    module, _, _, cursor, requests, tokens, _, _ = synthetic_readonly_run
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.STORE_MODE)
    monkeypatch.setenv("M4_PRELIMINARY_ROUND", "18")
    cursor.fetchall.return_value = [
        (*row, row[0], None, "b" * 64,
         .5 if row[9] == "FORECAST" else None,
         .3 if row[9] == "FORECAST" else None,
         .2 if row[9] == "FORECAST" else None,
         None if row[9] == "FORECAST" else "INPUT_UNVERIFIED",
         row[7] - timedelta(minutes=1))
        for row in cursor.fetchall.return_value
    ]
    from football_forecast.evaluation.m4_preliminary_metrics_store import store_receipt

    saved = []

    def store(_connection, summary, run, attempt, sha):
        saved.append(summary)
        return store_receipt(run, attempt, sha)

    monkeypatch.setattr(module, "store_summary", store)
    module.main()
    assert len(saved) == 1
    summary = saved[0]
    assert (summary.round_number, summary.tracked_fixtures, summary.forecasts,
            summary.abstentions, summary.preliminary_scored, summary.excluded_forecasts
            ) == (18, 8, 5, 3, 4, 1)
    assert summary.forecast_coverage == 5 / 8
    assert summary.evaluated_forecast_fraction == 4 / 5
    assert len(requests) == len(tokens) == 8
    assert cursor.execute.call_args_list[1].args[1] == ("RPL_2026_27_R18",)
    assert cursor.execute.call_args_list[2].args[1] == ("rpl-2026-27-r18-%",)
    assert loads(capsys.readouterr().out) == store_receipt("44512345678", "1", "a" * 40)


@pytest.mark.parametrize("round_value", ["17", "18", "019", "31", "15 OR 1=1", ""])
def test_unreviewed_round_refuses_before_private_io(monkeypatch, round_value):
    _owner_env(monkeypatch)
    module = _load()
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.STORE_MODE)
    monkeypatch.setenv("M4_PRELIMINARY_ROUND", round_value)
    read = MagicMock()
    monkeypatch.setattr(module, "_read_immutable_a5", read)
    with pytest.raises(DataError):
        module.main()
    read.assert_not_called()


@pytest.mark.parametrize("synthetic_readonly_run", [18], indirect=True)
def test_future_round_without_explicit_exclusion_review_refuses_before_read(
    synthetic_readonly_run, monkeypatch,
):
    module, _, _, cursor, requests, tokens, _, _ = synthetic_readonly_run
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.STORE_MODE)
    monkeypatch.setenv("M4_PRELIMINARY_ROUND", "18")
    monkeypatch.delitem(module._REVIEWED_PRELIMINARY_EXCLUSIONS, 18)
    with pytest.raises(DataError):
        module.main()
    cursor.execute.assert_not_called()
    assert not requests and not tokens


@pytest.mark.parametrize("synthetic_readonly_run", [18], indirect=True)
def test_future_round_never_enters_strict_legacy_path(synthetic_readonly_run, monkeypatch):
    module, _, _, cursor, requests, tokens, _, _ = synthetic_readonly_run
    monkeypatch.setenv("M4_RESULT_READONLY_MODE", module.MANUAL_MODE)
    monkeypatch.setenv("M4_PRELIMINARY_ROUND", "18")
    with pytest.raises(DataError):
        module.main()
    cursor.execute.assert_not_called()
    assert not requests and not tokens

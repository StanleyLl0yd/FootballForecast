"""Disposable PG17 restricted-role round-trip; never an operational A6 writer."""
import os
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import loads
from math import exp, isclose
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from football_forecast.evaluation.m4_manual_ledger_prepare import prepare_manual_ledger_record
from football_forecast.models.poisson import poisson_score_distribution

sys.path.insert(0, "ml/tests")
from test_m4_postmatch_sources import _ledger_preparation_case  # noqa: E402

HISTORY_SQL = Path('research/sql/m4_owner_forecast_history.sql').read_text(encoding='utf-8')

TABLES = (
    "ff_m4_candidate_models", "ff_m4_future_captures", "ff_m4_time_proofs",
    "ff_m4_shadow_entries", "ff_m4_result_observations",
    "ff_m4_manual_result_reviews", "ff_m4_result_candidate_settlements",
)
CLOCK_GUARDS = (
    ("ff_m4_future_captures", "ff_m4_capture_server_clock"),
    ("ff_m4_time_proofs", "ff_m4_proof_server_clock"),
    ("ff_m4_shadow_entries", "ff_m4_entry_pre_kickoff"),
)


def digest(value):
    return sha256(value).hexdigest()


def empty(cur):
    return all(cur.execute(sql.SQL("select count(*) from ff_private.{}").format(
        sql.Identifier(table),
    )).fetchone() == (0,) for table in TABLES)


def insert(cur, table, values, returning="id"):
    if table not in TABLES:
        raise AssertionError("unexpected disposable target")
    query = sql.SQL("insert into ff_private.{} ({}) values ({}) returning {}").format(
        sql.Identifier(table),
        sql.SQL(",").join(map(sql.Identifier, values)),
        sql.SQL(",").join(sql.Placeholder() for _ in values),
        sql.Identifier(returning),
    )
    return cur.execute(query, tuple(values.values())).fetchone()[0]


def bootstrap(cur, records):
    model_bytes = b"synthetic-pg17-a6-roundtrip-model"
    model = insert(cur, TABLES[0], {
        "model_version": "m4-team-poisson-shrink12-shadow-v1",
        "training_scope": "2018/19-2024/25-development-only",
        "training_matches": 1673, "distinct_clubs": 26,
        "source_manifest_sha256": "a" * 64, "eligible_rows_sha256": "b" * 64,
        "model_sha256": digest(model_bytes), "model_bytes": model_bytes,
        "code_sha": "4" * 40, "github_run_id": 989876700,
    })
    for table, trigger in CLOCK_GUARDS:
        cur.execute(sql.SQL("alter table ff_private.{} disable trigger {}").format(
            sql.Identifier(table), sql.Identifier(trigger),
        ))
    anchors = []
    for index, record in enumerate(records):
        anchor = record.anchor
        f = anchor.fixture
        issued = f.kickoff_at - timedelta(days=1)
        source_token, kickoff_token = (
            f"synthetic-a5-{kind}-" * 32 + str(index)
            for kind in ("source", "kickoff")
        )
        mapping = "\n".join((
            f.fixture_key, f.source_match_id, f.home_club_key, anchor.home_provider_id,
            f.away_club_key, anchor.away_provider_id, "",
        )).encode()
        capture = insert(cur, TABLES[1], {
            "fixture_key": f.fixture_key, "competition": f.competition, "season": f.season,
            "home_club_key": f.home_club_key, "away_club_key": f.away_club_key,
            "kickoff_at": f.kickoff_at, "status": "scheduled", "revision_kind": "none",
            "source_revision_sha256": "1" * 64, "kickoff_evidence_sha256": "2" * 64,
            "team_mapping_sha256": digest(mapping),
            "source_issuer": "openfoot", "kickoff_issuer": "matchtv",
            "source_mac_sha256": digest(source_token.encode()),
            "kickoff_mac_sha256": digest(kickoff_token.encode()),
            "source_observed_at": issued, "kickoff_observed_at": issued,
            "captured_at": issued + timedelta(seconds=5),
        })
        insert(cur, TABLES[2], {
            "capture_id": capture, "github_run_id": 989876701 + index,
            "github_run_attempt": 1, "code_sha": "4" * 40,
            "source_match_id": f.source_match_id,
            "home_provider_team_id": anchor.home_provider_id,
            "away_provider_team_id": anchor.away_provider_id,
            "source_oidc_jwt": source_token, "kickoff_oidc_jwt": kickoff_token,
            "source_jwk": Jsonb({"kid": "synthetic-a5", "kty": "RSA"}),
            "kickoff_jwk": Jsonb({"kid": "synthetic-a5", "kty": "RSA"}),
            "source_token_sha256": digest(source_token.encode()),
            "kickoff_token_sha256": digest(kickoff_token.encode()),
            "source_issued_at": issued, "kickoff_issued_at": issued,
            "committed_at": issued + timedelta(seconds=5),
        })
        entry = insert(cur, TABLES[3], {
            "capture_id": capture, "model_id": model, "fixture_key": f.fixture_key,
            "revision": 1, "idempotency_sha256": digest(f.fixture_key.encode()),
            "entry_kind": "FORECAST", "home_win": 0.5, "draw": 0.3, "away_win": 0.2,
            "expected_home": 1.2, "expected_away": 0.8, "prediction_sha256": "5" * 64,
            "committed_at": issued + timedelta(seconds=10),
        })
        anchors.append((capture, entry))
    for table, trigger in CLOCK_GUARDS:
        cur.execute(sql.SQL("alter table ff_private.{} enable trigger {}").format(
            sql.Identifier(table), sql.Identifier(trigger),
        ))
    return anchors


class SyntheticReadbackMismatch(RuntimeError):
    """Intentional test-only failure after candidate readback."""


def assume_disposable_invoker(cur):
    role = sql.Identifier("ff_m4_a6_ci_python_probe")
    cur.execute(sql.SQL(
        "create role {} nologin noinherit nosuperuser nocreatedb nocreaterole nobypassrls"
    ).format(role))
    cur.execute(sql.SQL("grant usage on schema ff_private to {}").format(role))
    for table in TABLES[1:4]:
        relation = sql.Identifier("ff_private", table)
        cur.execute(sql.SQL("grant select, update (id) on {} to {}").format(relation, role))
        cur.execute(sql.SQL(
            "create policy a6_python_ci_read on {} for select to {} using (true)"
        ).format(relation, role))
        cur.execute(sql.SQL(
            "create policy a6_python_ci_lock on {} for update to {} using (true) with check (false)"
        ).format(relation, role))
    for table in TABLES[4:]:
        relation = sql.Identifier("ff_private", table)
        cur.execute(sql.SQL("grant select, insert on {} to {}").format(relation, role))
        cur.execute(sql.SQL(
            "create policy a6_python_ci_read on {} for select to {} using (true)"
        ).format(relation, role))
        cur.execute(sql.SQL(
            "create policy a6_python_ci_append on {} for insert to {} with check (true)"
        ).format(relation, role))
    cur.execute(sql.SQL(
        "grant execute on function ff_private.ff_m4_current_evidence_revision(uuid) to {}"
    ).format(role))
    cur.execute(sql.SQL("set local role {}").format(role))
    assert cur.execute(
        "select rolname, rolsuper, rolbypassrls, rolcanlogin, rolinherit "
        "from pg_roles where rolname=current_user"
    ).fetchone() == ("ff_m4_a6_ci_python_probe", False, False, False, False)
    for table in TABLES[1:]:
        relation = "ff_private." + table
        assert cur.execute(
            "select has_table_privilege(current_user,%s,'SELECT'),"
            "has_table_privilege(current_user,%s,'INSERT'),"
            "has_table_privilege(current_user,%s,'UPDATE'),"
            "has_table_privilege(current_user,%s,'DELETE'),"
            "has_table_privilege(current_user,%s,'TRUNCATE'),"
            "has_column_privilege(current_user,%s,'id','UPDATE')",
            (relation,) * 6,
        ).fetchone() == (
            True, table in TABLES[4:], False, False, False, table in TABLES[1:4],
        )


def lock_anchor(cur, capture, entry):
    assert cur.execute(
        "select id from ff_private.ff_m4_future_captures where id=%s for update",
        (capture,),
    ).fetchone() == (capture,)
    assert cur.execute(
        "select capture_id from ff_private.ff_m4_time_proofs where capture_id=%s for share",
        (capture,),
    ).fetchone() == (capture,)
    assert cur.execute(
        "select id from ff_private.ff_m4_shadow_entries where id=%s and capture_id=%s for share",
        (entry, capture),
    ).fetchone() == (entry,)


def assert_no_evidence(cur, capture):
    for table in TABLES[4:]:
        assert cur.execute(sql.SQL(
            "select count(*) from ff_private.{} where capture_id=%s",
        ).format(sql.Identifier(table)), (capture,)).fetchone() == (0,)
    assert cur.execute(
        "select ff_private.ff_m4_current_evidence_revision(%s)", (capture,),
    ).fetchone() == (0,)


def provider_row(record, provider, capture):
    claim = provider.claim
    return {
        "capture_id": capture, "source_issuer": claim.issuer,
        "source_publisher": claim.issuer, "source_fixture_ref": claim.source_fixture_ref,
        "source_response_sha256": claim.source_response_sha256,
        "source_oidc_jwt": provider.source_oidc_jwt,
        "source_jwk": Jsonb(loads(provider.source_jwk_json)),
        "source_token_sha256": provider.source_token_sha256,
        "source_issued_at": provider.source_issued_at,
        "github_run_id": record.github_run_id, "github_run_attempt": record.github_run_attempt,
        "code_sha": record.code_sha, "fixture_key": claim.fixture_key,
        "kickoff_at": claim.kickoff_at, "home_club_key": claim.home_club_key,
        "away_club_key": claim.away_club_key, "status": claim.status,
        "result_kind": claim.result_kind, "home_goals": claim.home_goals,
        "away_goals": claim.away_goals,
    }


def append_synthetic(cur, record, capture, entry, revision):
    ids = []
    for ordinal, provider in enumerate((record.primary, record.corroboration), 1):
        row_id = insert(cur, TABLES[4], provider_row(record, provider, capture))
        ids.append(row_id)
        stored = cur.execute(
            "select observation_revision,source_oidc_jwt,source_jwk,source_token_sha256,"
            "source_issued_at,github_run_id,github_run_attempt,code_sha,result_attested,"
            "publication_allowed,holdout_2025_26_read "
            "from ff_private.ff_m4_result_observations where id=%s", (row_id,),
        ).fetchone()
        assert stored == (
            ordinal, provider.source_oidc_jwt, loads(provider.source_jwk_json),
            provider.source_token_sha256, provider.source_issued_at, record.github_run_id,
            record.github_run_attempt, record.code_sha, False, False, False,
        )
    manual = record.manual
    manual_id = insert(cur, TABLES[5], {
        "capture_id": capture, "primary_observation_id": ids[0],
        "corroboration_observation_id": ids[1], "manifest_bytes": manual.manifest_bytes,
        "manifest_sha256": manual.manifest_sha256, "classification": manual.classification,
        "import_actor": record.import_actor, "import_actor_id": record.import_actor_id,
        "github_run_id": record.github_run_id, "github_run_attempt": record.github_run_attempt,
        "code_sha": record.code_sha,
    })
    stored = cur.execute(
        "select evidence_revision,manifest_bytes,manifest_sha256,facts_replay_sha256,"
        "encode(sha256(convert_to((convert_from(manifest_bytes,'UTF8')::jsonb"
        "->'manualFacts')::text,'UTF8')),'hex'),classification,"
        "github_run_id,github_run_attempt,code_sha,publisher_authenticated,"
        "github_digest_time_attested,played_final_attested,kdk_clearance_attested,"
        "settlement_authorized,scoring_authorized,model_approved,publication_allowed,"
        "holdout_2025_26_read from ff_private.ff_m4_manual_result_reviews where id=%s",
        (manual_id,),
    ).fetchone()
    assert stored[:3] == (3, manual.manifest_bytes, manual.manifest_sha256)
    assert stored[3] == stored[4] and stored[3] != manual.manifest_sha256
    assert stored[5:] == (
        manual.classification, record.github_run_id, record.github_run_attempt,
        record.code_sha, *([False] * 9),
    )
    candidate = manual.classification == "PRIVATE_MANUAL_RESULT_REVIEW_CANDIDATE"
    state = "PRIVATE_RESULT_CANDIDATE_UNATTESTED" if candidate else "PRIVATE_RESULT_BLOCKED"
    score = (record.primary.claim.home_goals, record.primary.claim.away_goals) if candidate else (
        None, None,
    )
    candidate_id = insert(cur, TABLES[6], {
        "capture_id": capture, "shadow_entry_id": entry, "revision": revision,
        "primary_observation_id": ids[0], "corroboration_observation_id": ids[1],
        "manual_review_id": manual_id, "state": state,
        "blocking_reason": None if candidate else "REVIEW_REQUIRED",
        "home_goals": score[0], "away_goals": score[1],
    })
    stored = cur.execute(
        "select evidence_cutoff_revision,shadow_entry_id,manual_review_id,state,"
        "home_goals,away_goals,settlement_authorized,scoring_authorized,"
        "played_final_attested,kdk_clearance_attested,model_approved,"
        "publication_allowed,holdout_2025_26_read "
        "from ff_private.ff_m4_result_candidate_settlements where id=%s", (candidate_id,),
    ).fetchone()
    assert stored == (3, entry, manual_id, state, *score, *([False] * 7))
    return candidate_id


def main():
    if (not __debug__ or os.environ.get("M4_DISPOSABLE_CI") != "1"
            or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("PGPASSWORD") != "ci-only-postgres-password"):
        raise RuntimeError("disposable GitHub CI service required")
    with psycopg.connect(
        host="127.0.0.1", dbname="postgres", user="postgres",
        password=os.environ["PGPASSWORD"], sslmode="disable", connect_timeout=10,
    ) as conn:
        with conn.cursor() as cur:
            if not 170000 <= conn.info.server_version < 180000 or not empty(cur):
                raise RuntimeError("empty disposable PG17 ledger required")
            assert cur.execute("select to_regrole('ff_m4_a6_ci_python_probe') is null").fetchone() == (True,)
            records = []
            for route in (None, "clubs", "protocol"):
                args = _ledger_preparation_case(route=route)
                args["verified_at"] = datetime.now(UTC)
                records.append(prepare_manual_ledger_record(**args))
            assert [r.manual.classification for r in records] == [
                "PRIVATE_MANUAL_WITNESS_INCOMPLETE",
                "PRIVATE_MANUAL_RESULT_REVIEW_CANDIDATE",
                "PRIVATE_MANUAL_RESULT_REVIEW_CANDIDATE",
            ]
            try:
                anchors = bootstrap(cur, records)
                with conn.cursor(binary=True, row_factory=psycopg.rows.dict_row) as report:
                    rows = report.execute(HISTORY_SQL).fetchall()
                    assert len(rows) == len(records)
                    assert {row["fixture_key"] for row in rows} == {
                        record.anchor.fixture.fixture_key for record in records
                    }
                    for row in rows:
                        assert row["zenit_match"] == (
                            "zenit" in (row["home_club_key"], row["away_club_key"])
                        )
                        assert row["entry_kind"] == "FORECAST" and row["revision"] == 1
                        assert (row["home_win"], row["draw"], row["away_win"]) == (.5, .3, .2)
                        assert row["expected_total"] == 2.0
                        reference = poisson_score_distribution(1.2, 0.8, cutoff=8)
                        expected = sorted(reference.scores.items(), key=lambda item: (-item[1], item[0]))[:3]
                        actual = row["derived_top_scorelines"]
                        assert len(actual) == 3
                        for score, ((home, away), probability) in zip(actual, expected, strict=True):
                            assert (score["home"], score["away"]) == (home, away)
                            assert isclose(score["probability"], probability, abs_tol=1e-12)
                        assert isclose(row["derived_score_grid_tail"], reference.tail_mass, abs_tol=1e-12)
                        assert isclose(row["derived_over_2_5"], 1 - 5 * exp(-2), abs_tol=1e-12)
                        assert isclose(row["derived_under_2_5"], 5 * exp(-2), abs_tol=1e-12)
                        assert isclose(row["derived_both_teams_score"],
                                       (1 - exp(-1.2)) * (1 - exp(-0.8)), abs_tol=1e-12)
                        assert row["lead_minutes"] >= 15
                        assert row["publication_allowed"] is False
                        assert "source_oidc_jwt" not in row and "model_bytes" not in row
                # A later abstention must not erase the first forecast.
                with conn.transaction(force_rollback=True):
                    cur.execute("alter table ff_private.ff_m4_shadow_entries "
                                "disable trigger ff_m4_entry_pre_kickoff")
                    cur.execute(
                        """insert into ff_private.ff_m4_shadow_entries (
                               capture_id,model_id,fixture_key,revision,previous_entry_id,
                               idempotency_sha256,entry_kind,abstention_reason,committed_at
                           )
                           select capture_id,model_id,fixture_key,2,id,
                                  repeat('f',64),'ABSTAIN','SYNTHETIC_TEST',
                                  committed_at+interval '1 second'
                           from ff_private.ff_m4_shadow_entries where id=%s""",
                        (anchors[0][1],),
                    )
                    with conn.cursor(binary=True, row_factory=psycopg.rows.dict_row) as report:
                        rows = report.execute(HISTORY_SQL).fetchall()
                        revisions = [row for row in rows
                                     if row["fixture_key"] == records[0].anchor.fixture.fixture_key]
                        assert [row["revision"] for row in revisions] == [1, 2]
                        assert [row["entry_kind"] for row in revisions] == ["FORECAST", "ABSTAIN"]
                        assert revisions[1]["abstention_reason"] == "SYNTHETIC_TEST"
                        assert all(revisions[1][name] is None for name in (
                            "home_win", "draw", "away_win", "expected_home",
                            "expected_away", "expected_total", "derived_top_scorelines",
                            "derived_score_grid_tail", "derived_over_2_5",
                            "derived_under_2_5", "derived_both_teams_score",
                        ))
                for role in ("anon", "authenticated", "service_role"):
                    try:
                        with conn.transaction(force_rollback=True):
                            cur.execute(sql.SQL("set local role {}").format(sql.Identifier(role)))
                            cur.execute(HISTORY_SQL)
                    except psycopg.errors.InsufficientPrivilege:
                        pass
                    else:
                        raise AssertionError("private history accessible to client role")
                assume_disposable_invoker(cur)
                for record, (capture, entry) in zip(records, anchors, strict=True):
                    lock_anchor(cur, capture, entry)
                    # An actual unrelated P0001 after both provider inserts and
                    # the manual insert must roll back, not become a BLOCKED row.
                    try:
                        with conn.transaction():
                            append_synthetic(cur, record, capture, entry, revision=2)
                    except psycopg.errors.RaiseException as exc:
                        if exc.diag.message_primary != "M4 result revision lineage invalid":
                            raise
                    else:
                        raise AssertionError("synthetic invalid lineage was admitted")
                    assert_no_evidence(cur, capture)
                    # Reject an intentionally mismatched readback expectation
                    # after a complete batch; no generic SQL-error fallback.
                    try:
                        with conn.transaction():
                            candidate_id = append_synthetic(cur, record, capture, entry, revision=1)
                            stored = cur.execute(
                                "select publication_allowed from "
                                "ff_private.ff_m4_result_candidate_settlements where id=%s",
                                (candidate_id,),
                            ).fetchone()
                            assert stored == (False,)
                            if stored != (True,):
                                raise SyntheticReadbackMismatch
                    except SyntheticReadbackMismatch:
                        assert_no_evidence(cur, capture)
                    else:
                        raise AssertionError("intentional readback mismatch was not rejected")
                    append_synthetic(cur, record, capture, entry, revision=1)
                for table, expected in zip(TABLES[4:], (6, 3, 3), strict=True):
                    assert cur.execute(sql.SQL("select count(*) from ff_private.{}").format(
                        sql.Identifier(table),
                    )).fetchone() == (expected,)
            finally:
                conn.rollback()
            assert empty(cur)
            assert cur.execute("select to_regrole('ff_m4_a6_ci_python_probe') is null").fetchone() == (True,)
    print("PASS: restricted Python A6 roundtrip, both candidate routes and readback rollback")


if __name__ == "__main__":
    main()

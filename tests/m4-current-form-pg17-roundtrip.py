"""Disposable PG17 form capture and matched evaluation. Never real data."""
import importlib.util
import json
import os
from contextlib import contextmanager, redirect_stdout
from datetime import UTC, date, datetime, time, timedelta
from hashlib import sha256
from io import StringIO
from math import isclose, log
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row, tuple_row
from psycopg.types.json import Jsonb

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_current_form_source import CLUBS
from football_forecast.research.m4_private_candidate import PrivateCandidate
from football_forecast.research.m4_window_dispatch import VerifiedDispatch
from football_forecast.research.m4_window_calendar import WindowFixture
from football_forecast.research.m4_window_execution import ClaimedExecution, DeploymentIdentity

REPORT = Path("research/sql/m4_owner_current_form_evaluation.sql").read_text(encoding="utf-8")
REST_REPORT = Path("research/sql/m4_owner_rpl_rest_coverage.sql").read_text(encoding="utf-8")
MSK = ZoneInfo("Europe/Moscow")
BASE = (.5, .3, .2, 1.2, .8)
FORM = (.6, .25, .15, 1.4, .7)


def totals(cur):
    return {r["stage"]: r for r in cur.execute(REPORT).fetchall()
            if r["scope"] == "ALL_CURRENT_FORM"}


def refuse(conn, callback, reason):
    try:
        with conn.transaction():
            callback()
    except psycopg.Error as exc:
        assert reason in str(exc)
    else:
        raise AssertionError("Expected current-form refusal")


def capture(cur, anchor, refresh, catalog, digest, *, source_cut=None, revision=1, previous=None):
    if source_cut is None:
        source_cut = cur.execute("select clock_timestamp() t").fetchone()["t"]
    return cur.execute(
        """insert into ff_private.ff_m4_current_form_forecasts (
             original_id,refresh_id,catalog_id,fixture_key,revision,previous_id,model_sha256,
             source_cut_at,input_sha256,home_win,draw,away_win,
             expected_home,expected_away,committed_at)
           values (%s,%s,%s,%s,%s,%s,%s,%s,repeat('e',64),%s,%s,%s,%s,%s,'2000-01-01')
           returning id,committed_at""",
        (anchor["id"], refresh, catalog, anchor["fixture_key"], revision, previous,
         digest, source_cut, *FORM),
    ).fetchone()


def rest_capture(cur, refresh, catalog, start, end, *, home=None, away=None, source_cut=None):
    if source_cut is None:
        source_cut = cur.execute("select clock_timestamp() t").fetchone()["t"]
    return cur.execute(
        """insert into ff_private.ff_m4_rpl_rest_context (
             refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end,
             home_previous_day,away_previous_day,committed_at)
           values (%s,%s,%s,repeat('e',64),%s,%s,%s,%s,'2000-01-01')
           returning committed_at,home_previous_day,away_previous_day""",
        (refresh, catalog, source_cut, start, end, home, away),
    ).fetchone()


def synthetic_candidate():
    ids = ["synthetic-home", "synthetic-away", "synthetic-rubin"]
    teams = ids + [f"synthetic-other-{i}" for i in range(23)]
    artifact = json.dumps({
        "schema": 1, "version": "m4-team-poisson-shrink12-shadow-v1",
        "trainingMatches": 1673, "distinctClubs": 26, "leagueHome": 1.4, "leagueAway": 1.1,
        "publicForecastsAuthorized": False, "productionApproved": False,
        "holdout2025_26Read": False,
        "teams": [[team, 50, 50, 70, 55, 55, 70] for team in teams],
    }, sort_keys=True).encode()
    return PrivateCandidate(artifact, sha256(artifact).hexdigest(),
                            "a" * 64, "b" * 64, 1673, 26)


def check_real_runner(conn, cur, model, candidate, refresh):
    """Exercise real D2/D3a SQL and computation with rollback-only CI fixtures."""
    path = Path("scripts/m4-owner-window-capture.py")
    spec = importlib.util.spec_from_file_location("window_capture_ci", path)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)

    @contextmanager
    def fixture_cursor(*, binary=False):
        # The fixture is already in an outer rollback-only write transaction.
        # Only the initial read-only mode switch cannot run in its savepoint.
        with conn.cursor(row_factory=tuple_row, binary=binary) as actual:
            proxy = Mock(wraps=actual)
            def execute(sql, params=None):
                if sql == "set transaction read only":
                    return actual
                if method == "d2_insert" and sql.lstrip().startswith(
                    "insert into ff_private.ff_m4_current_form_forecasts"
                ):
                    raise DataError(sentinel)
                return actual.execute(sql, params)

            proxy.execute.side_effect = execute
            yield proxy

    fixture_conn = SimpleNamespace(transaction=conn.transaction, cursor=fixture_cursor)
    ids = {"zenit": "synthetic-home", "akron": "synthetic-away", "rubin": "synthetic-rubin"}
    sentinel = "private-message-must-not-appear"
    cases = (
        (None, "", True, True),
        ("current_form_distribution", "M4_D2_COMPUTATION_FAILURE", False, True),
        ("d2_insert", "M4_D2_WRITE_FAILURE", False, True),
        ("store_rpl_rest_context", "M4_D3A_WRITE_FAILURE", True, False),
    )
    with patch.dict(os.environ, {
        "GITHUB_RUN_ID": "9928002", "GITHUB_RUN_ATTEMPT": "1", "GITHUB_SHA": "c" * 40,
    }):
        for method, marker, form_expected, rest_expected in cases:
            output = StringIO()
            with conn.transaction(force_rollback=True), redirect_stdout(output):
                # Match the actual production setting, not PostgreSQL's
                # shortest-precise text default. Prove the fixture exercises
                # a lossy text transport independently of the model.
                cur.execute("set local extra_float_digits=0")
                with conn.cursor(row_factory=tuple_row) as text_cur:
                    assert text_cur.execute(
                        "select %s::double precision", (0.12345678901234567,)
                    ).fetchone() != (0.12345678901234567,)
                with conn.cursor(row_factory=tuple_row, binary=True) as binary_cur:
                    assert binary_cur.execute(
                        "select %s::double precision", (0.12345678901234567,)
                    ).fetchone() == (0.12345678901234567,)
                if method in (None, "d2_insert"):
                    failed = runner.capture_current_form(fixture_conn, model, candidate, ids)
                else:
                    with patch.object(runner, method, side_effect=DataError(sentinel)):
                        failed = runner.capture_current_form(fixture_conn, model, candidate, ids)
                assert failed == int(bool(marker))
                assert output.getvalue().strip() == marker
                assert cur.execute(
                    "select exists(select 1 from ff_private.ff_m4_current_form_forecasts "
                    "where refresh_id=%s) as present", (refresh,),
                ).fetchone()["present"] is form_expected
                assert cur.execute(
                    "select exists(select 1 from ff_private.ff_m4_rpl_rest_context "
                    "where refresh_id=%s) as present", (refresh,),
                ).fetchone()["present"] is rest_expected
        # Claimed Vercel execution under the synthetic least-privilege runtime
        # LOGIN identity. Provisioning is in the outer rollback transaction, so
        # a separate authenticated connection cannot see the role; use verified
        # SET SESSION AUTHORIZATION on this disposable connection. This tests
        # effective and session identity (current_user=session_user=LOGIN,
        # usesuper=false) for claim, lock, D1, D2 and D3a writes, not a separate
        # login connection. The admin seeds only pre-existing model/catalog/
        # refresh prerequisites; the runtime identity creates its own lock,
        # claim, claimed D1 forecast/refresh and all runner outputs.
        claim = uuid4()
        lock_key = "ff:m4:window-cycle:executor:v1"
        output = StringIO()
        with conn.transaction(force_rollback=True):
            cur.execute(
                "create role ff_m4_ci_runtime_session login nosuperuser nocreatedb "
                "nocreaterole noreplication nobypassrls"
            )
            cur.execute("grant ff_m4_window_runtime to ff_m4_ci_runtime_session")
            day = cur.execute(
                "select displayed_day from ff_private.ff_m4_round_refresh_checks "
                "where id=%s", (refresh,),
            ).fetchone()["displayed_day"]
            catalog_id = cur.execute(
                "insert into ff_private.ff_current_rpl_catalog_observations "
                "(observed_at,rsssf_sha256,matchtv_sha256,code_sha,github_run_id,"
                "github_run_attempt,rsssf_unique_candidates,matchtv_unique_candidates,"
                "agreed_finished,agreed_scheduled,excluded,facts) "
                "values (clock_timestamp(),repeat('a',64),repeat('b',64),repeat('c',40),"
                "9928009,1,2,2,0,1,239,%s) returning id",
                (Jsonb([{
                    "round_number": 19, "home": "zenit", "away": "rubin",
                    "window_start": day.isoformat(),
                    "window_end": (day+timedelta(days=3)).isoformat(),
                    "home_goals": None, "away_goals": None,
                }]),),
            ).fetchone()["id"]
            cur.execute("set session authorization ff_m4_ci_runtime_session")
            assert cur.execute(
                "select current_user, session_user, usesuper from pg_user "
                "where usename=current_user"
            ).fetchone() == {
                "current_user": "ff_m4_ci_runtime_session",
                "session_user": "ff_m4_ci_runtime_session",
                "usesuper": False,
            }
            assert cur.execute(
                "select pg_has_role('ff_m4_ci_runtime_session',"
                "'ff_m4_window_runtime','USAGE') as usage"
            ).fetchone()["usage"] is True
            cur.execute("set extra_float_digits=0")
            cur.execute(
                "select pg_advisory_lock(hashtextextended(%s,0))", (lock_key,)
            )
            cur.execute(
                "insert into ff_private.ff_m4_window_execution_claims "
                "(request_id,origin,code_sha,project_id,deployment_id,issued_at) "
                "values (%s,'OWNER',%s,'prj_Synthetic123','dpl_Synthetic123',"
                "clock_timestamp())", (claim, "c" * 40),
            )
            claimed_anchor = cur.execute(
                """insert into ff_private.ff_m4_window_forecasts (
                     round_number,home_club_key,away_club_key,window_start,window_end,
                     model_id,revision,source_sha256,observed_at,code_sha,
                     vercel_execution_id,entry_kind,home_provider_id,away_provider_id,
                     home_win,draw,away_win,expected_home,expected_away)
                   values (19,'zenit','rubin',%s,%s,%s,1,repeat('d',64),
                     clock_timestamp(),repeat('c',40),%s,'FORECAST',
                     'synthetic-home','synthetic-rubin',%s,%s,%s,%s,%s)
                   returning id,fixture_key""",
                (day, day+timedelta(days=3), model, claim, *BASE),
            ).fetchone()
            claimed_refresh = cur.execute(
                """insert into ff_private.ff_m4_round_refresh_checks (
                     original_id,fixture_key,round_number,displayed_day,model_sha256,status,
                     source_sha256,observed_at,code_sha,vercel_execution_id)
                   values (%s,%s,19,%s,%s,'UNCHANGED_FORECAST',repeat('d',64),
                     clock_timestamp(),repeat('c',40),%s) returning id""",
                (claimed_anchor["id"], claimed_anchor["fixture_key"], day,
                 candidate.artifact_sha256, claim),
            ).fetchone()["id"]
            assert claimed_refresh and catalog_id
            execution = ClaimedExecution(claim, "c" * 40)
            with conn.transaction():
                with conn.cursor(row_factory=tuple_row, binary=True) as binary_cur:
                    assert binary_cur.execute(
                        "select %s::double precision", (0.12345678901234567,)
                    ).fetchone() == (0.12345678901234567,)
                with redirect_stdout(output):
                    with conn.cursor(row_factory=tuple_row) as store_cur:
                        stored = runner.store(
                            store_cur, WindowFixture(
                                20, "rostov", "baltika", day, day+timedelta(days=3),
                            ), model,
                            ("FORECAST", None, "synthetic-home", "synthetic-away", *BASE),
                            "d" * 64, datetime.now(UTC), execution=execution,
                        )
                    assert stored == "STORED", stored
                    failed = runner.capture_current_form(
                        fixture_conn, model, candidate, ids, execution=execution,
                    )
                assert failed == 0 and output.getvalue() == ""
            assert cur.execute(
                "select count(*) as count from ff_private.ff_m4_window_forecasts "
                "where fixture_key=%s and vercel_execution_id=%s",
                (WindowFixture(20, "rostov", "baltika",
                               day, day+timedelta(days=3)).key, claim),
            ).fetchone()["count"] == 1
            assert cur.execute(
                "select count(*) as count from ff_private.ff_m4_current_form_forecasts "
                "where refresh_id=%s and vercel_execution_id=%s",
                (claimed_refresh, claim),
            ).fetchone()["count"] == 1
            assert cur.execute(
                "select count(*) as count from ff_private.ff_m4_rpl_rest_context "
                "where refresh_id=%s and vercel_execution_id=%s",
                (claimed_refresh, claim),
            ).fetchone()["count"] == 1
            cur.execute("reset session authorization")
            assert cur.execute(
                "select current_user, session_user"
            ).fetchone() == {
                "current_user": "postgres", "session_user": "postgres",
            }
            cur.execute("select pg_advisory_unlock(hashtextextended(%s,0))", (lock_key,))
    print("M4_ACTUAL_RUNNER_DISPOSABLE_PASS")


def check_executor_lock():
    """Actual session lock spans commits; never fetch from a competing executor."""
    spec = importlib.util.spec_from_file_location(
        "window_executor_ci", Path("scripts/m4-owner-window-capture.py"),
    )
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    kwargs = dict(
        host="127.0.0.1", dbname="postgres", user="postgres",
        password=os.environ["PGPASSWORD"], sslmode="disable", connect_timeout=10,
        autocommit=True,
    )
    with psycopg.connect(**kwargs) as first, psycopg.connect(**kwargs) as second:
        assert 170000 <= first.info.server_version < 180000
        assert 170000 <= second.info.server_version < 180000

        def admitted(conn, *, extra_check):
            assert conn is first and extra_check is False
            with conn.transaction():
                assert conn.execute("select 1").fetchone() == (1,)
            # The first session has committed but continues to hold the cycle lock.
            assert runner.execute_serialized_cycle(second, extra_check=True) == "M4_WINDOW_BUSY"
            return "M4_WINDOW_PARTIAL_FAILURE"

        with patch.object(runner, "run_cycle", side_effect=admitted) as cycle:
            assert runner.execute_serialized_cycle(first, extra_check=False) == (
                "M4_WINDOW_PARTIAL_FAILURE"
            )
            cycle.assert_called_once_with(first, extra_check=False)
        with patch.object(runner, "run_cycle", side_effect=DataError("synthetic failure")):
            try:
                runner.execute_serialized_cycle(second, extra_check=True)
            except DataError:
                pass
            else:
                raise AssertionError("Expected synthetic failure")
        with patch.object(runner, "run_cycle", return_value="M4_WINDOW_CYCLE_COMPLETED_PRIVATE"):
            assert runner.execute_serialized_cycle(first, extra_check=False) == (
                "M4_WINDOW_CYCLE_COMPLETED_PRIVATE"
            )
        # Exercise the actual durable claim on an isolated CI database.
        request = VerifiedDispatch(uuid4(), "OWNER", first.execute(
            "select clock_timestamp()"
        ).fetchone()[0].astimezone(UTC))
        identity = DeploymentIdentity("c" * 40, "prj_Synthetic123", "dpl_Synthetic123")
        lock_key = "ff:m4:window-cycle:executor:v1"
        first.execute("select pg_advisory_lock(hashtextextended(%s,0))", (lock_key,))
        try:
            first.execute(
                "insert into ff_private.ff_m4_window_runtime_authorizations "
                "(enabled,code_sha,project_id,deployment_id) values (true,%s,%s,%s)",
                (identity.code_sha,identity.project_id,identity.deployment_id),
            )
        finally:
            first.execute("select pg_advisory_unlock(hashtextextended(%s,0))", (lock_key,))

        def claimed_cycle(conn, *, extra_check, execution):
            assert conn is first and extra_check
            assert execution == ClaimedExecution(request.request_id, identity.code_sha)
            # Other sessions see the committed claim before the cycle starts,
            # but cannot enter the same lock while this cycle owns it.
            assert second.execute(
                "select count(*) from ff_private.ff_m4_window_execution_claims where request_id=%s",
                (request.request_id,),
            ).fetchone() == (1,)
            assert runner.execute_serialized_cycle(
                second, dispatch=request, identity=identity,
            ) == "M4_WINDOW_BUSY"
            return "M4_WINDOW_CYCLE_COMPLETED_PRIVATE"
        with patch.object(runner, "run_cycle", side_effect=claimed_cycle) as cycle:
            assert runner.execute_serialized_cycle(
                first, dispatch=request, identity=identity,
            ) == "M4_WINDOW_CYCLE_COMPLETED_PRIVATE"
            assert runner.execute_serialized_cycle(
                second, dispatch=request, identity=identity,
            ) == "M4_WINDOW_REPLAY_REFUSED"
            cycle.assert_called_once()
    print("M4_WINDOW_EXECUTOR_LOCK_PG17_PASS")
    print("M4_WINDOW_EXECUTION_CLAIM_PG17_PASS")


def main():
    if (not __debug__ or os.environ.get("M4_DISPOSABLE_CI") != "1"
            or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("PGPASSWORD") != "ci-only-postgres-password"):
        raise RuntimeError("disposable GitHub CI service required")
    check_executor_lock()
    with psycopg.connect(
        host="127.0.0.1", dbname="postgres", user="postgres",
        password=os.environ["PGPASSWORD"], sslmode="disable", connect_timeout=10,
        row_factory=dict_row,
    ) as conn:
        assert 170000 <= conn.info.server_version < 180000
        with conn.transaction(force_rollback=True), conn.cursor() as cur:
            # Disposable rollback-only provisioning and synthetic runtime
            # LOGIN member for the actual-runner privilege path.
            cur.execute(Path("database/provisioning/m4_window_runtime.sql").read_text())
            cur.execute(
                "create role ff_m4_ci_runtime_login login nosuperuser nocreatedb "
                "nocreaterole noreplication nobypassrls"
            )
            cur.execute("grant ff_m4_window_runtime to ff_m4_ci_runtime_login")
            table = "ff_private.ff_m4_current_form_forecasts"
            assert cur.execute(
                "select relrowsecurity and relforcerowsecurity as forced "
                "from pg_class where oid=%s::regclass", (table,),
            ).fetchone()["forced"]
            for role in ("anon", "authenticated", "service_role"):
                for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE",
                                  "REFERENCES", "TRIGGER"):
                    assert not cur.execute(
                        "select has_table_privilege(%s,%s,%s) allowed",
                        (role, table, privilege),
                    ).fetchone()["allowed"]
            rest_table = "ff_private.ff_m4_rpl_rest_context"
            assert cur.execute(
                "select relrowsecurity and relforcerowsecurity as forced "
                "from pg_class where oid=%s::regclass", (rest_table,),
            ).fetchone()["forced"]
            for role in ("anon", "authenticated", "service_role"):
                assert not cur.execute(
                    "select has_table_privilege(%s,%s,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE') "
                    "or has_any_column_privilege(%s,%s,'SELECT,INSERT,UPDATE') as allowed",
                    (role, rest_table, role, rest_table),
                ).fetchone()["allowed"]
            assert all(row["scored"] == 0 for row in totals(cur).values())
            today = datetime.now(MSK).date()
            day = max(date(2027, 2, 26), today+timedelta(days=2))
            if today < date(2026, 7, 2) or day+timedelta(days=4) >= date(2027, 7, 1):
                print("M4_CURRENT_FORM_STRUCTURE_PASS_OUTSIDE_SEASON")
                return

            candidate = synthetic_candidate()
            artifact = candidate.artifact_bytes
            digest = candidate.artifact_sha256
            model = cur.execute(
                """insert into ff_private.ff_m4_candidate_models (
                     model_version,training_scope,training_matches,distinct_clubs,
                     source_manifest_sha256,eligible_rows_sha256,model_sha256,model_bytes,
                     code_sha,github_run_id)
                   values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',
                     1673,26,repeat('a',64),repeat('b',64),%s,%s,repeat('c',40),9928001)
                   returning id""", (digest, artifact),
            ).fetchone()["id"]
            anchor = cur.execute(
                """insert into ff_private.ff_m4_window_forecasts (
                     round_number,home_club_key,away_club_key,window_start,window_end,model_id,
                     revision,source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,
                     entry_kind,home_provider_id,away_provider_id,
                     home_win,draw,away_win,expected_home,expected_away)
                   values (18,'zenit','akron',%s,%s,%s,1,repeat('d',64),clock_timestamp(),
                     repeat('c',40),9928002,1,'FORECAST','synthetic-home','synthetic-away',
                     %s,%s,%s,%s,%s) returning id,fixture_key""",
                (day, day+timedelta(days=3), model, *BASE),
            ).fetchone()
            refresh = cur.execute(
                """insert into ff_private.ff_m4_round_refresh_checks (
                     original_id,fixture_key,round_number,displayed_day,model_sha256,status,
                     source_sha256,observed_at,code_sha,github_run_id,github_run_attempt)
                   values (%s,%s,18,%s,%s,'UNCHANGED_FORECAST',repeat('d',64),
                     clock_timestamp(),repeat('c',40),9928002,1) returning id""",
                (anchor["id"], anchor["fixture_key"], day, digest),
            ).fetchone()["id"]
            played = {
                "round_number": 10, "home": "zenit", "away": "rubin",
                "window_start": (today-timedelta(days=1)).isoformat(),
                "window_end": (today-timedelta(days=1)).isoformat(),
                "home_goals": 2, "away_goals": 1,
            }
            scheduled = {
                "round_number": 18, "home": "zenit", "away": "akron",
                "window_start": day.isoformat(),
                "window_end": (day+timedelta(days=3)).isoformat(),
                "home_goals": None, "away_goals": None,
            }
            catalog = cur.execute(
                """insert into ff_private.ff_current_rpl_catalog_observations (
                     observed_at,rsssf_sha256,matchtv_sha256,code_sha,
                     github_run_id,github_run_attempt,
                     rsssf_unique_candidates,matchtv_unique_candidates,
                     agreed_finished,agreed_scheduled,excluded,facts)
                   values (clock_timestamp(),repeat('a',64),repeat('b',64),repeat('c',40),
                     9928003,1,2,2,1,1,238,%s) returning id""",
                (Jsonb([played, scheduled]),),
            ).fetchone()["id"]
            check_real_runner(conn, cur, model, candidate, refresh)
            refuse(conn, lambda: capture(
                cur, anchor, refresh, catalog, digest,
                source_cut=datetime.now(UTC)+timedelta(hours=1),
            ), "fresh unchanged original recheck")
            refuse(conn, lambda: capture(
                cur, anchor, refresh, "00000000-0000-4000-8000-000000000001", digest,
            ), "latest primary catalog mismatch")
            first = capture(cur, anchor, refresh, catalog, digest)
            assert first["committed_at"] > datetime(2026, 7, 1, tzinfo=UTC)
            refuse(conn, lambda: capture(
                cur, anchor, refresh, catalog, digest, revision=2, previous=first["id"],
            ), "unchanged probabilities")
            refuse(conn, lambda: cur.execute(
                "update ff_private.ff_m4_current_form_forecasts set revision=revision where id=%s",
                (first["id"],),
            ), "append-only")
            refuse(conn, lambda: cur.execute(
                "delete from ff_private.ff_m4_current_form_forecasts where id=%s", (first["id"],),
            ), "append-only")
            refuse(conn, lambda: cur.execute(
                "truncate ff_private.ff_m4_current_form_forecasts",
            ), "append-only")
            # D3a shares this same synthetic immutable recheck and primary catalog.
            for row in cur.execute(REST_REPORT).fetchall():
                assert row["rechecks"] == 1 and row["not_captured"] == 1
                assert row["captured"] == row["neither_known"] == 0
            end = day+timedelta(days=3)
            last = today-timedelta(days=1)
            refuse(conn, lambda: rest_capture(
                cur, refresh, catalog, day, end, home=last,
            ), "claimed gap lacks complete calendar evidence")
            refuse(conn, lambda: rest_capture(
                cur, refresh, catalog, day, end, source_cut=datetime.now(UTC)+timedelta(hours=1),
            ), "fresh original recheck")
            with conn.transaction(force_rollback=True):
                unknown = rest_capture(cur, refresh, catalog, day, end)
                assert unknown["home_previous_day"] is None and unknown["away_previous_day"] is None
                for row in cur.execute(REST_REPORT).fetchall():
                    assert row["captured"] == row["neither_known"] == 1
                    assert row["not_captured"] == row["both_known"] == row["one_known"] == 0
            # One complete directed club calendar; the opponent remains incomplete.
            pairs = [(h, a) for other in sorted(CLUBS-{"zenit"})
                     for h, a in (("zenit", other), (other, "zenit"))
                     if (h, a) != ("zenit", "akron")]
            full_club = [scheduled]
            for (h, a), n in zip(pairs, (n for n in range(1, 31) if n != 18), strict=True):
                prior = (h, a) == ("zenit", "rubin")
                fact_day = last if prior else end+timedelta(days=1)
                full_club.append({
                    "round_number": n, "home": h, "away": a,
                    "window_start": fact_day.isoformat(), "window_end": fact_day.isoformat(),
                    "home_goals": 2 if prior else None, "away_goals": 1 if prior else None,
                })
            newer = cur.execute(
                """insert into ff_private.ff_current_rpl_catalog_observations (
                     observed_at,rsssf_sha256,matchtv_sha256,code_sha,
                     github_run_id,github_run_attempt,
                     rsssf_unique_candidates,matchtv_unique_candidates,
                     agreed_finished,agreed_scheduled,excluded,facts)
                   values (clock_timestamp(),repeat('a',64),repeat('b',64),repeat('c',40),
                     9929003,1,30,30,1,29,210,%s) returning id""",
                (Jsonb(full_club),),
            ).fetchone()["id"]
            refuse(conn, lambda: rest_capture(
                cur, refresh, catalog, day, end,
            ), "latest primary catalog mismatch")
            # A conflicting prior observation for another pair invalidates a
            # claimed gap. Synthetic adversarial result is rollback-only.
            with conn.transaction(force_rollback=True):
                other = cur.execute(
                    """insert into ff_private.ff_m4_window_forecasts (
                         round_number,home_club_key,away_club_key,window_start,window_end,model_id,
                         revision,source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,
                         entry_kind,home_provider_id,away_provider_id,
                         home_win,draw,away_win,expected_home,expected_away)
                       values (19,'zenit','rubin',%s,%s,%s,1,repeat('d',64),clock_timestamp(),
                         repeat('c',40),9929004,1,'FORECAST','synthetic-home','synthetic-rubin',
                         %s,%s,%s,%s,%s) returning id,fixture_key""",
                    (day, end, model, *BASE),
                ).fetchone()
                cur.execute("alter table ff_private.ff_m4_window_result_revisions "
                            "disable trigger ff_m4_window_result_clock")
                cur.execute(
                    """insert into ff_private.ff_m4_window_result_revisions (
                         window_forecast_id,fixture_key,revision,result_day,state,reason,
                         matchtv_sha256,matchtv_observed_at,code_sha,github_run_id,github_run_attempt)
                       values (%s,%s,1,%s,'UNRESOLVED','CALENDAR_AMBIGUITY',
                         repeat('f',64),clock_timestamp(),repeat('c',40),9929004,1)""",
                    (other["id"], other["fixture_key"], max(today,date(2027,1,1))),
                )
                cur.execute("alter table ff_private.ff_m4_window_result_revisions "
                            "enable trigger ff_m4_window_result_clock")
                refuse(conn, lambda: rest_capture(
                    cur, refresh, newer, day, end, home=last,
                ), "conflicting result evidence")
            known = rest_capture(cur, refresh, newer, day, end, home=last)
            assert known["committed_at"] > datetime(2026, 7, 1, tzinfo=UTC)
            assert known["home_previous_day"] == last and known["away_previous_day"] is None
            for row in cur.execute(REST_REPORT).fetchall():
                assert row["rechecks"] == row["distinct_fixtures"] == row["captured"] == 1
                assert row["known_home"] == row["one_known"] == 1
                assert row["known_away"] == row["both_known"] == row["neither_known"] == 0
                assert row["not_captured"] == 0
            refuse(conn, lambda: rest_capture(
                cur, refresh, newer, day, end, home=last,
            ), "duplicate key")
            for mutation in (
                "update ff_private.ff_m4_rpl_rest_context set window_start=window_start",
                "delete from ff_private.ff_m4_rpl_rest_context",
                "truncate ff_private.ff_m4_rpl_rest_context",
            ):
                refuse(conn, lambda: cur.execute(mutation), "append-only")
            before = totals(cur)
            assert set(before) == {"FIRST", "LATEST", "LATEST_VS_FIRST"}
            for stage, row in before.items():
                assert row["captured"] == (0 if stage == "LATEST_VS_FIRST" else 1)
                assert row["scored"] == 0 and row["challenger_ll"] is None
            # A second prospective day is simulated only in the disposable
            # rollback fixture; actual production clocks remain immutable.
            second_at = first["committed_at"] + timedelta(days=1)
            cur.execute("alter table ff_private.ff_m4_round_refresh_checks "
                        "disable trigger ff_m4_round_refresh_clock")
            refresh2 = cur.execute(
                """insert into ff_private.ff_m4_round_refresh_checks (
                     original_id,fixture_key,round_number,displayed_day,model_sha256,status,
                     source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,
                     checked_at,check_day)
                   values (%s,%s,18,%s,%s,'UNCHANGED_FORECAST',repeat('d',64),
                     %s,repeat('c',40),9928006,1,%s,%s) returning id""",
                (anchor["id"], anchor["fixture_key"], day, digest, second_at,
                 second_at, second_at.astimezone(MSK).date()),
            ).fetchone()["id"]
            cur.execute("alter table ff_private.ff_m4_round_refresh_checks "
                        "enable trigger ff_m4_round_refresh_clock")
            cur.execute("alter table ff_private.ff_m4_current_form_forecasts "
                        "disable trigger ff_m4_current_form_clock")
            cur.execute(
                """insert into ff_private.ff_m4_current_form_forecasts (
                     original_id,refresh_id,catalog_id,fixture_key,revision,previous_id,
                     model_sha256,source_cut_at,input_sha256,home_win,draw,away_win,
                     expected_home,expected_away,committed_at)
                   values (%s,%s,%s,%s,2,%s,%s,%s,repeat('f',64),.7,.2,.1,1.5,.6,%s)""",
                (anchor["id"], refresh2, catalog, anchor["fixture_key"], first["id"],
                 digest, second_at, second_at),
            )
            cur.execute("alter table ff_private.ff_m4_current_form_forecasts "
                        "enable trigger ff_m4_current_form_clock")
            paired = totals(cur)["LATEST_VS_FIRST"]
            assert paired["captured"] == 1 and paired["pending"] == 1
            assert paired["scored"] == 0 and paired["challenger_ll"] is None
            # Existing clock guard is tested separately. Synthetic future scores
            # are admitted only in this isolated rollback-only CI database.
            cur.execute("alter table ff_private.ff_m4_window_result_revisions "
                        "disable trigger ff_m4_window_result_clock")
            kickoff = datetime.combine(day, time(18), MSK).astimezone(UTC)
            observed = kickoff+timedelta(hours=16)
            outcome = cur.execute(
                """insert into ff_private.ff_m4_window_result_revisions (
                     window_forecast_id,fixture_key,revision,result_day,state,reason,
                     source_match_id,reported_kickoff_at,home_goals,away_goals,matchtv_sha256,
                     openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
                     code_sha,github_run_id,github_run_attempt,committed_at)
                   values (%s,%s,1,%s,'AGREED','PROVIDER_AGREEMENT','synthetic-form-result',
                     %s,2,1,repeat('d',64),repeat('e',64),%s,%s,repeat('c',40),9928004,1,%s)
                   returning id""",
                (anchor["id"], anchor["fixture_key"], day, kickoff, observed, observed, observed),
            ).fetchone()["id"]
            scored = totals(cur)
            for stage, before_p, after_p, before_b, after_b, before_r, after_r in (
                ("FIRST", .5, .6, .38, .245, .29, .1825),
                ("LATEST", .5, .7, .38, .14, .29, .10),
                ("LATEST_VS_FIRST", .6, .7, .245, .14, .1825, .10),
            ):
                row = scored[stage]
                assert row["scored"] == 1
                assert isclose(row["paired_ll_gain"], log(after_p/before_p))
                assert isclose(row["baseline_brier"], before_b)
                assert isclose(row["challenger_brier"], after_b)
                assert isclose(row["baseline_rps"], before_r)
                assert isclose(row["challenger_rps"], after_r)
                assert row["paired_gain_approx_95pct_halfwidth"] is None
            cur.execute(
                """insert into ff_private.ff_m4_window_result_revisions (
                     window_forecast_id,fixture_key,revision,previous_id,result_day,state,reason,
                     matchtv_sha256,matchtv_observed_at,code_sha,github_run_id,
                     github_run_attempt,committed_at)
                   values (%s,%s,2,%s,%s,'UNRESOLVED','CALENDAR_AMBIGUITY',
                     repeat('f',64),%s,repeat('c',40),9928004,2,%s)""",
                (anchor["id"], anchor["fixture_key"], outcome, day,
                 observed+timedelta(hours=1), observed+timedelta(hours=1)),
            )
            for row in totals(cur).values():
                assert row["scored"] == 0 and row["unresolved"] == 1
                assert row["challenger_ll"] is None
            cur.execute("alter table ff_private.ff_m4_window_result_revisions "
                        "enable trigger ff_m4_window_result_clock")
            assert cur.execute(
                """select home_win,draw,away_win,expected_home,expected_away
                   from ff_private.ff_m4_window_forecasts where id=%s""", (anchor["id"],),
            ).fetchone() == dict(zip(
                ("home_win", "draw", "away_win", "expected_home", "expected_away"),
                BASE, strict=True,
            ))
    print("M4_CURRENT_FORM_PG17_PASS")
    print("M4_RPL_REST_CONTEXT_PG17_PASS")


if __name__ == "__main__":
    main()


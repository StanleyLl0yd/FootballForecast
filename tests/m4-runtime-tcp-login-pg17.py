"""Disposable PG17 real TCP LOGIN qualification for the M4 runtime role.

Never uses SET ROLE or SET SESSION AUTHORIZATION on tested LOGIN sessions.
All fixtures are synthetic; database and cluster roles are removed at exit.
"""
import hmac
import importlib.util
import json
import os
import re
import secrets
import sys
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import psycopg
from football_forecast.research.m4_current_form_source import CLUBS
from football_forecast.research.m4_future_rpl_independent import MATCHTV_NAMES
from football_forecast.research.m4_private_candidate import PrivateCandidate
from football_forecast.research.m4_window_calendar import (
    planned_window,
    scheduled_displays,
)
from football_forecast.research.m4_window_dispatch import (
    DOMAIN,
    VerifiedDispatch,
    verify_dispatch,
)
from football_forecast.research.m4_window_execution import DeploymentIdentity
from psycopg import sql
from psycopg.types.json import Jsonb

TEST_DB = "m4_tcp_login_ci"
LOCK_KEY = "ff:m4:window-cycle:executor:v1"
ROLE_PREFIX = "ff_m4_ci_tcp_"
DAY = date(2027, 2, 26)
WINDOW_END = DAY + timedelta(days=3)
REPO = Path(__file__).resolve().parents[1]
STAGE = "safety"
_OPEN = []
_CREATED_ROLES = set()


def _admin(host, port, password, dbname="postgres"):
    return psycopg.connect(
        host=host, port=port, user="postgres", dbname=dbname, password=password,
        sslmode="disable", connect_timeout=10, autocommit=True,
    )


def _login(host, port, role, password):
    conn = psycopg.connect(
        host=host, port=port, user=role, password=password, dbname=TEST_DB,
        sslmode="disable", connect_timeout=10, autocommit=True,
    )
    _OPEN.append(conn)
    row = conn.execute(
        "select current_user, session_user, "
        "(select usename from pg_user where usename=session_user), "
        "(select usesuper from pg_user where usename=session_user)"
    ).fetchone()
    assert row == (role, role, role, False), "TCP LOGIN session identity mismatch"
    return conn


def _guard(host, port, password):
    assert __debug__ and os.environ.get("M4_DISPOSABLE_CI") == "1"
    assert host in {"127.0.0.1", "localhost"}
    assert re.fullmatch(r"[0-9]{1,5}", port or "") and 1 <= int(port) <= 65535
    assert password


def _apply_chain(host, port, password):
    with _admin(host, port, password) as admin:
        admin.execute(f"drop database if exists {TEST_DB} with (force)")
        for role in ("ff_m4_window_runtime", "ff_m4_ci_runtime_provisioner"):
            admin.execute(
                sql.SQL("drop role if exists {}").format(sql.Identifier(role))
            )
        admin.execute(f"create database {TEST_DB} encoding 'UTF8' template template0")
    with _admin(host, port, password, TEST_DB) as conn:
        stub = REPO / "database/tests/fixtures/m4_upgrade_base_stub.sql"
        with conn.transaction():
            conn.execute(stub.read_text(encoding="utf-8"))
        migrations = sorted(
            path for path in (REPO / "database/migrations").glob("*.sql")
            if path.name[:4].isdigit() and int(path.name[:4]) <= 31
        )
        assert migrations and migrations[-1].name.startswith("0031_")
        for path in migrations:
            with conn.transaction():
                conn.execute(path.read_text(encoding="utf-8"))
        with conn.transaction():
            provisioner = (
                REPO / "database/tests/fixtures/m4_runtime_provisioner.sql"
            ).read_text(encoding="utf-8")
            runtime = (REPO / "database/provisioning/m4_window_runtime.sql").read_text(
                encoding="utf-8"
            )
            conn.execute(provisioner + "\n" + runtime)
            conn.execute("reset role")


def _drop_cluster_roles(host, port, password):
    roles = sorted(
        _CREATED_ROLES | {"ff_m4_window_runtime", "ff_m4_ci_runtime_provisioner"}
    )
    with _admin(host, port, password) as admin:
        for role in roles:
            assert re.fullmatch(r"[a-z0-9_]+", role)
            admin.execute(sql.SQL("drop role if exists {}").format(sql.Identifier(role)))
        extra = admin.execute(
            "select rolname from pg_roles where rolname like %s", (ROLE_PREFIX + "%",)
        ).fetchall()
        for (role,) in extra:
            assert re.fullmatch(r"[a-z0-9_]+", role)
            admin.execute(sql.SQL("drop role if exists {}").format(sql.Identifier(role)))


def _cleanup(host, port, password):
    for conn in reversed(_OPEN):
        if not conn.closed:
            conn.close()
    _OPEN.clear()
    with _admin(host, port, password) as admin:
        admin.execute(f"drop database if exists {TEST_DB} with (force)")
    _drop_cluster_roles(host, port, password)
    with _admin(host, port, password) as admin:
        leftover = admin.execute(
            "select rolname from pg_roles where rolname like %s or rolname in "
            "('ff_m4_window_runtime','ff_m4_ci_runtime_provisioner')",
            (ROLE_PREFIX + "%",),
        ).fetchall()
        assert leftover == [], "leftover cluster roles remain"
        present = admin.execute(
            "select 1 from pg_database where datname=%s", (TEST_DB,)
        ).fetchone()
        assert present is None, "disposable database still present"


def _refused(fn, states=("42501", "P0001")):
    try:
        fn()
    except psycopg.Error as exc:
        code = exc.sqlstate or ""
        assert code in states, f"unexpected SQLSTATE {code[:2]}"
        return code
    raise AssertionError("expected database refusal did not occur")


def _synthetic_model():
    ids_map = {slug: f"team_syn_{i:03d}" for i, slug in enumerate(sorted(CLUBS))}
    teams = [
        [ids_map[slug], 50 + i, 48, 62, 56, 44, 60]
        for i, slug in enumerate(sorted(CLUBS))
    ]
    payload = {
        "schema": 1, "version": "m4-team-poisson-shrink12-shadow-v1",
        "trainingMatches": 1673, "distinctClubs": 26, "leagueHome": 1.4, "leagueAway": 1.1,
        "publicForecastsAuthorized": False, "productionApproved": False,
        "holdout2025_26Read": False, "teams": teams,
    }
    raw = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    candidate = PrivateCandidate(
        raw, sha256(raw).hexdigest(), "a" * 64, "b" * 64, 1673, 26
    )
    return candidate, ids_map


def _target_rows():
    clubs = sorted(CLUBS)
    chosen = [("zenit", "akron"), ("rubin", "rostov")]
    rest = [c for c in clubs if c not in {"zenit", "akron", "rubin", "rostov"}]
    pairs = chosen + [(rest[i], rest[i + 1]) for i in range(0, len(rest), 2)]
    return pairs


def _catalog_facts(target_rows):
    played_day = date(2026, 11, 6)
    facts = []
    clubs = sorted(CLUBS)
    for round_no, day_offset, flip in ((1, 0, False), (2, 7, True)):
        for i in range(0, 16, 2):
            h, a = clubs[i], clubs[i + 1]
            if round_no == 2 and {h, a} & {"rostov", "rubin"}:
                continue
            if flip:
                h, a = a, h
            d = played_day + timedelta(days=day_offset)
            facts.append({
                "round_number": round_no, "home": h, "away": a,
                "window_start": d.isoformat(), "window_end": d.isoformat(),
                "home_goals": 2, "away_goals": 1,
            })
    for h, a in target_rows:
        facts.append({
            "round_number": 18, "home": h, "away": a,
            "window_start": DAY.isoformat(), "window_end": WINDOW_END.isoformat(),
            "home_goals": None, "away_goals": None,
        })
    return facts


def _calendar_html(target_rows):
    stamp = "26 февраля пятница"
    parts = [f"<p>Тур 18 {stamp}"]
    parts += [f"{MATCHTV_NAMES[h]} {MATCHTV_NAMES[a]} TBA" for h, a in target_rows]
    parts.append("</p>")
    return " ".join(parts).encode("utf-8")


def _seed_anchors(admin, ids_map, code_sha):
    clubs = sorted(CLUBS)
    now = datetime.now(UTC) - timedelta(minutes=5)
    for idx in range(0, 16, 2):
        home, away = clubs[idx], clubs[idx + 1]
        hid, aid = ids_map[home], ids_map[away]
        fkey = f"rpl-syn{idx}-anchor"
        mapping_sha = sha256(
            f"{fkey}\nmatch-syn-{idx}\n{home}\n{hid}\n{away}\n{aid}\n".encode()
        ).hexdigest()
        jwt_s = f"synthetic-source-token-{idx}-" + "s" * 480
        jwt_k = f"synthetic-kickoff-token-{idx}-" + "k" * 480
        sha_s = sha256(jwt_s.encode()).hexdigest()
        sha_k = sha256(jwt_k.encode()).hexdigest()
        cap_id = admin.execute(
            """insert into ff_private.ff_m4_future_captures
               (fixture_key,competition,season,home_club_key,away_club_key,
                kickoff_at,status,revision_kind,source_revision_sha256,
                kickoff_evidence_sha256,team_mapping_sha256,source_issuer,
                kickoff_issuer,source_mac_sha256,kickoff_mac_sha256,
                source_observed_at,kickoff_observed_at)
               values (%s,'RPL','2026/27',%s,%s,%s,'scheduled','none',%s,%s,%s,
                       'openfoot','matchtv',%s,%s,%s,%s) returning id""",
            (fkey, home, away, datetime(2027, 2, 20, 18, tzinfo=UTC),
             sha256(f"rev-{idx}".encode()).hexdigest(),
             sha256(f"kick-{idx}".encode()).hexdigest(),
             mapping_sha, sha_s, sha_k, now, now + timedelta(seconds=5)),
        ).fetchone()[0]
        admin.execute(
            """insert into ff_private.ff_m4_time_proofs (
               capture_id,github_run_id,github_run_attempt,code_sha,
               source_match_id,home_provider_team_id,away_provider_team_id,
               source_oidc_jwt,kickoff_oidc_jwt,source_jwk,kickoff_jwk,
               source_token_sha256,kickoff_token_sha256,source_issued_at,kickoff_issued_at
               ) values (%s,%s,1,%s,%s,%s,%s,%s,%s,'{"kty":"RSA"}'::jsonb,
                         '{"kty":"RSA"}'::jsonb,%s,%s,%s,%s)""",
            (cap_id, 991000000 + idx, code_sha, f"match-syn-{idx}", hid, aid,
             jwt_s, jwt_k, sha_s, sha_k, now, now + timedelta(seconds=5)),
        )


def _seed_catalog(admin, facts, code_sha):
    finished = sum(1 for f in facts if f["home_goals"] is not None)
    scheduled = len(facts) - finished
    admin.execute(
        """insert into ff_private.ff_current_rpl_catalog_observations (
           observed_at,rsssf_sha256,matchtv_sha256,code_sha,github_run_id,github_run_attempt,
           rsssf_unique_candidates,matchtv_unique_candidates,agreed_finished,
           agreed_scheduled,excluded,facts)
           values (%s,%s,%s,%s,%s,1,%s,%s,%s,%s,%s,%s)""",
        (datetime.now(UTC) - timedelta(minutes=1), "a" * 64, "b" * 64, code_sha, 991099901,
         len(facts), len(facts), finished, scheduled, 240 - len(facts), Jsonb(facts)),
    )


def _main():
    global STAGE
    host = os.environ.get("PGHOST", "127.0.0.1")
    port = os.environ.get("PGPORT", "5432")
    password = os.environ["PGPASSWORD"]
    _guard(host, port, password)
    try:
        STAGE = "migrate"
        _apply_chain(host, port, password)
        candidate, ids_map = _synthetic_model()
        code_sha = "c" * 40
        project_id = "prj_Synthetic123"
        deployment_id = "dpl_Synthetic123"
        target_rows = _target_rows()
        raw = _calendar_html(target_rows)
        displays = scheduled_displays(raw, datetime.now(UTC))
        fixtures = [planned_window(d) for d in displays if d.round_number == 18]
        assert len(fixtures) == 8, "expected 8 round-18 fixtures"
        facts = _catalog_facts(target_rows)

        with _admin(host, port, password, TEST_DB) as admin:
            STAGE = "seed"
            admin.execute(
                """insert into ff_private.ff_m4_candidate_models
                   (model_version,training_scope,training_matches,distinct_clubs,
                    source_manifest_sha256,eligible_rows_sha256,model_sha256,model_bytes,
                    code_sha,github_run_id)
                   values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',
                           1673,26,%s,%s,%s,%s,%s,991099001)""",
                (candidate.source_manifest_sha256, candidate.eligible_rows_sha256,
                 candidate.artifact_sha256, candidate.artifact_bytes, code_sha),
            )
            model_id = admin.execute(
                "select id from ff_private.ff_m4_candidate_models where model_sha256=%s",
                (candidate.artifact_sha256,),
            ).fetchone()[0]
            _seed_anchors(admin, ids_map, code_sha)
            _seed_catalog(admin, facts, code_sha)

            STAGE = "roles"
            member_role = ROLE_PREFIX + "member"
            outsider_role = ROLE_PREFIX + "outsider"
            member_pw = secrets.token_urlsafe(24)
            outsider_pw = secrets.token_urlsafe(24)
            for role, pw in ((member_role, member_pw), (outsider_role, outsider_pw)):
                _CREATED_ROLES.add(role)
                admin.execute(
                    sql.SQL(
                        "create role {} login password {} nosuperuser nocreatedb "
                        "nocreaterole inherit noreplication nobypassrls"
                    ).format(sql.Identifier(role), sql.Literal(pw))
                )
            admin.execute(
                sql.SQL("grant ff_m4_window_runtime to {}").format(
                    sql.Identifier(member_role)
                )
            )
            admin.execute(sql.SQL(
                "grant usage on schema ff_private to {}"
            ).format(sql.Identifier(outsider_role)))
            admin.execute(sql.SQL(
                "grant execute on function ff_private.ff_m4_window_runtime_writer() to {}"
            ).format(sql.Identifier(outsider_role)))

        STAGE = "positive_tcp_login"
        conn1 = _login(host, port, member_role, member_pw)
        conn1.execute("set extra_float_digits=0")
        r = conn1.execute(
            "select current_user, session_user, usesuper, "
            "pg_has_role(current_user,'ff_m4_window_runtime','USAGE'), "
            "ff_private.ff_m4_window_runtime_writer() from pg_user where usename=current_user"
        ).fetchone()
        assert r == (member_role, member_role, False, True, True), "member flags mismatch"

        STAGE = "negative_tcp_login"
        conn_out = _login(host, port, outsider_role, outsider_pw)
        assert conn_out.execute(
            "select ff_private.ff_m4_window_runtime_writer()"
        ).fetchone() == (False,)
        _refused(
            lambda: conn_out.execute(
                "select id from ff_private.ff_m4_window_forecasts limit 1"
            ).fetchall(),
            ("42501",),
        )

        STAGE = "acl"
        conn1.execute("select capture_id from ff_private.ff_m4_time_proofs limit 1")
        _refused(
            lambda: conn1.execute(
                "select source_oidc_jwt from ff_private.ff_m4_time_proofs limit 1"
            ).fetchall(), ("42501",),
        )
        _refused(
            lambda: conn1.execute(
                "update ff_private.ff_m4_window_forecasts set revision=revision"
            ), ("42501",),
        )
        _refused(
            lambda: conn1.execute("delete from ff_private.ff_m4_window_forecasts"),
            ("42501",),
        )
        _refused(
            lambda: conn1.execute(
                """insert into ff_private.ff_m4_window_forecasts (
                   round_number,home_club_key,away_club_key,window_start,window_end,
                   model_id,revision,source_sha256,observed_at,github_run_id,github_run_attempt,
                   entry_kind,abstention_reason)
                   values (18,'zenit','akron',%s,%s,%s,1,%s,clock_timestamp(),1,1,
                           'ABSTAIN','UNKNOWN_MODEL_CLUB_ID')""",
                (DAY, WINDOW_END, model_id, "d" * 64),
            ), ("42501",),
        )
        _refused(
            lambda: conn1.execute(
                "insert into ff_private.ff_m4_window_runtime_authorizations(enabled) values (false)"
            ), ("42501",),
        )

        STAGE = "authorize"
        with _admin(host, port, password, TEST_DB) as admin_lock:
            admin_lock.execute(
                f"select pg_advisory_lock(hashtextextended('{LOCK_KEY}',0))"
            )
            activation_id = admin_lock.execute(
                """insert into ff_private.ff_m4_window_runtime_authorizations
                   (enabled,code_sha,project_id,deployment_id) values (true,%s,%s,%s)
                   returning activation_id""",
                (code_sha, project_id, deployment_id),
            ).fetchone()[0]
            admin_lock.execute(
                f"select pg_advisory_unlock(hashtextextended('{LOCK_KEY}',0))"
            )

        STAGE = "lifecycle"
        spec = importlib.util.spec_from_file_location(
            "m4_tcp_login_runner_ci", REPO / "scripts/m4-owner-window-capture.py"
        )
        assert spec is not None and spec.loader is not None
        runner = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = runner
        spec.loader.exec_module(runner)
        scheduler_key = b"t" * 32
        owner_key = b"o" * 32
        stamp = int(datetime.now(UTC).timestamp())
        req_id = str(uuid4())
        body = json.dumps({
            "version": 1, "origin": "SCHEDULE", "request_id": req_id,
            "issued_at": stamp, "purpose": "WINDOW_CAPTURE",
        }).encode()
        sig = hmac.digest(
            scheduler_key, DOMAIN + f"SCHEDULE\n{req_id}\n{stamp}".encode(), "sha256"
        ).hex()
        verified = verify_dispatch(
            body, sig, owner_key=owner_key, scheduler_key=scheduler_key,
            now=datetime.now(UTC),
        )
        assert isinstance(verified, VerifiedDispatch) and verified.extra_check is False
        identity = DeploymentIdentity(code_sha, project_id, deployment_id)
        real_sealed = runner.sealed_candidate_from_row
        real_model_loader = runner.private_model_and_ids

        def _sealed(row):
            if row[7] == candidate.artifact_sha256:
                return str(row[0]), candidate
            return real_sealed(row)

        def _proxy_model_and_ids(cur):
            class _Cur:
                def __init__(self):
                    self._last = None

                def execute(self, query, params=None):
                    self._last = cur.execute(query, params)
                    return self

                def fetchone(self):
                    return self._last.fetchone()

                def fetchall(self):
                    return self._last.fetchall()

            with patch.object(runner, "FROZEN_MODEL_SHA256", candidate.artifact_sha256):
                return real_model_loader(_Cur())

        with (
            patch.object(runner, "fetch_calendar", return_value=(raw, datetime.now(UTC))),
            patch.object(runner, "private_model_and_ids", side_effect=_proxy_model_and_ids),
            patch.object(runner, "sealed_candidate_from_row", side_effect=_sealed),
        ):
            result = runner.execute_serialized_cycle(
                conn1, dispatch=verified, identity=identity
            )
        assert result == "M4_WINDOW_CYCLE_COMPLETED_PRIVATE", "cycle did not complete"

        with _admin(host, port, password, TEST_DB) as admin:
            pid1 = conn1.execute("select pg_backend_pid()").fetchone()[0]
            claim_row = admin.execute(
                """select backend_pid, activation_id
                   from ff_private.ff_m4_window_execution_claims where request_id=%s""",
                (verified.request_id,),
            ).fetchone()
            assert claim_row == (pid1, activation_id), "claim binding mismatch"
            d1_total, d1_claimed, d1_null_gh = admin.execute(
                """select count(*), count(vercel_execution_id),
                          count(*) filter (
                            where github_run_id is null and github_run_attempt is null)
                   from ff_private.ff_m4_window_forecasts where vercel_execution_id=%s""",
                (verified.request_id,),
            ).fetchone()
            assert d1_total == 8 and d1_claimed == 8 and d1_null_gh == 8, "D1 count mismatch"
            ref_total, ref_null_gh, ref_unchanged = admin.execute(
                """select count(*),
                          count(*) filter (
                            where github_run_id is null and github_run_attempt is null),
                          count(*) filter (where status='UNCHANGED_FORECAST')
                   from ff_private.ff_m4_round_refresh_checks where vercel_execution_id=%s""",
                (verified.request_id,),
            ).fetchone()
            assert ref_total == 8 and ref_null_gh == 8 and ref_unchanged == 8, "refresh mismatch"
            d2_cnt = admin.execute(
                """select count(*) from ff_private.ff_m4_current_form_forecasts c
                   join ff_private.ff_m4_round_refresh_checks r on r.id=c.refresh_id
                   where c.vercel_execution_id=%s and r.vercel_execution_id=%s""",
                (verified.request_id, verified.request_id),
            ).fetchone()[0]
            d3_cnt = admin.execute(
                """select count(*) from ff_private.ff_m4_rpl_rest_context x
                   join ff_private.ff_m4_round_refresh_checks r on r.id=x.refresh_id
                   where x.vercel_execution_id=%s and r.vercel_execution_id=%s""",
                (verified.request_id, verified.request_id),
            ).fetchone()[0]
            assert d2_cnt == 8, "D2 count mismatch"
            assert d3_cnt == 8, "D3a count mismatch"
            assert admin.execute(
                "select count(*) from ff_private.ff_m4_window_execution_claims"
            ).fetchone()[0] == 1

            refresh_row = admin.execute(
                """select r.id,r.original_id from ff_private.ff_m4_round_refresh_checks r
                   where r.vercel_execution_id=%s and r.status='UNCHANGED_FORECAST'
                   limit 1""", (verified.request_id,),
            ).fetchone()
            cat_id = admin.execute(
                "select id from ff_private.ff_current_rpl_catalog_observations "
                "order by committed_at desc limit 1"
            ).fetchone()[0]
            anchor_src = admin.execute(
                """select source_sha256 from ff_private.ff_m4_window_forecasts
                   where vercel_execution_id=%s limit 1""", (verified.request_id,),
            ).fetchone()

        STAGE = "foreign_session_refused"
        conn2 = _login(host, port, member_role, member_pw)
        assert conn2.execute("select pg_backend_pid()").fetchone()[0] != pid1

        def _insert_foreign_d1(conn):
            conn.execute(
                """insert into ff_private.ff_m4_window_forecasts (
                   round_number,home_club_key,away_club_key,window_start,window_end,
                   model_id,revision,source_sha256,observed_at,code_sha,
                   vercel_execution_id,entry_kind,abstention_reason)
                   values (19,'krasnodar','cska',%s,%s,%s,1,%s,%s,%s,%s,
                           'ABSTAIN','UNKNOWN_MODEL_CLUB_ID')""",
                (DAY, WINDOW_END, model_id, anchor_src[0], datetime.now(UTC),
                 code_sha, verified.request_id),
            )

        _refused(lambda: _insert_foreign_d1(conn2))
        conn2.execute(f"select pg_advisory_lock(hashtextextended('{LOCK_KEY}',0))")
        try:
            _refused(lambda: _insert_foreign_d1(conn2))
            _refused(
                lambda: conn2.execute(
                    """insert into ff_private.ff_m4_current_form_forecasts (
                       original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,
                       source_cut_at,input_sha256,home_win,draw,away_win,expected_home,
                       expected_away,vercel_execution_id)
                       values (%s,%s,%s,'rpl-2026-27-foreign-a',1,%s,clock_timestamp(),
                               %s,0.5,0.3,0.2,1.2,0.8,%s)""",
                    (refresh_row[1], refresh_row[0], cat_id, candidate.artifact_sha256,
                     "e" * 64, verified.request_id),
                ),
            )
            _refused(
                lambda: conn2.execute(
                    """insert into ff_private.ff_m4_rpl_rest_context (
                       refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end,
                       vercel_execution_id)
                       values (%s,%s,clock_timestamp(),%s,%s,%s,%s)""",
                    (refresh_row[0], cat_id, "e" * 64, DAY, WINDOW_END,
                     verified.request_id),
                ),
            )
        finally:
            conn2.execute(f"select pg_advisory_unlock(hashtextextended('{LOCK_KEY}',0))")

        STAGE = "replay_and_github_lineage"
        replay_dispatch = VerifiedDispatch(
            verified.request_id, verified.origin, verified.issued_at
        )
        with (
            patch.object(runner, "fetch_calendar", side_effect=AssertionError("fetch on replay")),
            patch.object(runner, "private_model_and_ids", side_effect=_proxy_model_and_ids),
            patch.object(runner, "sealed_candidate_from_row", side_effect=_sealed),
        ):
            replay_result = runner.execute_serialized_cycle(
                conn1, dispatch=replay_dispatch, identity=identity
            )
        assert replay_result == "M4_WINDOW_REPLAY_REFUSED", "replay not refused"
        conn1.execute(f"select pg_advisory_lock(hashtextextended('{LOCK_KEY}',0))")
        try:
            assert runner.claim_once(conn1, replay_dispatch, identity) is None
            still_me = conn1.execute(
                "select current_user, session_user, "
                "(select usename from pg_user where usename=session_user)"
            ).fetchone()
            assert still_me == (member_role, member_role, member_role)
        finally:
            conn1.execute(f"select pg_advisory_unlock(hashtextextended('{LOCK_KEY}',0))")

        _refused(
            lambda: conn1.execute(
                """insert into ff_private.ff_m4_window_forecasts (
                   round_number,home_club_key,away_club_key,window_start,window_end,
                   model_id,revision,source_sha256,observed_at,code_sha,
                   github_run_id,github_run_attempt,entry_kind,abstention_reason)
                   values (21,'akhmat','orenburg',%s,%s,%s,1,%s,clock_timestamp(),%s,77,1,
                           'ABSTAIN','UNKNOWN_MODEL_CLUB_ID')""",
                (DAY, WINDOW_END, model_id, "d" * 64, code_sha),
            ), ("42501",),
        )
        conn1.execute(f"select pg_advisory_lock(hashtextextended('{LOCK_KEY}',0))")
        try:
            _refused(
                lambda: conn1.execute(
                    """insert into ff_private.ff_m4_window_forecasts (
                       round_number,home_club_key,away_club_key,window_start,window_end,
                       model_id,revision,source_sha256,observed_at,code_sha,
                       vercel_execution_id,entry_kind,abstention_reason)
                       values (22,'baltika','rodina',%s,%s,%s,1,%s,clock_timestamp(),%s,%s,
                               'ABSTAIN','UNKNOWN_MODEL_CLUB_ID')""",
                    (DAY, WINDOW_END, model_id, "d" * 64, code_sha, uuid4()),
                ), ("P0001",),
            )
        finally:
            conn1.execute(f"select pg_advisory_unlock(hashtextextended('{LOCK_KEY}',0))")

        STAGE = "revocation"
        with _admin(host, port, password, TEST_DB) as admin_rev:
            admin_rev.execute(f"select pg_advisory_lock(hashtextextended('{LOCK_KEY}',0))")
            admin_rev.execute(
                "insert into ff_private.ff_m4_window_runtime_authorizations(enabled) "
                "values (false)"
            )
            admin_rev.execute(f"select pg_advisory_unlock(hashtextextended('{LOCK_KEY}',0))")
        conn1.execute(f"select pg_advisory_lock(hashtextextended('{LOCK_KEY}',0))")
        try:
            _refused(
                lambda: conn1.execute(
                    """insert into ff_private.ff_m4_window_forecasts (
                       round_number,home_club_key,away_club_key,window_start,window_end,
                       model_id,revision,source_sha256,observed_at,code_sha,
                       vercel_execution_id,entry_kind,abstention_reason)
                       values (23,'fakel','rostov',%s,%s,%s,1,%s,clock_timestamp(),%s,%s,
                               'ABSTAIN','UNKNOWN_MODEL_CLUB_ID')""",
                    (DAY, WINDOW_END, model_id, "d" * 64, code_sha, verified.request_id),
                ),
            )
            _refused(
                lambda: runner.claim_once(
                    conn1,
                    VerifiedDispatch(uuid4(), "SCHEDULE", datetime.now(UTC)),
                    identity,
                ),
            )
        finally:
            conn1.execute(f"select pg_advisory_unlock(hashtextextended('{LOCK_KEY}',0))")

        STAGE = "role_cleanup"
        for conn in _OPEN:
            if not conn.closed:
                conn.close()
        _OPEN.clear()
        with _admin(host, port, password) as admin:
            admin.execute(f"drop database if exists {TEST_DB} with (force)")
            admin.execute(
                sql.SQL("revoke ff_m4_window_runtime from {}").format(
                    sql.Identifier(member_role)
                )
            )
            for role in (member_role, outsider_role):
                admin.execute(
                    sql.SQL("drop role if exists {}").format(sql.Identifier(role))
                )
                _CREATED_ROLES.discard(role)
            left = admin.execute(
                "select count(*) from pg_roles where rolname like %s", (ROLE_PREFIX + "%",)
            ).fetchone()[0]
            assert left == 0, "login roles remain after cleanup"
        STAGE = "done"
    finally:
        _cleanup(host, port, password)
    print("M4_RUNTIME_TCP_LOGIN_PG17_PASS")


if __name__ == "__main__":
    try:
        _main()
    except (psycopg.Error, AssertionError, OSError, ValueError, KeyError) as exc:
        print(
            f"M4_RUNTIME_TCP_LOGIN_PG17_FAILED stage={STAGE} type={type(exc).__name__}",
            file=sys.stderr,
        )
        sys.exit(1)

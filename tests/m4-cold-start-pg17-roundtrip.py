"""Disposable PG17 checks; synthetic records only, all changes rolled back."""
import os
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from json import dumps
from math import isclose, log
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

REPORT = Path("research/sql/m4_owner_cold_start_evaluation.sql").read_text(encoding="utf-8")
CHAMPION = Path("research/sql/m4_owner_window_evaluation.sql").read_text(encoding="utf-8")
DAY = date(2027, 2, 26)
KICKOFF = datetime(2027, 2, 26, 15, tzinfo=UTC)
OBSERVED = datetime(2027, 2, 27, 8, tzinfo=UTC)
COLD = (.5, .3, .2)
LEAGUE = (.4, .3, .3)


def total(cur):
    return next(row for row in cur.execute(REPORT).fetchall() if row["scope"] == "ALL_COLD_START")


def refuse(conn, callback, message=None):
    try:
        with conn.transaction():
            callback()
    except psycopg.Error as exc:
        if message is not None:
            assert message in str(exc)
    else:
        raise AssertionError("Expected cold-start guard refusal")


def anchor(cur, model, home, away, known, unseen, reason="UNKNOWN_MODEL_CLUB_ID"):
    return cur.execute(
        """insert into ff_private.ff_m4_window_forecasts (
             round_number,home_club_key,away_club_key,window_start,window_end,
             model_id,revision,source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,
             entry_kind,abstention_reason,home_provider_id,away_provider_id)
           values (18,%s,%s,%s,%s,%s,1,repeat('d',64),clock_timestamp(),
                   repeat('c',40),9926002,1,'ABSTAIN',%s,%s,%s)
           returning id,fixture_key,observed_at,committed_at""",
        (home, away, DAY, DAY+timedelta(days=3), model, reason, known, unseen),
    ).fetchone()


def capture(cur, original, digest, *, home="synthetic-1", away="unseen-away",
            observed=None, number=18):
    return cur.execute(
        """insert into ff_private.ff_m4_cold_start_forecasts (
             original_id,fixture_key,round_number,window_start,window_end,displayed_day,
             model_sha256,home_model_key,away_model_key,home_unseen,away_unseen,
             home_win,draw,away_win,league_home_win,league_draw,league_away_win,
             source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,committed_at)
           values (%s,%s,%s,%s,%s,%s,%s,%s,%s,false,true,%s,%s,%s,%s,%s,%s,
                   repeat('e',64),%s,repeat('c',40),9926003,1,'2000-01-01'::timestamptz)
           returning id,fixture_key,committed_at""",
        (original["id"], original["fixture_key"], number, DAY, DAY+timedelta(days=3),
         DAY, digest, home, away, *COLD, *LEAGUE,
         observed if observed is not None else datetime.now(UTC)),
    ).fetchone()


def result(cur, item, *, revision=1, previous=None, state="AGREED", observed=OBSERVED):
    agreed = state == "AGREED"
    reason = "PROVIDER_AGREEMENT" if agreed else "CALENDAR_AMBIGUITY"
    return cur.execute(
        """insert into ff_private.ff_m4_cold_start_result_revisions (
             cold_start_id,fixture_key,revision,previous_id,result_day,state,reason,
             source_match_id,reported_kickoff_at,home_goals,away_goals,
             matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
             code_sha,github_run_id,github_run_attempt,committed_at)
           values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,repeat('a',64),%s,%s,%s,
                   repeat('c',40),9926004,1,%s) returning id""",
        (item["id"], item["fixture_key"], revision, previous, DAY, state, reason,
         "synthetic-cold-result" if agreed else None, KICKOFF if agreed else None,
         2 if agreed else None, 1 if agreed else None,
         "b"*64 if agreed else None, observed, observed if agreed else None, observed),
    ).fetchone()["id"]


def main():
    if (not __debug__ or os.environ.get("M4_DISPOSABLE_CI") != "1"
            or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("PGPASSWORD") != "ci-only-postgres-password"):
        raise RuntimeError("disposable GitHub CI service required")
    with psycopg.connect(
        host="127.0.0.1", dbname="postgres", user="postgres",
        password=os.environ["PGPASSWORD"], sslmode="disable", connect_timeout=10,
        row_factory=dict_row,
    ) as conn:
        assert 170000 <= conn.info.server_version < 180000
        with conn.transaction(force_rollback=True), conn.cursor() as cur:
            tables = ("ff_private.ff_m4_cold_start_forecasts",
                      "ff_private.ff_m4_cold_start_result_revisions")
            for table in tables:
                assert cur.execute(
                    "select relrowsecurity and relforcerowsecurity as forced "
                    "from pg_class where oid=%s::regclass", (table,),
                ).fetchone()["forced"]
                for role in ("anon", "authenticated", "service_role"):
                    for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE",
                                      "REFERENCES", "TRIGGER"):
                        assert not cur.execute(
                            "select has_table_privilege(%s,%s,%s) as allowed",
                            (role, table, privilege),
                        ).fetchone()["allowed"]
            assert total(cur)["potential_targets"] == 0
            assert total(cur)["cold_ll"] is None
            if datetime.now(UTC)+timedelta(minutes=30) >= datetime(2027, 2, 25, 21, tzinfo=UTC):
                print("M4_COLD_START_STRUCTURE_PASS_SEASON_CLOCK_EXPIRED")
                return

            # Synthetic membership only. Never fetch or expose real model bytes.
            artifact = dumps({"teams": [[f"synthetic-{i}", 1, 1, 1, 1, 1, 1]
                                       for i in range(26)]}).encode()
            digest = sha256(artifact).hexdigest()
            model = cur.execute(
                """insert into ff_private.ff_m4_candidate_models (
                     model_version,training_scope,training_matches,distinct_clubs,
                     source_manifest_sha256,eligible_rows_sha256,model_sha256,model_bytes,
                     code_sha,github_run_id)
                   values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',
                     1673,26,repeat('a',64),repeat('b',64),%s,%s,repeat('c',40),9926001)
                   returning id""", (digest, artifact),
            ).fetchone()["id"]
            original = anchor(cur, model, "zenit", "akron", "synthetic-1", "unseen-away")
            changed = anchor(cur, model, "rostov", "baltika", "synthetic-1", "unseen-away")
            ambiguous = anchor(cur, model, "fakel", "rubin", "synthetic-1", None,
                               "UNKNOWN_OR_AMBIGUOUS_CLUB_ID")
            cur.execute(
                """insert into ff_private.ff_m4_window_schedule_revisions (
                     window_forecast_id,fixture_key,revision,round_number,agreed_local_day,
                     source_match_id,matchtv_sha256,openfoot_sha256,matchtv_observed_at,
                     openfoot_observed_at,code_sha,github_run_id,github_run_attempt)
                   values (%s,%s,1,18,%s,'synthetic-changed-date',repeat('a',64),repeat('b',64),
                     statement_timestamp(),statement_timestamp(),repeat('c',40),9926005,1)""",
                (changed["id"], changed["fixture_key"], DAY+timedelta(days=5)),
            )
            champion_before = cur.execute(CHAMPION).fetchall()
            assert total(cur)["potential_targets"] == 2

            refuse(conn, lambda: capture(cur, ambiguous, digest), "original abstention")
            refuse(conn, lambda: capture(cur, original, digest, number=19), "original abstention")
            refuse(conn, lambda: capture(cur, original, digest, observed=datetime.now(UTC)
                                         -timedelta(hours=3)), "original abstention")
            refuse(conn, lambda: capture(cur, original, digest, away="synthetic-2"),
                   "model identity mismatch")
            refuse(conn, lambda: capture(cur, changed, digest), "window changed")
            item = capture(cur, original, digest)
            assert item["committed_at"] >= original["committed_at"]
            assert item["committed_at"].year >= 2026
            refuse(conn, lambda: capture(cur, original, digest))
            pending = total(cur)
            assert pending["captured"] == 1 and pending["not_captured"] == 1
            assert pending["pending"] == 1 and pending["scored"] == 0
            assert pending["cold_ll"] is None
            refuse(conn, lambda: result(cur, item), "fresh post-match observation")

            # Winter CI cannot genuinely observe a future game. Only this
            # synthetic transaction bypasses the result clock for score tests.
            cur.execute("alter table ff_private.ff_m4_cold_start_result_revisions "
                        "disable trigger ff_m4_cold_start_result_clock")
            first = result(cur, item)
            scored = total(cur)
            assert scored["scored"] == 1 and scored["pending"] == 0
            assert isclose(scored["cold_ll"], -log(COLD[0]), abs_tol=1e-12)
            assert isclose(scored["league_ll"], -log(LEAGUE[0]), abs_tol=1e-12)
            assert isclose(scored["uniform_ll"], log(3), abs_tol=1e-12)
            assert isclose(scored["cold_brier"], .38, abs_tol=1e-12)
            assert isclose(scored["cold_rps"], .29, abs_tol=1e-12)
            assert scored["league_gain_approx_halfwidth"] is None
            result(cur, item, revision=2, previous=first, state="UNRESOLVED",
                   observed=OBSERVED+timedelta(hours=1))
            cur.execute("alter table ff_private.ff_m4_cold_start_result_revisions "
                        "enable trigger ff_m4_cold_start_result_clock")
            corrected = total(cur)
            assert corrected["scored"] == 0 and corrected["corrected"] == 1
            assert corrected["unresolved"] == 1 and corrected["cold_ll"] is None
            assert champion_before == cur.execute(CHAMPION).fetchall()
            for statement in (
                "update ff_private.ff_m4_cold_start_forecasts set draw=draw",
                "delete from ff_private.ff_m4_cold_start_forecasts",
                "truncate ff_private.ff_m4_cold_start_forecasts",
                "update ff_private.ff_m4_cold_start_result_revisions set reason=reason",
                "delete from ff_private.ff_m4_cold_start_result_revisions",
                "truncate ff_private.ff_m4_cold_start_result_revisions",
            ):
                refuse(conn, lambda: cur.execute(statement))
        print("M4_COLD_START_PG17_PASS")


if __name__ == "__main__":
    main()

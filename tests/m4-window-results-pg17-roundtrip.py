"""Synthetic rollback-only read-time proper scores in disposable PG17.

The real season has not yet finished these fixtures. Synthetic historical
rows bypass only the insert clock inside this rolled-back CI transaction;
no production code has a clock bypass. The real guard is tested for stale
or premature input before staging the synthetic reporting fixtures.
"""
import os
from datetime import UTC, date, datetime, timedelta
from math import exp, factorial, isclose
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from football_forecast.evaluation.scoring import brier_score, log_loss, ranked_probability_score

REPORT = Path("research/sql/m4_owner_window_evaluation.sql").read_text(encoding="utf-8")
FORECAST_REPORT = Path("research/sql/m4_owner_window_forecasts.sql").read_text(encoding="utf-8")
ISSUED = datetime(2026, 12, 9, tzinfo=UTC)
KICKOFF = datetime(2027, 2, 26, 15, tzinfo=UTC)
OBSERVED = datetime(2027, 2, 27, 8, tzinfo=UTC)
DAY = date(2027, 2, 26)
PRIOR = (1/3, 1/3, 1/3)


def anchor(cur, model, number, home, away, probs):
    kind = "FORECAST" if probs is not None else "ABSTAIN"
    values = probs or (None, None, None)
    return cur.execute(
        """insert into ff_private.ff_m4_window_forecasts (
             round_number,home_club_key,away_club_key,window_start,window_end,
             model_id,revision,source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,
             entry_kind,abstention_reason,home_provider_id,away_provider_id,
             home_win,draw,away_win,expected_home,expected_away,committed_at
           ) values (%s,%s,%s,%s,%s,%s,1,repeat('d',64),%s,repeat('c',40),9922002,1,
             %s,%s,%s,%s,%s,%s,%s,%s,%s,%s) returning id,fixture_key""",
        (number, home, away, DAY, DAY+timedelta(days=3), model, ISSUED, kind,
         None if probs else "UNKNOWN_MODEL_CLUB_ID",
         "synthetic-"+home if probs else None, "synthetic-"+away if probs else None,
         *values, 1.2 if probs else None, .8 if probs else None, ISSUED),
    ).fetchone()


def result(cur, item, state, reason, *, score=None, revision=1, previous=None,
           observed=OBSERVED):
    return cur.execute(
        """insert into ff_private.ff_m4_window_result_revisions (
             window_forecast_id,fixture_key,revision,previous_id,result_day,state,reason,
             source_match_id,reported_kickoff_at,home_goals,away_goals,
             matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
             code_sha,github_run_id,github_run_attempt,committed_at
           ) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,repeat('a',64),repeat('b',64),
                     %s,%s,repeat('c',40),9922003,1,%s) returning id""",
        (item["id"], item["fixture_key"], revision, previous, DAY, state, reason,
         "synthetic-"+item["fixture_key"] if score is not None else None,
         KICKOFF if score is not None else None, *(score or (None, None)),
         observed, observed, observed),
    ).fetchone()["id"]


def forecast_by_key(cur):
    return {row['fixture_key']: row for row in cur.execute(FORECAST_REPORT).fetchall()}


def total(cur):
    return next(row for row in cur.execute(REPORT).fetchall()
                if row["scope"] == "ALL_WINDOW_FIXTURES")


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
            table = "ff_private.ff_m4_window_result_revisions"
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
            assert total(cur)["tracked_fixtures"] == 0
            assert total(cur)["mean_log_loss"] is None
            model = cur.execute(
                """insert into ff_private.ff_m4_candidate_models (
                     model_version,training_scope,training_matches,distinct_clubs,
                     source_manifest_sha256,eligible_rows_sha256,model_sha256,model_bytes,
                     code_sha,github_run_id)
                   values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',
                     1673,26,repeat('a',64),repeat('b',64),
                     encode(sha256(convert_to('synthetic-result-model','UTF8')),'hex'),
                     convert_to('synthetic-result-model','UTF8'),repeat('c',40),9922001)
                   returning id"""
            ).fetchone()["id"]
            cur.execute("alter table ff_private.ff_m4_window_forecasts "
                        "disable trigger ff_m4_window_clock")
            probs1, probs2 = (.5, .3, .2), (.2, .3, .5)
            first = anchor(cur, model, 18, "zenit", "fakel", probs1)
            second = anchor(cur, model, 18, "rostov", "cska", probs2)
            anchor(cur, model, 18, "rubin", "baltika", None)
            cur.execute("alter table ff_private.ff_m4_window_forecasts "
                        "enable trigger ff_m4_window_clock")
            # Same immutable rates, independent unnormalized Python grid.
            forecasts = cur.execute(FORECAST_REPORT).fetchall()
            assert len(forecasts) == 3
            assert all(row['latest_schedule_revision'] is None
                       and row['latest_result_revision'] is None
                       and not row['eligible_original_for_preliminary_evaluation']
                       for row in forecasts)
            assert {row['lifecycle_status'] for row in forecasts} == {'WINDOW_ONLY', 'ABSTAIN'}
            # Synthetic agreed schedule, scoped to this disposable rollback transaction.
            cur.execute('alter table ff_private.ff_m4_window_schedule_revisions '
                        'disable trigger ff_m4_window_schedule_clock')
            cur.execute(
                """insert into ff_private.ff_m4_window_schedule_revisions (
                     window_forecast_id,fixture_key,revision,round_number,scheduled_kickoff_at,
                     source_match_id,matchtv_sha256,openfoot_sha256,matchtv_observed_at,
                     openfoot_observed_at,code_sha,github_run_id,github_run_attempt,committed_at)
                   values (%s,%s,1,18,%s,%s,repeat('a',64),repeat('b',64),%s,%s,
                     repeat('c',40),9922004,1,%s)""",
                (first['id'], first['fixture_key'], KICKOFF, 'synthetic-'+first['fixture_key'],
                 ISSUED, ISSUED, ISSUED),
            )
            cur.execute(
                """insert into ff_private.ff_m4_window_schedule_revisions (
                     window_forecast_id,fixture_key,revision,round_number,agreed_local_day,
                     source_match_id,matchtv_sha256,openfoot_sha256,matchtv_observed_at,
                     openfoot_observed_at,code_sha,github_run_id,github_run_attempt,committed_at)
                   values (%s,%s,1,18,%s,%s,repeat('a',64),repeat('b',64),%s,%s,
                     repeat('c',40),9922004,1,%s)""",
                (second['id'], second['fixture_key'], DAY, 'synthetic-'+second['fixture_key'],
                 ISSUED, ISSUED, ISSUED),
            )
            cur.execute('alter table ff_private.ff_m4_window_schedule_revisions '
                        'enable trigger ff_m4_window_schedule_clock')
            by_key = forecast_by_key(cur)
            date_only = by_key[second['fixture_key']]
            assert date_only['lifecycle_status'] == 'DATE_AGREEMENT'
            assert date_only['agreed_scheduled_local_day'] == DAY
            assert date_only['agreed_scheduled_kickoff_at'] is None
            assert date_only['kickoff_at'] is None and not date_only['actual_kickoff_attested']
            scheduled = by_key[first['fixture_key']]
            assert scheduled['lifecycle_status'] == 'SCHEDULE_AGREEMENT'
            assert scheduled['agreed_scheduled_kickoff_at'] == KICKOFF
            assert scheduled['agreed_scheduled_local_day'] == DAY
            assert scheduled['kickoff_at'] is None and not scheduled['actual_kickoff_attested']
            derived = ("derived_top_scorelines", "derived_score_grid_tail", "derived_over_2_5",
                       "derived_under_2_5", "derived_both_teams_score")
            grid = sorted(
                ((h, a, exp(-2.0)*1.2**h*.8**a/(factorial(h)*factorial(a)))
                 for h in range(9) for a in range(9)),
                key=lambda item: (-item[2], item[0], item[1]),
            )
            for forecast in forecasts:
                if forecast["entry_kind"] == "ABSTAIN":
                    assert all(forecast[column] is None for column in derived)
                    continue
                actual = forecast["derived_top_scorelines"]
                assert [(x["home"], x["away"]) for x in actual] == [(h, a) for h, a, _ in grid[:3]]
                assert all(isclose(x["probability"], expected, abs_tol=1e-12)
                           for x, (_, _, expected) in zip(actual, grid[:3], strict=True))
                assert isclose(forecast["derived_score_grid_tail"],
                               1-sum(p for _, _, p in grid), abs_tol=1e-12)
                assert isclose(forecast["derived_over_2_5"], 1-5*exp(-2), abs_tol=1e-12)
                assert isclose(forecast["derived_under_2_5"], 5*exp(-2), abs_tol=1e-12)
                assert isclose(forecast["derived_both_teams_score"],
                               (1-exp(-1.2))*(1-exp(-.8)), abs_tol=1e-12)
                assert forecast["kickoff_at"] is None
            row = total(cur)
            assert (row["tracked_fixtures"], row["forecasts"], row["abstentions"],
                    row["pending"], row["preliminary_scored"]) == (3, 2, 1, 2, 0)
            assert row["mean_log_loss"] is None
            try:
                with conn.transaction():
                    result(cur, first, "AGREED", "PROVIDER_AGREEMENT", score=(2, 1),
                           observed=datetime.now(UTC)-timedelta(hours=3))
            except psycopg.errors.RaiseException as exc:
                assert "M4 result requires fresh post-match observation" in str(exc)
            else:
                raise AssertionError("stale result admitted")
            # Synthetic observations in the future relative to December 2026.
            # Only disable the guard within this disposable rollback test.
            cur.execute("alter table ff_private.ff_m4_window_result_revisions "
                        "disable trigger ff_m4_window_result_clock")
            first_id = result(cur, first, "AGREED", "PROVIDER_AGREEMENT", score=(2, 1))
            second_id = result(cur, second, "AGREED", "PROVIDER_AGREEMENT", score=(1, 1))
            visible = forecast_by_key(cur)
            assert visible[first['fixture_key']]['lifecycle_status'] == 'PRELIMINARY_RESULT_AGREEMENT'
            assert visible[first['fixture_key']]['eligible_original_for_preliminary_evaluation']
            assert visible[first['fixture_key']]['agreed_home_goals'] == 2
            assert not visible[first['fixture_key']]['played_final_attested']
            assert visible[second['fixture_key']]['eligible_original_for_preliminary_evaluation']
            row = total(cur)
            assert (row["preliminary_scored"], row["not_scored"], row["pending"]) == (2, 0, 0)
            assert isclose(row["forecast_coverage"], 2/3)
            assert row["evaluated_forecast_fraction"] == 1
            for column, prior_column, fn in (
                ("mean_log_loss", "prior_log_loss", log_loss),
                ("mean_brier", "prior_brier", brier_score),
                ("mean_rps", "prior_rps", ranked_probability_score),
            ):
                assert isclose(row[column], (fn(probs1, 0)+fn(probs2, 1))/2, abs_tol=1e-12)
                assert isclose(row[prior_column], (fn(PRIOR, 0)+fn(PRIOR, 1))/2, abs_tol=1e-12)
            result(cur, first, "UNRESOLVED", "PROVIDER_DISAGREEMENT",
                   revision=2, previous=first_id)
            row = total(cur)
            assert (row["preliminary_scored"], row["not_scored"], row["unresolved"]) == (1, 1, 1)
            assert isclose(row["mean_log_loss"], log_loss(probs2, 1))
            corrected = forecast_by_key(cur)[first['fixture_key']]
            assert corrected['lifecycle_status'] == 'UNRESOLVED'
            assert corrected['latest_result_revision'] == 2
            assert corrected['agreed_home_goals'] is None
            assert not corrected['eligible_original_for_preliminary_evaluation']
            result(cur, second, "ADVERSE", "EXPLICIT_ADVERSE", revision=2, previous=second_id)
            cur.execute("alter table ff_private.ff_m4_window_result_revisions "
                        "enable trigger ff_m4_window_result_clock")
            row = total(cur)
            assert (row["preliminary_scored"], row["unresolved"], row["adverse"]) == (0, 1, 1)
            assert row["mean_brier"] is None and row["prior_rps"] is None
            adverse = forecast_by_key(cur)[second['fixture_key']]
            assert adverse['lifecycle_status'] == 'ADVERSE'
            assert adverse['agreed_away_goals'] is None
            assert not adverse['eligible_original_for_preliminary_evaluation']
            assert cur.execute(
                "select count(*) as n from ff_private.ff_m4_window_forecasts"
            ).fetchone()["n"] == 3
            try:
                with conn.transaction():
                    cur.execute("delete from ff_private.ff_m4_window_result_revisions where id=%s",
                                (first_id,))
            except psycopg.errors.RaiseException:
                pass
            else:
                raise AssertionError("immutable result deletion admitted")
    print("PASS: original window cohorts, independent results, proper scores and adverse corrections")


if __name__ == "__main__":
    main()

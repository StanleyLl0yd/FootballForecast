"""Fixed private P1 low-score correction contract; no live data in CI."""
import re
from pathlib import Path

import pytest

SQL_DIR = Path(__file__).resolve().parents[2] / "research/sql"
SQL_PATH = SQL_DIR / "p1_development_dixon_coles_observation.sql"


def _code(sql: str) -> str:
    return "\n".join(line.partition("--")[0] for line in sql.splitlines()).strip()


def audit_dc_sql(sql: str) -> None:
    code = _code(sql)
    accepted = _code(
        (SQL_DIR / "m3_development_poisson_observation.sql").read_text(
            encoding="utf-8"
        )
    )
    # Identical entire admission, training, fold and rate calculation.
    assert code.split(", pmf AS (", 1)[0] == accepted.split(", pmf AS (", 1)[0]
    assert code.startswith("WITH seasons(")
    assert code.endswith(";") and code.count(";") == 1
    assert "2025/26" not in code and "2026/27" not in code
    assert set(re.findall(r"ff_private\.([a-z_]+)", code)) == {
        "ff_rpl_history_snapshots", "ff_rpl_history_matches",
    }
    assert not re.search(
        r"\b(insert|update|delete|drop|alter|truncate|grant|revoke|copy|"
        r"execute|call|do|create|merge|pg_read_file|pg_ls_dir|dblink|http_get)\b",
        code, re.IGNORECASE,
    )
    for guard in (
        "gh.g=0 AND ga.g=0 THEN 1-r.lambda_h*r.lambda_a*(-0.10)",
        "gh.g=0 AND ga.g=1 THEN 1+r.lambda_h*(-0.10)",
        "gh.g=1 AND ga.g=0 THEN 1+r.lambda_a*(-0.10)",
        "gh.g=1 AND ga.g=1 THEN 1-(-0.10)",
        "ELSE 1.0 END AS tau",
        "generate_series(0,30) gh(g)",
        "generate_series(0,30) ga(g)",
        "sum(mass*tau) adjusted_total",
        "dh/adjusted_total qh,dd/adjusted_total qd,da/adjusted_total qa",
        "cells=961 AND min_tau>0 AND abs(total-adjusted_total)<1e-10",
        "least(ph,pd,pa,qh,qd,qa)>0",
        "abs(ph+pd+pa-1)<1e-10 AND abs(qh+qd+qa-1)<1e-10",
        "(SELECT ok FROM gate) AND (SELECT count(*) FROM rates)=1197",
        "count(DISTINCT (validation_season,source_match_id))=1197",
        "count(DISTINCT validation_season)=5 AND bool_and(valid IS TRUE)",
        "WHERE (SELECT ok FROM paired_gate)",
        "s.subset='all' OR NOT unseen",
    ):
        assert guard in code
    assert code.count("(-0.10)") == 4
    final = code.rsplit("\nSELECT s.subset,", 1)
    assert len(final) == 2
    for private_field in (
        "source_match_id", "home_team_id", "away_team_id",
        "kickoff_at", "lambda_h", "lambda_a",
    ):
        assert private_field not in final[1]
    for aggregate in (
        "paired_log_loss_gain", "paired_gain_approx_95pct_halfwidth",
        "champion_brier", "dc_brier", "champion_rps", "dc_rps",
        "observed_draw_rate", "champion_draw_rate", "dc_draw_rate",
    ):
        assert aggregate in final[1]


def test_fixed_private_dc_query() -> None:
    audit_dc_sql(SQL_PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("old,new", [
    ("'2018/19',0", "'2025/26',0"),
    ("e.season_order<f.season_order", "e.season_order<=f.season_order"),
    ("r.lambda_h*r.lambda_a*(-0.10)", "r.lambda_h*r.lambda_a*(-0.05)"),
    ("1+r.lambda_h*(-0.10)", "1+r.lambda_a*(-0.10)"),
    ("ELSE 1.0 END AS tau", "ELSE 0.9 END AS tau"),
    ("min_tau>0", "min_tau>=0"),
    ("dd/adjusted_total", "dd/total"),
    ("bool_and(valid IS TRUE)", "bool_or(valid IS TRUE)"),
    ("WHERE (SELECT ok FROM paired_gate)", "WHERE true"),
    ("SELECT s.subset,coalesce", "SELECT s.subset,source_match_id,coalesce"),
    ("s.subset='all' OR NOT unseen", "s.subset='all' OR unseen"),
])
def test_mutated_dc_contract_refused(old: str, new: str) -> None:
    source = SQL_PATH.read_text(encoding="utf-8")
    assert old in source
    with pytest.raises(AssertionError):
        audit_dc_sql(source.replace(old, new))


def test_mutating_statement_refused() -> None:
    source = SQL_PATH.read_text(encoding="utf-8")
    with pytest.raises(AssertionError):
        audit_dc_sql(source + "\nDELETE FROM ff_private.ff_rpl_history_matches;")

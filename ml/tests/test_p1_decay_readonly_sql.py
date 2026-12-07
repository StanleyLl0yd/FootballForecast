"""Static regression checks for the fixed, privately executed P1 study.

The checks are not a SQL sandbox. Real execution uses the authorized private
database connection, and numeric results must not enter this repository.
"""
import re
from pathlib import Path

import pytest

SQL_DIR = Path(__file__).resolve().parents[2] / "research/sql"
SQL_PATH = SQL_DIR / "p1_development_poisson_decay2_observation.sql"


def _code(sql: str) -> str:
    return "\n".join(line.partition("--")[0] for line in sql.splitlines()).strip()


def audit_decay_sql(sql: str) -> None:
    code = _code(sql)
    accepted = _code(
        (SQL_DIR / "m3_development_poisson_observation.sql").read_text(
            encoding="utf-8"
        )
    )
    # The entire source admission and fixed fold prefix stays identical.
    assert code.split(", variants(variant)", 1)[0] == accepted.split(
        ", training AS (", 1
    )[0]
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
        "VALUES ('champion'),('decay_2_seasons')",
        "v.variant='champion' THEN 1.0::float8",
        "power(0.5::float8,(f.season_order-1-e.season_order)::float8/2.0)",
        "e.season_order<f.season_order",
        "sum(w) effective_n",
        "sum(w*hg)", "sum(w*ag)",
        "20*1.35", "20*1.05", "12*l.mu_h", "12*l.mu_a",
        "least(6.0,greatest(0.05", "generate_series(0,30)",
        "h.variant=l.variant", "a.variant=l.variant",
        "d.source_match_id=c.source_match_id AND d.label=c.label",
        "d.train_n=c.train_n AND d.unseen=c.unseen",
        "c.variant='champion' AND d.variant='decay_2_seasons'",
        "SELECT (SELECT ok FROM gate)",
        "(SELECT count(*) FROM rates)=2394",
        "(SELECT count(*) FROM metrics)=2394 AND count(*)=1197",
        "count(DISTINCT validation_season)=5",
        "WHERE (SELECT ok FROM paired_gate)",
        "s.subset='all' OR NOT unseen",
    ):
        assert guard in code
    final = code.rsplit("\nSELECT s.subset,", 1)
    assert len(final) == 2
    projection = final[1]
    for private_field in (
        "source_match_id", "home_team_id", "away_team_id",
        "kickoff_at", "lambda_h", "lambda_a",
    ):
        assert private_field not in projection
    for aggregate in (
        "paired_log_loss_gain", "paired_gain_approx_95pct_halfwidth",
        "champion_brier", "decay_brier", "champion_rps", "decay_rps",
    ):
        assert aggregate in projection


def test_fixed_private_decay_query() -> None:
    audit_decay_sql(SQL_PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("old,new", [
    ("'2018/19',0", "'2025/26',0"),
    ("WHERE reason IS NULL", "WHERE reason IS NOT NULL"),
    ("e.season_order<f.season_order", "e.season_order<=f.season_order"),
    ("::float8/2.0", "::float8/1.0"),
    ("20*1.35", "20*1.45"),
    ("h.variant=l.variant", "h.variant='champion'"),
    ("d.source_match_id=c.source_match_id", "d.source_match_id=d.source_match_id"),
    ("count(*)=1197", "count(*)=1196"),
    ("WHERE (SELECT ok FROM paired_gate)", "WHERE true"),
    ("SELECT s.subset,coalesce", "SELECT s.subset,source_match_id,coalesce"),
    ("s.subset='all' OR NOT unseen", "s.subset='all' OR unseen"),
])
def test_mutated_decay_contract_refused(old: str, new: str) -> None:
    source = SQL_PATH.read_text(encoding="utf-8")
    assert old in source
    with pytest.raises(AssertionError):
        audit_decay_sql(source.replace(old, new))


def test_mutating_statement_refused() -> None:
    source = SQL_PATH.read_text(encoding="utf-8")
    with pytest.raises(AssertionError):
        audit_decay_sql(source + "\nDELETE FROM ff_private.ff_rpl_history_matches;")

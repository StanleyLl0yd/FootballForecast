"""Fixed private outcome-only Elo study, no live data in CI."""
import re
from pathlib import Path

import pytest

SQL = Path(__file__).resolve().parents[2] / "research/sql"
PATH = SQL / "p1_development_elo_davidson_observation.sql"


def code(s):
    return "\n".join(line.partition("--")[0] for line in s.splitlines()).strip()


def audit(source):
    q = code(source)
    accepted = code((SQL / "m3_development_poisson_observation.sql").read_text(
        encoding="utf-8"
    ))
    assert q.split(", ordered AS (")[0] == (
        accepted.split(", baseline AS (")[0].replace("WITH seasons", "WITH RECURSIVE seasons")
    )
    assert q.startswith("WITH RECURSIVE seasons(")
    assert q.endswith(";") and q.count(";") == 1
    assert "2025/26" not in q and "2026/27" not in q
    assert set(re.findall(r"ff_private\.([a-z_]+)", q)) == {
        "ff_rpl_history_snapshots", "ff_rpl_history_matches",
    }
    assert not re.search(
        r"\b(insert|update|delete|drop|alter|truncate|grant|revoke|copy|"
        r"execute|call|do|create|merge|pg_read_file|pg_ls_dir|dblink|http_get)\b",
        q, re.IGNORECASE,
    )
    for marker in (
        "e.season_order<f.season_order",
        "ORDER BY season_order,\n (kickoff_at AT TIME ZONE 'UTC')::date,source_match_id",
        "FROM eligible WHERE season_order<6 AND (SELECT ok FROM gate)",
        "count(DISTINCT (season,source_match_id))",
        "bool_and(home_team_id<>away_team_id)",
        "count(DISTINCT (match_day,team))",
        "o.n=s.n+1",
        "o.ht,rr.rh+d.delta,o.at,rr.ra-d.delta",
        "coalesce((s.r->>o.ht)::float8,1500.0)",
        "coalesce((s.r->>o.at)::float8,1500.0)",
        "(rr.rh+65.0-rr.ra)/800.0",
        "20.0*((CASE o.label WHEN 0 THEN 1.0 WHEN 1 THEN 0.5 ELSE 0.0 END)",
        "(w.q+0.4)/(w.q+0.8+1.0/w.q)",
        "WHERE (SELECT ok FROM order_gate)",
        "JOIN ratings s ON s.n=l.n\n), elo AS (",
        "JOIN eligible e ON e.season_order=f.season_order",
        "coalesce((s.r->>e.home_team_id::text)::float8,1500.0)+65.0",
        "coalesce((s.r->>e.away_team_id::text)::float8,1500.0))/800.0",
        "w.q/(w.q+0.8+1.0/w.q) qh",
        "0.8/(w.q+0.8+1.0/w.q) qd",
        "(1.0/w.q)/(w.q+0.8+1.0/w.q) qa",
        "e.source_match_id=p.source_match_id AND e.label=p.label AND e.train_n=p.train_n",
        "(SELECT count(*)=1434 FROM ratings)",
        "(SELECT count(*)=5 FROM snapshots)",
        "count(*)=1197 AND count(DISTINCT (validation_season,source_match_id))=1197",
        "bool_and(valid IS TRUE)",
        "abs(qh+qd+qa-1)<1e-10",
        "WHERE (SELECT ok FROM paired_gate)",
        "s.subset='all' OR NOT unseen",
    ):
        assert marker in q
    projection = q.rsplit("\nSELECT s.subset,", 1)[1]
    for field in ("source_match_id", "home_team_id", "away_team_id",
                  "kickoff_at", "lambda_h", "lambda_a", "ratings"):
        assert field not in projection
    for field in ("paired_log_loss_gain", "paired_gain_approx_95pct_halfwidth",
                  "champion_brier", "elo_brier", "champion_rps", "elo_rps"):
        assert field in projection


def test_fixed_elo_query():
    audit(PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("old,new", [
    ("'2018/19',0", "'2025/26',0"),
    ("e.season_order<f.season_order", "e.season_order<=f.season_order"),
    ("season_order<6", "season_order<=6"),
    ("count(DISTINCT (match_day,team))", "count(*)"),
    ("o.n=s.n+1", "o.n=s.n+2"),
    ("rr.rh+d.delta,o.at,rr.ra-d.delta", "rr.rh+d.delta,o.at,rr.ra+d.delta"),
    ("1500.0", "1400.0"),
    ("65.0", "70.0"),
    ("20.0*((CASE", "30.0*((CASE"),
    ("w.q+0.8+1.0/w.q", "w.q+0.9+1.0/w.q"),
    ("JOIN ratings s ON s.n=l.n", "JOIN ratings s ON s.n=l.n+1"),
    ("bool_and(valid IS TRUE)", "bool_or(valid IS TRUE)"),
    ("WHERE (SELECT ok FROM paired_gate)", "WHERE true"),
    ("SELECT s.subset,coalesce", "SELECT s.subset,source_match_id,coalesce"),
])
def test_mutations_refused(old, new):
    source = PATH.read_text(encoding="utf-8")
    assert old in source
    with pytest.raises(AssertionError):
        audit(source.replace(old, new))

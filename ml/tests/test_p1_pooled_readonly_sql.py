"""Fixed private pooled Poisson study, no live data in CI."""
import re
from pathlib import Path

import pytest

SQL = Path(__file__).resolve().parents[2] / "research/sql"
PATH = SQL / "p1_development_poisson_pooled_observation.sql"


def code(s):
    return "\n".join(line.partition("--")[0] for line in s.splitlines()).strip()


def audit(source):
    q = code(source)
    accepted = code((SQL / "m3_development_poisson_observation.sql").read_text(
        encoding="utf-8"
    ))
    assert q.split(", pooled AS (")[0] == accepted.split(", rates AS (")[0]
    assert q.split(", champion_rates AS (")[1].split(", rates AS (")[0] == (
        accepted.split(", rates AS (")[1].split(", pmf AS (")[0]
    )
    assert q.startswith("WITH seasons(")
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
        "coalesce(h.n,0)*l.mu_h+coalesce(a.n,0)*l.mu_a+6*(l.mu_h+l.mu_a)",
        "coalesce(h.n,0)*l.mu_a+coalesce(a.n,0)*l.mu_h+6*(l.mu_h+l.mu_a)",
        "coalesce(h.scored,0)+coalesce(a.scored,0)+6*(l.mu_h+l.mu_a)",
        "coalesce(h.conceded,0)+coalesce(a.conceded,0)+6*(l.mu_h+l.mu_a)",
        "l.mu_h*coalesce(ph.attack,1)*coalesce(pa.defence,1)",
        "l.mu_a*coalesce(pa.attack,1)*coalesce(ph.defence,1)",
        "e.season_order<f.season_order",
        "generate_series(0,30)",
        "d.source_match_id=c.source_match_id AND d.label=c.label",
        "d.train_n=c.train_n AND d.unseen=c.unseen",
        "c.variant='champion' AND d.variant='pooled'",
        "(SELECT count(*) FROM rates)=2394",
        "(SELECT count(*) FROM metrics)=2394 AND count(*)=1197",
        "count(DISTINCT (validation_season,variant,source_match_id))=2394",
        "bool_and(valid IS TRUE)",
        "least(ph,pd,pa)>0 AND abs(ph+pd+pa-1)<1e-10",
        "WHERE (SELECT ok FROM paired_gate)",
        "s.subset='all' OR NOT unseen",
    ):
        assert marker in q
    projection = q.rsplit("\nSELECT s.subset,", 1)[1]
    for field in ("source_match_id", "home_team_id", "away_team_id",
                  "kickoff_at", "lambda_h", "lambda_a"):
        assert field not in projection
    for field in ("paired_log_loss_gain", "paired_gain_approx_95pct_halfwidth",
                  "champion_brier", "pooled_brier", "champion_rps", "pooled_rps"):
        assert field in projection


def test_fixed_pooled_query():
    audit(PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("old,new", [
    ("'2018/19',0", "'2025/26',0"),
    ("e.season_order<f.season_order", "e.season_order<=f.season_order"),
    ("6*(l.mu_h+l.mu_a)", "3*(l.mu_h+l.mu_a)"),
    ("coalesce(ph.attack,1)", "coalesce(ph.defence,1)"),
    ("coalesce(pa.defence,1)", "coalesce(pa.attack,1)"),
    ("bool_and(valid IS TRUE)", "bool_or(valid IS TRUE)"),
    ("WHERE (SELECT ok FROM paired_gate)", "WHERE true"),
    ("SELECT s.subset,coalesce", "SELECT s.subset,source_match_id,coalesce"),
])
def test_mutations_refused(old, new):
    source = PATH.read_text(encoding="utf-8")
    assert old in source
    with pytest.raises(AssertionError):
        audit(source.replace(old, new))

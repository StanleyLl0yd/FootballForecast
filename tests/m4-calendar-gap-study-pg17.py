"""Run the actual D3b query on synthetic fixtures in disposable PG17 only."""
import os
from datetime import date, datetime, time, timedelta, timezone
from math import isclose
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

SQL = Path("research/sql/m4_development_calendar_gap_study.sql").read_text(encoding="utf-8")
SEASONS = tuple(f"{y}/{(y + 1) % 100:02d}" for y in range(2018, 2025))
EXCLUSIONS = {
    "2019/20": [(date(2020, 6, 27), 0, 3), (date(2020, 7, 1), 0, 3),
                (date(2020, 7, 16), 3, 0), (date(2020, 7, 22), 3, 0)],
    "2020/21": [(date(2020, 9, 13), 0, 3), (date(2020, 9, 19), 3, 0)],
    "2022/23": [(date(2023, 3, 19), 0, 3)],
}


def synthetic_rows():
    for order, season in enumerate(SEASONS):
        start = date(2018 + order, 8 if season == "2020/21" else 7, 1)
        # 26 earlier regular rounds plus the pinned administrative fixtures.
        exclusions = EXCLUSIONS.get(season, [])
        days = [(start + timedelta(days=2 * i), None)
                for i in range(30 - len(exclusions))]
        days.extend((d, (h, a)) for d, h, a in exclusions)
        days.sort()
        teams = list(range(16))
        rounds = []
        for _ in range(15):
            rounds.append(list(zip(teams[:8], reversed(teams[8:]), strict=True)))
            teams = [teams[0], teams[-1], *teams[1:-1]]
        rounds += [[(a, h) for h, a in round_] for round_ in rounds]
        for rnd, ((day, excluded_score), pairs) in enumerate(zip(days, rounds, strict=True)):
            for idx, (h, a) in enumerate(pairs):
                hg, ag = excluded_score if idx == 0 and excluded_score else (2, 1)
                yield (season, order, f"synthetic_{order}_{rnd}_{idx}", f"club_{h}",
                       f"club_{a}", datetime.combine(day, time(16), timezone.utc),
                       hg, ag, "finished")


def read_report(cur):
    # Replace only the real source CTE; all model/feature/metric SQL is exact.
    start, end = SQL.index("), raw AS ("), SQL.index("), tagged AS (")
    query = SQL[:start] + "), raw AS (SELECT * FROM synthetic_gap" + SQL[end:]
    return cur.execute(query).fetchall()


def main():
    if (not __debug__ or os.environ.get("M4_DISPOSABLE_CI") != "1"
            or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("PGPASSWORD") != "ci-only-postgres-password"):
        raise RuntimeError("disposable CI required")
    with psycopg.connect(
        host="127.0.0.1", dbname="postgres", user="postgres",
        password=os.environ["PGPASSWORD"], sslmode="disable", connect_timeout=10,
        row_factory=dict_row,
    ) as conn:
        assert 170000 <= conn.info.server_version < 180000
        with conn.transaction(force_rollback=True), conn.cursor() as cur:
            cur.execute("""create temp table synthetic_gap (
              season text,season_order integer,source_match_id text,home_team_id text,
              away_team_id text,kickoff_at timestamptz,hg integer,ag integer,status text)""")
            cur.executemany("insert into synthetic_gap values (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                            synthetic_rows())
            rows = read_report(cur)
            assert len(rows) == 10
            by_key = {(r["validation_season"], r["subset"]): r for r in rows}
            for season in SEASONS[2:]:
                all_ = by_key[(season, "known_gaps")]
                short = by_key[(season, "short_exposed")]
                assert 0 < short["scored_n"] <= all_["scored_n"] < all_["potential_n"]
                assert all_["exposed_n"] == short["scored_n"]
                assert short["train_short_n"] == all_["train_short_n"] > 0
                assert short["factor"] == all_["factor"] > 0
                assert isclose(all_["baseline_ll"] - all_["gap_ll"], all_["paired_ll_gain"])
            assert sum(by_key[(s, "known_gaps")]["potential_n"] for s in SEASONS[2:]) == 1197
            # Current-season outcomes cannot change that same season's coefficient.
            cur.execute("update synthetic_gap set hg=0 where season='2023/24'")
            changed = read_report(cur)
            before = by_key[("2023/24", "known_gaps")]
            after = next(r for r in changed if r["validation_season"] == "2023/24"
                         and r["subset"] == "known_gaps")
            assert before["factor"] == after["factor"]
            assert before["scored_n"] == after["scored_n"]
            assert before["baseline_ll"] != after["baseline_ll"]
            # Calendar overlap cannot disguise future training observations.
            cur.execute("""update synthetic_gap set kickoff_at=kickoff_at-interval '31 days'
                           where source_match_id='synthetic_2_0_0'""")
            assert read_report(cur) == []
            cur.execute("""update synthetic_gap set kickoff_at=kickoff_at+interval '31 days'
                           where source_match_id='synthetic_2_0_0'""")
            # Duplicate local-day appearances refuse the entire report.
            cur.execute("""update synthetic_gap set kickoff_at=kickoff_at-interval '2 days'
                           where source_match_id='synthetic_0_1_0'""")
            assert read_report(cur) == []
    print("M4_D3B_SYNTHETIC_PG17_PASS")


if __name__ == "__main__":
    main()

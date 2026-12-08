"""Synthetic committed aggregate round-trip in the disposable PG17 CI service."""
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta
from math import log
from threading import Barrier

import psycopg

from football_forecast.evaluation.m4_preliminary_metrics_store import (
    CLASSIFICATION,
    PreliminaryStorageRefused,
    store_receipt,
    store_summary,
)
from football_forecast.evaluation.m4_preliminary_provider_evaluation import PreliminarySummary

RUN = ("989876799", "1", "a" * 40)
PRECISE = 0.12345678901234567
METRICS = (PRECISE, 0.23456789012345678, 0.34567890123456789,
           log(3), 2 / 3, 5 / 9)


def connect(*, readonly):
    return psycopg.connect(
        host="127.0.0.1", dbname="postgres", user="postgres",
        password=os.environ["PGPASSWORD"], sslmode="disable", connect_timeout=10,
        options="-c extra_float_digits=0 -c default_transaction_read_only="
        + ("on" if readonly else "off"),
    )


def main():
    if (not __debug__ or os.environ.get("M4_DISPOSABLE_CI") != "1"
            or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("PGPASSWORD") != "ci-only-postgres-password"):
        raise RuntimeError("disposable GitHub CI service required")
    with connect(readonly=True) as conn, conn.cursor() as cur:
        assert 170000 <= conn.info.server_version < 180000
        assert cur.execute("show extra_float_digits").fetchone() == ("0",)
        assert cur.execute("show default_transaction_read_only").fetchone() == ("on",)
        assert cur.execute("select count(*) from ff_private.ff_m4_preliminary_metrics"
                           ).fetchone() == (0,)
        # Reproduce the old text-mode equality mismatch, without inserting any
        # row or changing the server's float formatting configuration.
        assert cur.execute("select %s::double precision", (PRECISE,)).fetchone() != (PRECISE,)
        with conn.cursor(binary=True) as binary:
            assert binary.execute("select %s::double precision", (PRECISE,)).fetchone() == (
                PRECISE,
            )
    summary = PreliminarySummary(
        CLASSIFICATION, 8, 6, 2, 2, 4, .75, 2 / 6, *METRICS,
    )
    # Competing real writers on an initially empty disposable table.
    # Exactly one commits, even with different run IDs.
    barrier = Barrier(2)
    second_run = ("989876800", "1", "b" * 40)

    def attempt(identity):
        with connect(readonly=True) as conn:
            barrier.wait(timeout=10)
        try:
            assert store_summary(connect(readonly=True), summary, *identity) == store_receipt(*identity)
            return identity
        except PreliminaryStorageRefused as exc:
            assert exc.phase == "COHORT"
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, (RUN, second_run)))
    winners = [identity for identity in results if identity is not None]
    assert len(winners) == 1
    winner = winners[0]
    # A later attempt of the same or a different run also cannot append.
    for identity in ((winner[0], "2", winner[2]), ("989876801", "1", "c" * 40)):
        try:
            store_summary(connect(readonly=True), summary, *identity)
        except PreliminaryStorageRefused as exc:
            assert exc.phase == "COHORT"
        else:
            raise AssertionError("duplicate cohort write accepted")
    with connect(readonly=True) as conn, conn.cursor(binary=True) as cur:
        assert cur.execute(
            """select github_run_id,github_run_attempt,code_sha,
                      preliminary_scored,excluded_forecasts,
                      mean_log_loss,mean_brier,mean_rps,
                      prior_log_loss,prior_brier,prior_rps,
                      played_final_attested,kdk_clearance_attested,
                      settlement_authorized,model_approved,publication_authorized,
                      holdout_2025_26_read
               from ff_private.ff_m4_preliminary_metrics"""
        ).fetchall() == [(int(winner[0]), int(winner[1]), winner[2], 2, 4, *METRICS, *([False] * 6))]
    # Synthetic second cohort, confined to this disposable CI process.
    from football_forecast.evaluation import m4_postmatch_sources
    from football_forecast.research import m4_rpl_rounds

    shifted = tuple(
        ((datetime.fromisoformat(slot.replace("Z", "+00:00")) + timedelta(days=11))
         .strftime("%Y-%m-%dT%H:%M:%SZ"), home, away)
        for slot, (home, away) in m4_rpl_rounds.round_directed(15).items()
    )
    m4_rpl_rounds._ROUNDS[18] = shifted
    m4_postmatch_sources._FUTURE_MATCHTV_IDS[18] = {
        "rpl-2026-27-r18-" +
        datetime.fromisoformat(slot.replace("Z", "+00:00")).strftime("%Y%m%d-%H%M"):
        str(900001 + i) for i, (slot, _, _) in enumerate(shifted)
    }
    future = replace(
        summary, round_number=18, forecasts=8, abstentions=0, preliminary_scored=7,
        excluded_forecasts=1, forecast_coverage=1.0, evaluated_forecast_fraction=7 / 8,
    )
    future_run = ("989876802", "1", "d" * 40)
    assert store_summary(connect(readonly=True), future, *future_run) == store_receipt(*future_run)
    with connect(readonly=True) as conn, conn.cursor(binary=True) as cur:
        assert cur.execute(
            """select cohort,tracked_fixtures,forecasts,abstentions,
                      preliminary_scored,excluded_forecasts,mean_log_loss
               from ff_private.ff_m4_preliminary_metrics order by cohort"""
        ).fetchall() == [
            ("RPL_2026_27_R15", 8, 6, 2, 2, 4, PRECISE),
            ("RPL_2026_27_R18", 8, 8, 0, 7, 1, PRECISE),
        ]
    # This is the final Python job step, in the ephemeral CI database only.
    print("PASS: independent cohort commits, competing writer refusal, exact binary float8 round-trip")


if __name__ == "__main__":
    main()

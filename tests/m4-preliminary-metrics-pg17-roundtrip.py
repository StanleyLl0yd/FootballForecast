"""Synthetic committed aggregate round-trip in the disposable PG17 CI service."""
import os
from math import log

import psycopg

from football_forecast.evaluation.m4_preliminary_metrics_store import (
    CLASSIFICATION,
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
    # Exercise the actual production store, including the read-only default,
    # transaction override, insert, exact readback and context-manager commit.
    assert store_summary(connect(readonly=True), summary, *RUN) == store_receipt(*RUN)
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
        ).fetchall() == [(int(RUN[0]), int(RUN[1]), RUN[2], 2, 4, *METRICS, *([False] * 6))]
    # This is the final Python job step, in the ephemeral CI database only.
    print("PASS: actual preliminary aggregate writer committed exact binary float8 round-trip")


if __name__ == "__main__":
    main()

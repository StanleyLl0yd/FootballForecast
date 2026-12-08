"""Owner-worker private aggregate storage; no per-match data or final authority."""
import json
import re
from math import isfinite, log
from pathlib import Path

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_postmatch_sources import postmatch_round_ids
from football_forecast.evaluation.m4_preliminary_provider_evaluation import PreliminarySummary

STORE_MODE = "M4_PRELIMINARY_METRICS_STORE"
RECEIPT_KIND = "M4_PRIVATE_PRELIMINARY_AGGREGATE_STORED"
CLASSIFICATION = "PRIVATE_PRELIMINARY_PROVIDER_AGREEMENT_UNVERIFIED"


class PreliminaryStorageRefused(DataError):
    """Fixed transaction phase only; never raw SQL, error detail or values."""

    def __init__(self, phase):
        if phase not in ("TRANSACTION", "COHORT", "INSERT", "READBACK", "COMMIT"):
            raise ValueError("invalid private storage phase")
        self.phase = phase
        super().__init__("M4 preliminary aggregate storage refused")


def _deny():
    raise DataError("M4 preliminary aggregate storage refused")


def _identity(run, attempt, sha):
    if (
        type(run) is not str or re.fullmatch(r"[1-9][0-9]{0,17}", run) is None
        or type(attempt) is not str or re.fullmatch(r"[1-9][0-9]{0,8}", attempt) is None
        or type(sha) is not str or re.fullmatch(r"[0-9a-f]{40}", sha) is None
    ):
        _deny()
    return int(run), int(attempt), sha


def _cohort_key(round_number):
    postmatch_round_ids(round_number)
    return f"RPL_2026_27_R{round_number}"


def require_unstored_cohort(cursor, round_number=15):
    """Refuse ordinary completed-cohort replay without reading metric values."""
    cursor.execute(
        """select exists (select 1 from ff_private.ff_m4_preliminary_metrics
                          where cohort=%s)""", (_cohort_key(round_number),),
    )
    row = cursor.fetchone()
    if type(row) is not tuple or len(row) != 1 or row[0] is not False:
        _deny()


def store_summary(connection, summary, run, attempt, sha):
    """Call only after protected source verification; this is not an attestation API."""
    identity = _identity(run, attempt, sha)
    if type(summary) is not PreliminarySummary:
        _deny()
    n = summary.preliminary_scored
    forecasts, abstentions = summary.forecasts, summary.abstentions
    cohort = _cohort_key(summary.round_number)
    if (
        summary.classification != CLASSIFICATION
        or any(type(x) is not int for x in (
            summary.tracked_fixtures, summary.forecasts, summary.abstentions,
            n, summary.excluded_forecasts,
        ))
        or summary.tracked_fixtures != 8
        or not 1 <= forecasts <= 8 or not 0 <= abstentions <= 7
        or forecasts + abstentions != 8
        or not 1 <= n <= forecasts or summary.excluded_forecasts != forecasts - n
        or (summary.round_number == 15 and ((forecasts, abstentions) != (6, 2) or n > 4))
        or summary.forecast_coverage != forecasts / 8
        or summary.evaluated_forecast_fraction != n / forecasts
        or any(x is not False for x in (
            summary.played_final_attested, summary.kdk_clearance_attested,
            summary.provider_receipts_authenticated, summary.settlement_authorized,
            summary.model_approved, summary.publication_authorized, summary.holdout_2025_26_read,
        ))
    ):
        _deny()
    metrics = (
        summary.mean_log_loss, summary.mean_brier, summary.mean_rps,
        summary.prior_log_loss, summary.prior_brier, summary.prior_rps,
    )
    if (
        any(type(x) not in (float, int) or not isfinite(x) for x in metrics)
        or not 0 <= metrics[0] <= 35
        or not 0 <= metrics[1] <= 2.000000001
        or not 0 <= metrics[2] <= 2.000000001
        or abs(metrics[3] - log(3)) >= 1e-9
        or abs(metrics[4] - 2 / 3) >= 1e-9
        or not .222222221 <= metrics[5] <= .555555557
    ):
        _deny()
    values = (*identity, cohort, 8, forecasts, abstentions, n, forecasts - n, *metrics)
    # The caller supplies the existing TLS-pinned connection with read-only
    # default. Override for this transaction only, after all network checks.
    # Text float8 output can be rounded by server/session extra_float_digits=0.
    # Binary results preserve the exact stored IEEE-754 value without a tolerance
    # or global database/session setting changes.
    phase = "TRANSACTION"
    try:
        with connection as conn, conn.cursor(binary=True) as cur:
            cur.execute("set transaction isolation level read committed read write")
            phase = "COHORT"
            # Serialize aggregate writers and take a fresh snapshot after the lock.
            cur.execute(
                "lock table ff_private.ff_m4_preliminary_metrics in share row exclusive mode"
            )
            require_unstored_cohort(cur, summary.round_number)
            phase = "INSERT"
            cur.execute(
                """insert into ff_private.ff_m4_preliminary_metrics (
                     github_run_id,github_run_attempt,code_sha,cohort,
                     tracked_fixtures,forecasts,abstentions,preliminary_scored,excluded_forecasts,
                     mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps
                   ) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", values,
            )
            phase = "READBACK"
            cur.execute(
                """select github_run_id,github_run_attempt,code_sha,cohort,
                          tracked_fixtures,forecasts,abstentions,
                          preliminary_scored,excluded_forecasts,
                          mean_log_loss,mean_brier,mean_rps,prior_log_loss,prior_brier,prior_rps
                   from ff_private.ff_m4_preliminary_metrics
                   where github_run_id=%s and github_run_attempt=%s""", identity[:2],
            )
            if cur.fetchall() != [values]:
                _deny()
            phase = "COMMIT"
    except Exception:
        raise PreliminaryStorageRefused(phase) from None
    # The connection context committed successfully; never emit metric values.
    return store_receipt(run, attempt, sha)


def store_receipt(run, attempt, sha):
    _identity(run, attempt, sha)
    return {
        "kind": RECEIPT_KIND, "runId": run, "runAttempt": attempt, "codeSha": sha,
        "aggregateOnlyWrite": True, "playedFinalAttested": False,
        "settlementAuthorized": False, "publicationAuthorized": False,
        "holdout2025_26Read": False,
    }


def validate_receipt(raw, run, attempt, sha):
    def unique_pairs(pairs):
        row = {}
        for key, value in pairs:
            if key in row:
                _deny()
            row[key] = value
        return row

    if type(raw) is not bytes or not 100 <= len(raw) <= 1024:
        _deny()
    try:
        row = json.loads(raw.decode("ascii"), object_pairs_hook=unique_pairs)
    except (ValueError, RecursionError):
        _deny()
    expected = store_receipt(run, attempt, sha)
    if type(row) is not dict or set(row) != set(expected):
        _deny()
    if any(type(row[k]) is not type(v) or row[k] != v for k, v in expected.items()):
        _deny()


if __name__ == "__main__":
    import os
    import sys

    try:
        if len(sys.argv) != 2 or os.environ.get("M4_RESULT_READONLY_MODE") != STORE_MODE:
            _deny()
        validate_receipt(
            Path(sys.argv[1]).read_bytes(), os.environ["GITHUB_RUN_ID"],
            os.environ["GITHUB_RUN_ATTEMPT"], os.environ["GITHUB_SHA"],
        )
    except Exception:
        sys.exit("FAIL: invalid private aggregate storage receipt")
    print("M4_PRIVATE_PRELIMINARY_AGGREGATE_STORED")

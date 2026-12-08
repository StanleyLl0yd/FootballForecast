"""Synthetic aggregate-only persistence and public receipt refusal."""
from dataclasses import replace
from json import dumps
from math import log
from unittest.mock import MagicMock

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_preliminary_metrics_store import (
    CLASSIFICATION,
    PreliminaryStorageRefused,
    store_receipt,
    store_summary,
    validate_receipt,
)
from football_forecast.evaluation.m4_preliminary_provider_evaluation import PreliminarySummary

IDENTITY = ("900001", "1", "a" * 40)
VALUES = (900001, 1, "a" * 40, "RPL_2026_27_R15", 8, 6, 2, 2, 4,
          .5, .3, .2, log(3), 2 / 3, 5 / 9)


def _summary():
    return PreliminarySummary(CLASSIFICATION, 8, 6, 2, 2, 4, .75, 2 / 6,
                              .5, .3, .2, log(3), 2 / 3, 5 / 9)


def _connection():
    driver = MagicMock()
    conn = driver.__enter__.return_value
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchone.return_value = (False,)
    cur.fetchall.return_value = [VALUES]
    return driver, cur


def test_single_aggregate_transaction_and_readback():
    driver, cur = _connection()
    assert store_summary(driver, _summary(), *IDENTITY) == store_receipt(*IDENTITY)
    driver.__enter__.return_value.cursor.assert_called_once_with(binary=True)
    assert cur.execute.call_count == 5
    assert cur.execute.call_args_list[0].args == (
        "set transaction isolation level read committed read write",
    )
    assert cur.execute.call_args_list[1].args[0] == (
        "lock table ff_private.ff_m4_preliminary_metrics in share row exclusive mode"
    )
    assert "where cohort=%s" in cur.execute.call_args_list[2].args[0]
    assert cur.execute.call_args_list[2].args[1] == ("RPL_2026_27_R15",)
    assert cur.execute.call_args_list[3].args[1] == VALUES
    assert cur.execute.call_args_list[4].args[1] == VALUES[:2]
    assert all("ff_m4_preliminary_metrics" in x.args[0]
               for x in cur.execute.call_args_list[1:])
    assert driver.__exit__.call_args.args == (None, None, None)


@pytest.mark.parametrize("existing", [(True,), None, (), (0,), [False]])
def test_existing_or_unknown_cohort_refuses_before_insert(existing):
    driver, cur = _connection()
    cur.fetchone.return_value = existing
    with pytest.raises(PreliminaryStorageRefused) as exc:
        store_summary(driver, _summary(), *IDENTITY)
    assert exc.value.phase == "COHORT"
    assert cur.execute.call_count == 3
    assert driver.__exit__.call_args.args[0] is DataError


def test_failed_readback_propagates_rollback():
    driver, cur = _connection()
    cur.fetchall.return_value = []
    with pytest.raises(PreliminaryStorageRefused) as exc:
        store_summary(driver, _summary(), *IDENTITY)
    assert exc.value.phase == "READBACK"
    assert driver.__exit__.call_args.args[0] is DataError


@pytest.mark.parametrize("phase,index", [
    ("TRANSACTION", 0), ("COHORT", 1), ("COHORT", 2),
    ("INSERT", 3), ("READBACK", 4), ("COMMIT", 5),
])
def test_storage_error_reports_only_fixed_phase(phase, index):
    driver, cur = _connection()
    error = RuntimeError("synthetic private SQL payload")
    if index < 5:
        cur.execute.side_effect = [None] * index + [error]
    else:
        driver.__exit__.side_effect = error
    with pytest.raises(PreliminaryStorageRefused) as exc:
        store_summary(driver, _summary(), *IDENTITY)
    assert exc.value.phase == phase
    assert str(exc.value) == "M4 preliminary aggregate storage refused"
    assert exc.value.__suppress_context__ is True
    if index < 5:
        assert driver.__exit__.call_args.args[0] is RuntimeError


@pytest.mark.parametrize("changes", [
    {"preliminary_scored": 5}, {"excluded_forecasts": 5},
    {"round_number": 17}, {"round_number": 18}, {"round_number": "15"},
    {"mean_log_loss": float("nan")}, {"mean_brier": float("inf")},
    {"prior_log_loss": 2.0}, {"settlement_authorized": True},
    {"model_approved": True}, {"played_final_attested": True},
    {"publication_authorized": True}, {"holdout_2025_26_read": True},
])
def test_invalid_aggregate_refused_before_transaction(changes):
    driver, _ = _connection()
    with pytest.raises(DataError):
        store_summary(driver, replace(_summary(), **changes), *IDENTITY)
    driver.__enter__.assert_not_called()


def test_receipt_allows_only_fixed_marker_and_identity():
    receipt = store_receipt(*IDENTITY)
    validate_receipt(dumps(receipt).encode(), *IDENTITY)
    for patch in (
        {"aggregateOnlyWrite": 1}, {"meanLogLoss": .5}, {"preliminaryScored": 2},
        {"runAttempt": "2"}, {"settlementAuthorized": True},
    ):
        with pytest.raises(DataError):
            validate_receipt(dumps(receipt | patch).encode(), *IDENTITY)
    with pytest.raises(DataError):
        validate_receipt(b'{"aggregateOnlyWrite":false,' + dumps(receipt).encode()[1:], *IDENTITY)

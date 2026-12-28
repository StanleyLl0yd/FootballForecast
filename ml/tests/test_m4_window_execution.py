import unittest
from contextlib import contextmanager
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID

from football_forecast.research.m4_window_dispatch import VerifiedDispatch
from football_forecast.research.m4_window_execution import (
    ClaimedExecution,
    DeploymentIdentity,
    ExecutionRefused,
    claim_once,
    execution_claim_sql,
    execution_insert_sql,
)

REQUEST = UUID("cced178a-a915-42b2-8979-97ad35f03824")
DISPATCH = VerifiedDispatch(REQUEST, "OWNER", datetime(2026, 12, 21, tzinfo=UTC))
IDENTITY = DeploymentIdentity("c" * 40, "prj_Synthetic123", "dpl_Synthetic123")


def connection(row, *, commit_error=False):
    conn = Mock()
    conn.autocommit = True
    conn.info = SimpleNamespace(transaction_status=0)
    events = []
    cursor = Mock()
    cursor.execute.return_value.fetchone.return_value = row

    @contextmanager
    def transaction():
        events.append("begin")
        yield
        if commit_error:
            raise RuntimeError("synthetic commit failure")
        events.append("commit")

    @contextmanager
    def open_cursor():
        yield cursor

    conn.transaction.side_effect = transaction
    conn.cursor.side_effect = open_cursor
    return conn, cursor, events


class TestClaimOnce(unittest.TestCase):
    def test_claim_is_committed_before_return(self):
        conn, cursor, events = connection((REQUEST,))
        result = claim_once(conn, DISPATCH, IDENTITY)
        self.assertEqual(result, ClaimedExecution(REQUEST, IDENTITY.code_sha))
        self.assertEqual(events, ["begin", "commit"])
        sql, values = cursor.execute.call_args.args
        self.assertIn("on conflict (request_id) do nothing", sql)
        self.assertEqual(values, (REQUEST, "OWNER", IDENTITY.code_sha,
                                  IDENTITY.project_id, IDENTITY.deployment_id,
                                  DISPATCH.issued_at))

    def test_replay_is_not_admitted(self):
        conn, _, events = connection(None)
        self.assertIsNone(claim_once(conn, DISPATCH, IDENTITY))
        self.assertEqual(events, ["begin", "commit"])

    def test_commit_failure_never_returns_claim(self):
        conn, _, events = connection((REQUEST,), commit_error=True)
        with self.assertRaisesRegex(RuntimeError, "synthetic commit failure"):
            claim_once(conn, DISPATCH, IDENTITY)
        self.assertEqual(events, ["begin"])

    def test_nested_transaction_is_refused_before_sql(self):
        for auto, status in ((False, 0), (True, 2), (True, 3)):
            with self.subTest(auto=auto, status=status):
                conn, cursor, events = connection((REQUEST,))
                conn.autocommit = auto
                conn.info.transaction_status = status
                with self.assertRaises(ExecutionRefused):
                    claim_once(conn, DISPATCH, IDENTITY)
                self.assertEqual(events, [])
                cursor.execute.assert_not_called()

    def test_invalid_identity_or_unexpected_database_row(self):
        for fields in (("bad", IDENTITY.project_id, IDENTITY.deployment_id),
                       (IDENTITY.code_sha, "other", IDENTITY.deployment_id),
                       (IDENTITY.code_sha, IDENTITY.project_id, "other")):
            with self.subTest(fields=fields), self.assertRaises(ExecutionRefused):
                DeploymentIdentity(*fields)
        conn, _, events = connection(("wrong-request",))
        with self.assertRaises(ExecutionRefused):
            claim_once(conn, DISPATCH, IDENTITY)
        self.assertEqual(events, ["begin"])

    def test_fixed_lineage_sql_for_legacy_and_claimed_writes(self):
        template = (
            "insert into private_table (a,@lineage_columns@,b) "
            "values (%s,@lineage_values@,%s)"
        )
        self.assertEqual(
            execution_insert_sql(template, claimed=False),
            "insert into private_table (a,code_sha,github_run_id,github_run_attempt,b) "
            "values (%s,%s,%s,%s,%s)",
        )
        self.assertEqual(
            execution_insert_sql(template, claimed=True),
            "insert into private_table (a,code_sha,vercel_execution_id,b) values (%s,%s,%s,%s)",
        )
        with self.assertRaises(ExecutionRefused):
            execution_insert_sql(template + "@lineage_values@", claimed=True)

    def test_fixed_claim_sql_for_d2_d3a_writes(self):
        template = (
            "insert into private_table (a@execution_claim_column@) "
            "values (%s@execution_claim_value@)"
        )
        self.assertEqual(
            execution_claim_sql(template, claimed=False),
            "insert into private_table (a) values (%s)",
        )
        self.assertEqual(
            execution_claim_sql(template, claimed=True),
            "insert into private_table (a,vercel_execution_id) values (%s,%s)",
        )
        with self.assertRaises(ExecutionRefused):
            execution_claim_sql(template + "@execution_claim_value@", claimed=True)
        with self.assertRaises(ExecutionRefused):
            execution_claim_sql("insert into private_table (a) values (%s)", claimed=False)

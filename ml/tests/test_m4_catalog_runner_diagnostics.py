"""Static catalog runner diagnostics never include source or DB error details."""
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

RUNNER = Path(__file__).resolve().parents[2] / "scripts/m4-current-catalog.py"
SPEC = importlib.util.spec_from_file_location("catalog_runner_diagnostics", RUNNER)
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


class TestCatalogRunnerDiagnostics(unittest.TestCase):
    def test_fixed_source_reason_without_details(self):
        for exc, reason in (
            (HTTPError("private-url", 503, "private-message", None, None), "HTTP"),
            (URLError(TimeoutError("private-message")), "TIMEOUT"),
            (URLError("private-message"), "NETWORK"),
            (TimeoutError("private-message"), "TIMEOUT"),
            (ValueError("private-message"), "VALIDATION"),
            (RuntimeError("private-message"), "FAILURE"),
        ):
            with self.subTest(reason=reason):
                with self.assertRaisesRegex(
                    runner.CatalogRefused, f"^CURRENT_RPL_CATALOG_RSSSF_{reason}$"
                ):
                    runner.execute_stage("RSSSF", lambda: self.raise_error(exc))

    @staticmethod
    def raise_error(exc):
        raise exc

    def test_stages_stop_before_next_request_or_write(self):
        with patch.object(sys, "argv", ["m4-current-catalog.py", "persist"]):
            for stage in ("RSSSF", "MATCHTV", "CORROBORATE", "PERSIST"):
                with self.subTest(stage=stage):
                    failed = RuntimeError("private-message")
                    results = [b"rsssf", b"matchtv"]
                    if stage == "RSSSF":
                        results[0] = failed
                    elif stage == "MATCHTV":
                        results[1] = failed
                    with (
                        patch.object(runner, "fetch", side_effect=results) as fetch,
                        patch.object(runner, "corroborate_current_catalog") as corroborate,
                        patch.object(runner, "persist") as persist,
                    ):
                        if stage == "CORROBORATE":
                            corroborate.side_effect = failed
                        elif stage == "PERSIST":
                            persist.side_effect = failed
                        with self.assertRaisesRegex(
                            runner.CatalogRefused, f"^CURRENT_RPL_CATALOG_{stage}_FAILURE$"
                        ):
                            runner.main()
                        self.assertEqual(fetch.call_count, 1 if stage == "RSSSF" else 2)
                        self.assertEqual(corroborate.called, stage in ("CORROBORATE", "PERSIST"))
                        self.assertEqual(persist.called, stage == "PERSIST")

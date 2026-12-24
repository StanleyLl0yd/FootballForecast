import hmac
import importlib.util
import json
import unittest
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch
from uuid import uuid4
from wsgiref.util import setup_testing_defaults

from football_forecast.research.m4_window_dispatch import DOMAIN
from football_forecast.research.m4_window_wsgi import window_application

CONFIG = {
    "M4_WINDOW_RUNTIME_AUTHORIZED": "true",
    "VERCEL": "1",
    "VERCEL_ENV": "production",
    "VERCEL_GIT_PROVIDER": "github",
    "VERCEL_GIT_REPO_ID": "1422508335",
    "VERCEL_GIT_COMMIT_REF": "main",
    "VERCEL_GIT_COMMIT_SHA": "c" * 40,
    "VERCEL_PROJECT_ID": "prj_Synthetic123",
    "M4_WINDOW_PROJECT_ID": "prj_Synthetic123",
    "VERCEL_DEPLOYMENT_ID": "dpl_Synthetic456",
    "M4_WINDOW_OWNER_KEY": (b"a" * 32).hex(),
    "M4_WINDOW_SCHEDULER_KEY": (b"b" * 32).hex(),
}


class TestWindowWSGI(unittest.TestCase):
    def request(self, **overrides):
        request_id = str(uuid4())
        stamp = int(datetime.now(UTC).timestamp())
        body = json.dumps({
            "version": 1, "origin": "OWNER", "request_id": request_id,
            "issued_at": stamp, "purpose": "WINDOW_CAPTURE",
        }).encode()
        signature = hmac.digest(
            b"a" * 32, DOMAIN + f"OWNER\n{request_id}\n{stamp}".encode(), "sha256",
        ).hex()
        self.execute = Mock(return_value="M4_WINDOW_CYCLE_COMPLETED_PRIVATE")
        app = window_application(self.execute, CONFIG)
        environ = {}
        setup_testing_defaults(environ)
        environ.update({
            "PATH_INFO": "/api/m4-window", "REQUEST_METHOD": "POST",
            "CONTENT_LENGTH": str(len(body)), "CONTENT_TYPE": "application/json",
            "HTTP_X_M4_SIGNATURE": signature, "wsgi.input": BytesIO(body), **overrides,
        })
        start_response = Mock()
        result = b"".join(app(environ, start_response))
        status, headers = start_response.call_args.args
        self.assertEqual(dict(headers)["Cache-Control"], "no-store")
        self.assertEqual(dict(headers)["X-Content-Type-Options"], "nosniff")
        if environ["REQUEST_METHOD"] != "HEAD":
            self.assertEqual(int(dict(headers)["Content-Length"]), len(result))
        return status, result, dict(headers)

    def test_real_wsgi_request_mapping(self):
        status, body, _ = self.request()
        self.assertEqual(status, "200 OK")
        self.assertEqual(body, b"M4_WINDOW_CYCLE_COMPLETED_PRIVATE")
        self.execute.assert_called_once()

    def test_nonowner_unsigned_and_invalid_paths(self):
        for overrides in (
            {"HTTP_X_M4_SIGNATURE": ""},
            {"HTTP_X_M4_SIGNATURE": "a" * 64 + "," + "a" * 64},
            {"PATH_INFO": "/other"},
            {"QUERY_STRING": "match=123"},
        ):
            with self.subTest(overrides=overrides):
                status, body, _ = self.request(**overrides)
                self.assertEqual(status, "403 Forbidden")
                self.assertEqual(body, b"M4_DISPATCH_REFUSED")
                self.execute.assert_not_called()

    def test_head_options_and_get_do_not_execute(self):
        for method in ("HEAD", "OPTIONS", "GET"):
            status, body, headers = self.request(REQUEST_METHOD=method)
            self.assertEqual(status, "405 Method Not Allowed")
            self.assertEqual(headers["Allow"], "POST")
            self.assertEqual(body, b"" if method == "HEAD" else b"M4_DISPATCH_METHOD_REFUSED")
            self.execute.assert_not_called()


    def test_entrypoint_delegates_to_shared_serialized_runner(self):
        path = Path(__file__).resolve().parents[2] / "scripts/m4-vercel-window.py"
        spec = importlib.util.spec_from_file_location("window_entrypoint_test", path)
        entrypoint = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(entrypoint)
        runner_spec = Mock()
        runner = Mock()
        runner.connect.return_value = MagicMock()
        conn = runner.connect.return_value.__enter__.return_value
        dispatch, identity = Mock(), Mock()
        with (
            patch.object(entrypoint.importlib.util, "spec_from_file_location",
                         return_value=runner_spec),
            patch.object(entrypoint.importlib.util, "module_from_spec", return_value=runner),
        ):
            self.assertEqual(entrypoint.execute(dispatch, identity),
                             runner.execute_serialized_cycle.return_value)
        runner_spec.loader.exec_module.assert_called_once_with(runner)
        runner.execute_serialized_cycle.assert_called_once_with(
            conn, dispatch=dispatch, identity=identity,
        )
        runner.connect.return_value.__exit__.assert_called_once()

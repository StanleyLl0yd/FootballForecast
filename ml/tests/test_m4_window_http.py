import hmac
import json
import unittest
from datetime import UTC, datetime
from unittest.mock import Mock

from football_forecast.research.m4_window_dispatch import DOMAIN
from football_forecast.research.m4_window_http import admit_http

NOW = datetime(2026, 12, 22, tzinfo=UTC)
UUID = "cced178a-a915-42b2-8979-97ad35f03824"
ENV = {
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


class TestWindowHTTP(unittest.TestCase):
    def request(self, origin="OWNER", key=b"a" * 32, **overrides):
        body = json.dumps({
            "version": 1, "origin": origin, "request_id": UUID,
            "issued_at": int(NOW.timestamp()), "purpose": "WINDOW_CAPTURE",
        }).encode()
        self.read = Mock(return_value=body)
        self.execute = Mock(return_value="M4_WINDOW_CYCLE_COMPLETED_PRIVATE")
        signed = f"{origin}\n{UUID}\n{int(NOW.timestamp())}".encode()
        return admit_http(**{
            "method": "POST", "query": "", "content_type": "application/json",
            "content_length": str(len(body)), "transfer_encoding": "",
            "signature": hmac.digest(key, DOMAIN + signed, "sha256").hex(),
            "read_body": self.read, "env": ENV, "execute": self.execute,
            "now": lambda: NOW, **overrides,
        })

    def test_both_scoped_origins_reach_executor(self):
        for origin, key in (("OWNER", b"a" * 32), ("SCHEDULE", b"b" * 32)):
            self.assertEqual(self.request(origin, key),
                             (200, "M4_WINDOW_CYCLE_COMPLETED_PRIVATE"))
            dispatch, identity = self.execute.call_args.args
            self.assertEqual(dispatch.origin, origin)
            self.assertEqual(identity.code_sha, ENV["VERCEL_GIT_COMMIT_SHA"])
            self.assertEqual(identity.deployment_id, ENV["VERCEL_DEPLOYMENT_ID"])

    def test_malformed_transport_rejected_without_read(self):
        for invalid in (
            {"method": "GET"}, {"query": "fixture=all"},
            {"content_type": "text/plain"}, {"content_length": "513"},
            {"content_length": "01"}, {"content_length": "1,2"},
            {"transfer_encoding": "chunked"}, {"signature": "bad"},
        ):
            with self.subTest(invalid=invalid):
                self.assertIn(self.request(**invalid)[0], (403, 405))
                self.read.assert_not_called()
                self.execute.assert_not_called()

    def test_disabled_or_wrong_deployment_refuses_before_read(self):
        for name, value in (
            ("M4_WINDOW_RUNTIME_AUTHORIZED", "false"), ("VERCEL", ""),
            ("VERCEL_ENV", "preview"), ("VERCEL_GIT_PROVIDER", "other"),
            ("VERCEL_GIT_REPO_ID", "other"), ("VERCEL_GIT_COMMIT_REF", "feature"),
            ("VERCEL_GIT_COMMIT_SHA", "bad"), ("VERCEL_PROJECT_ID", "prj_OtherProject"),
            ("VERCEL_DEPLOYMENT_ID", ""), ("M4_WINDOW_OWNER_KEY", "invalid"),
        ):
            with self.subTest(name=name):
                self.assertEqual(self.request(env={**ENV, name: value})[0], 403)
                self.read.assert_not_called()
                self.execute.assert_not_called()

    def test_bad_signature_wrong_key_and_short_body_never_execute(self):
        for overrides in (
            {"signature": "0" * 64}, {"key": b"b" * 32},
            {"content_length": "1"}, {"read_body": lambda _: b""},
        ):
            self.assertEqual(self.request(**overrides)[0], 403)
            self.execute.assert_not_called()

    def test_static_result_mapping_and_private_failure(self):
        for marker, status in (
            ("M4_WINDOW_BUSY", 409), ("M4_WINDOW_REPLAY_REFUSED", 409),
            ("M4_WINDOW_PARTIAL_FAILURE", 503), ("M4_WINDOW_NOT_INSTALLED", 503),
        ):
            self.assertEqual(
                self.request(execute=lambda *_, marker=marker: marker), (status, marker)
            )

        def fail(*_):
            raise RuntimeError("private db password")
        for execute in (fail, lambda *_: "private detail"):
            self.assertEqual(self.request(execute=execute),
                             (503, "M4_WINDOW_CYCLE_REFUSED"))

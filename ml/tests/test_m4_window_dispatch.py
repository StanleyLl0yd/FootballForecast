import hmac
import json
import unittest
from datetime import UTC, datetime, timedelta, timezone

from football_forecast.research.m4_window_dispatch import (
    DOMAIN,
    MAX_BODY_BYTES,
    DispatchRefused,
    verify_dispatch,
)

NOW = datetime(2026, 12, 21, 12, tzinfo=UTC)
OWNER = b"a" * 32  # synthetic test key only
SCHEDULER = b"b" * 32
REQUEST_ID = "cced178a-a915-42b2-8979-97ad35f03824"


def payload(**overrides):
    return json.dumps({
        "version": 1, "origin": "OWNER", "request_id": REQUEST_ID,
        "issued_at": int(NOW.timestamp()), "purpose": "WINDOW_CAPTURE", **overrides,
    }).encode()


def sign(body, key=OWNER):
    message = json.loads(body)
    fields = f"{message['origin']}\n{message['request_id']}\n{message['issued_at']}".encode()
    return hmac.digest(key, DOMAIN + fields, "sha256").hex()


def verify(body, signature=None, **kwargs):
    return verify_dispatch(body, sign(body) if signature is None else signature, **{
        "owner_key": OWNER, "scheduler_key": SCHEDULER, "now": NOW, **kwargs,
    })


class TestWindowDispatch(unittest.TestCase):
    def test_scoped_owner_and_scheduler_dispatch(self):
        owner = verify(payload())
        scheduled = payload(origin="SCHEDULE")
        scheduler = verify(scheduled, sign(scheduled, SCHEDULER))
        self.assertEqual(str(owner.request_id), REQUEST_ID)
        self.assertEqual(owner.issued_at, NOW)
        self.assertTrue(owner.extra_check)
        self.assertFalse(scheduler.extra_check)

    def test_cross_origin_key_refused(self):
        for origin, key in (("OWNER", SCHEDULER), ("SCHEDULE", OWNER)):
            with self.subTest(origin=origin):
                body = payload(origin=origin)
                with self.assertRaisesRegex(DispatchRefused, "^M4_DISPATCH_REFUSED$"):
                    verify(body, sign(body, key))

    def test_signed_time_bound(self):
        for delta, accepted in ((-60, True), (-61, False), (5, True), (6, False)):
            with self.subTest(delta=delta):
                body = payload(issued_at=int(NOW.timestamp()) + delta)
                if accepted:
                    self.assertEqual(verify(body).issued_at, NOW + timedelta(seconds=delta))
                else:
                    with self.assertRaises(DispatchRefused):
                        verify(body)

    def test_unapproved_fields_or_values_refused(self):
        for overrides in (
            {"version": True}, {"version": 2}, {"issued_at": True}, {"issued_at": 1.5},
            {"origin": "GITHUB"}, {"origin": []}, {"purpose": "BACKFILL"},
            {"request_id": "00000000-0000-0000-0000-000000000000"},
            {"request_id": REQUEST_ID.upper()}, {"request_id": [REQUEST_ID]},
            {"code_sha": "a" * 40}, {"extra_check": True}, {"fixture": "synthetic"},
        ):
            with self.subTest(overrides=overrides):
                with self.assertRaisesRegex(DispatchRefused, "^M4_DISPATCH_REFUSED$"):
                    verify(payload(**overrides))

    def test_bad_body_refused(self):
        for body in (
            b"", b"\xff", b"[]", b"{", b" " * (MAX_BODY_BYTES + 1),
            payload().replace(b'"version": 1', b'"version": 1, "version": 1'),
        ):
            with self.subTest(body=body):
                with self.assertRaisesRegex(DispatchRefused, "^M4_DISPATCH_REFUSED$"):
                    verify(body, "a" * 64)

    def test_canonical_signature_and_domain_separation(self):
        body = payload()
        for candidate in (
            sign(body)[:-1], "g" * 64, hmac.digest(OWNER, body, "sha256").hex(),
        ):
            with self.subTest(candidate=candidate):
                with self.assertRaises(DispatchRefused):
                    verify(body, candidate)
        normalized = json.dumps(json.loads(body), sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(verify(normalized, sign(body)), verify(body))
        with self.assertRaises(DispatchRefused):
            verify(payload(issued_at=int(NOW.timestamp()) - 1), sign(body))

    def test_bad_trusted_configuration_fails_closed(self):
        for kwargs in (
            {"owner_key": b"short"}, {"scheduler_key": b""}, {"scheduler_key": OWNER},
            {"now": NOW.replace(tzinfo=None)},
            {"now": NOW.astimezone(timezone(timedelta(hours=3)))},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(DispatchRefused):
                    verify(payload(), **kwargs)

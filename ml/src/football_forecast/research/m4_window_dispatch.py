"""Authentication contract for non-GitHub window-capture requests.

Only trusted servers sign requests. Authenticated requests still need an
atomic, durable single-use claim and the shared database executor lock.
This module neither connects to the database nor grants permission to write.
"""
import hmac
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

MAX_BODY_BYTES = 512
MAX_AGE_SECONDS = 60
MAX_FUTURE_SECONDS = 5
DOMAIN = b"footballforecast:m4-window-dispatch:v1\n"
_KEYS = {"version", "origin", "request_id", "issued_at", "purpose"}


class DispatchRefused(ValueError):
    """Static refusal; never include request fields or credentials."""


@dataclass(frozen=True, slots=True)
class VerifiedDispatch:
    request_id: UUID
    origin: str
    issued_at: datetime

    @property
    def extra_check(self) -> bool:
        return self.origin == "OWNER"


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DispatchRefused("M4_DISPATCH_REFUSED")
        result[key] = value
    return result


def verify_dispatch(
    body: bytes, signature: str, *, owner_key: bytes, scheduler_key: bytes, now: datetime,
) -> VerifiedDispatch:
    """Verify a bounded fixed-field HMAC with separately scoped signing keys.

    `now` must come from the trusted request handler, never the request body.
    Only the owner web server may sign OWNER after validating the live owner
    session and request origin; only the scheduler signs SCHEDULE.
    Even a valid signature is not proof of a fresh single-use execution.
    """
    if (
        not isinstance(body, bytes) or not 0 < len(body) <= MAX_BODY_BYTES
        or not isinstance(signature, str) or not re.fullmatch(r"[a-f0-9]{64}", signature)
        or not isinstance(now, datetime) or now.tzinfo != UTC
        or not all(isinstance(key, bytes) and 32 <= len(key) <= 128
                   for key in (owner_key, scheduler_key))
        or hmac.compare_digest(owner_key, scheduler_key)
    ):
        raise DispatchRefused("M4_DISPATCH_REFUSED")
    try:
        payload = json.loads(body.decode("utf-8"), object_pairs_hook=_unique_object)
        if (
            type(payload) is not dict or payload.keys() != _KEYS
            or type(payload["version"]) is not int or payload["version"] != 1
            or payload["purpose"] != "WINDOW_CAPTURE"
            or type(payload["origin"]) is not str
            or payload["origin"] not in {"OWNER", "SCHEDULE"}
            or type(payload["issued_at"]) is not int
            or type(payload["request_id"]) is not str
        ):
            raise DispatchRefused("M4_DISPATCH_REFUSED")
        age = now.timestamp() - payload["issued_at"]
        if not -MAX_FUTURE_SECONDS <= age <= MAX_AGE_SECONDS:
            raise DispatchRefused("M4_DISPATCH_REFUSED")
        request_id = UUID(payload["request_id"])
        if request_id.version != 4 or str(request_id) != payload["request_id"]:
            raise DispatchRefused("M4_DISPATCH_REFUSED")
        key = owner_key if payload["origin"] == "OWNER" else scheduler_key
        # JSONB and JavaScript serializers can differ in key ordering and
        # whitespace. The signed fields are unambiguous ASCII after validation;
        # no unrecognized or duplicate JSON keys are admitted.
        message = f"{payload['origin']}\n{request_id}\n{payload['issued_at']}".encode("ascii")
        expected = hmac.digest(key, DOMAIN + message, "sha256").hex()
        if not hmac.compare_digest(expected, signature):
            raise DispatchRefused("M4_DISPATCH_REFUSED")
        return VerifiedDispatch(
            request_id, payload["origin"], datetime.fromtimestamp(payload["issued_at"], UTC),
        )
    except (UnicodeError, ValueError, OverflowError, RecursionError):
        raise DispatchRefused("M4_DISPATCH_REFUSED") from None

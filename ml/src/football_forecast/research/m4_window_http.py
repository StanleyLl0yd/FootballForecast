"""Fail-closed HTTP admission for a window capture, before any database access.

The concrete hosting adapter must use trusted platform environment metadata,
enforce the current deployment authorization at the database, and call the
shared serialized executor. No browser or unsigned scheduler request is admitted.
"""
import re
from collections.abc import Callable, Mapping
from datetime import UTC, datetime

from football_forecast.research.m4_window_dispatch import (
    MAX_BODY_BYTES,
    VerifiedDispatch,
    verify_dispatch,
)
from football_forecast.research.m4_window_execution import DeploymentIdentity

REFUSED = (403, "M4_DISPATCH_REFUSED")
UNAVAILABLE = (503, "M4_WINDOW_CYCLE_REFUSED")
_RESULTS = {
    "M4_WINDOW_CYCLE_COMPLETED_PRIVATE": 200,
    "M4_WINDOW_NOT_INSTALLED": 503,
    "M4_WINDOW_BUSY": 409,
    "M4_WINDOW_REPLAY_REFUSED": 409,
    "M4_WINDOW_PARTIAL_FAILURE": 503,
}


def _key(env: Mapping[str, str], name: str) -> bytes:
    value = env.get(name, "")
    if not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError("M4_RUNTIME_CONFIGURATION")
    return bytes.fromhex(value)


def admit_http(
    *,
    method: str,
    query: str,
    content_type: str,
    content_length: str,
    transfer_encoding: str,
    signature: str,
    read_body: Callable[[int], bytes],
    env: Mapping[str, str],
    execute: Callable[[VerifiedDispatch, DeploymentIdentity], str],
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> tuple[int, str]:
    """Return only fixed status markers; never echo request or exception data."""
    if method != "POST":
        return 405, "M4_DISPATCH_METHOD_REFUSED"
    if (
        query or content_type != "application/json" or transfer_encoding
        or not re.fullmatch(r"[1-9][0-9]{0,2}", content_length)
        or int(content_length) > MAX_BODY_BYTES
        or not re.fullmatch(r"[a-f0-9]{64}", signature)
    ):
        return REFUSED
    try:
        if (
            env.get("M4_WINDOW_RUNTIME_AUTHORIZED") != "true"
            or env.get("VERCEL") != "1"
            or env.get("VERCEL_ENV") != "production"
            or env.get("VERCEL_GIT_PROVIDER") != "github"
            or env.get("VERCEL_GIT_REPO_ID") != "1422508335"
            or env.get("VERCEL_GIT_COMMIT_REF") != "main"
        ):
            return REFUSED
        identity = DeploymentIdentity(
            env.get("VERCEL_GIT_COMMIT_SHA", ""),
            env.get("VERCEL_PROJECT_ID", ""),
            env.get("VERCEL_DEPLOYMENT_ID", ""),
        )
        if identity.project_id != env.get("M4_WINDOW_PROJECT_ID"):
            return REFUSED
        owner_key = _key(env, "M4_WINDOW_OWNER_KEY")
        scheduler_key = _key(env, "M4_WINDOW_SCHEDULER_KEY")
        body = read_body(int(content_length))
        if not isinstance(body, bytes) or len(body) != int(content_length):
            return REFUSED
        dispatch = verify_dispatch(
            body, signature, owner_key=owner_key, scheduler_key=scheduler_key, now=now(),
        )
    except Exception:
        return REFUSED
    # The callback must enforce current deployment authorization and obtain the
    # shared session lock + durable one-use claim before any source access.
    try:
        result = execute(dispatch, identity)
        if result in _RESULTS:
            return _RESULTS[result], result
    except Exception:
        pass
    return UNAVAILABLE

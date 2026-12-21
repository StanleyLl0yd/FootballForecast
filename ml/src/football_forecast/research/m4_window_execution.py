"""Trusted runtime admission for a signed non-GitHub dispatch.

The caller must hold the shared session lock and supply deployment identity
from trusted runtime configuration, never request fields. This adapter is
not an HTTP endpoint and has no production credentials.
"""
import re
from dataclasses import dataclass
from uuid import UUID

from football_forecast.research.m4_window_dispatch import VerifiedDispatch


class ExecutionRefused(ValueError):
    """Static refusal; never expose a credential or private database row."""


@dataclass(frozen=True, slots=True)
class DeploymentIdentity:
    code_sha: str
    project_id: str
    deployment_id: str

    def __post_init__(self):
        if not all(
            isinstance(value, str) and re.fullmatch(pattern, value)
            for value, pattern in (
                (self.code_sha, r"[a-f0-9]{40}"),
                (self.project_id, r"prj_[A-Za-z0-9]{10,128}"),
                (self.deployment_id, r"dpl_[A-Za-z0-9]{10,128}"),
            )
        ):
            raise ExecutionRefused("M4_EXECUTION_IDENTITY_REFUSED")


@dataclass(frozen=True, slots=True)
class ClaimedExecution:
    request_id: UUID
    code_sha: str


def claim_once(conn, dispatch: VerifiedDispatch, identity: DeploymentIdentity):
    """Durably consume an authorized request before any source fetch.

    The database enforces the lock, actual clock, request uniqueness, RLS,
    and append-only provenance. An exception aborts admission, not the
    previously stored forecasts. A replay returns None without a cycle.
    """
    if (
        not isinstance(dispatch, VerifiedDispatch)
        or not isinstance(identity, DeploymentIdentity)
        or conn.autocommit is not True
        or conn.info.transaction_status != 0  # psycopg IDLE; no outer transaction
    ):
        raise ExecutionRefused("M4_EXECUTION_ADMISSION_REFUSED")
    with conn.transaction(), conn.cursor() as cur:
        row = cur.execute(
            """insert into ff_private.ff_m4_window_execution_claims
               (request_id,origin,code_sha,project_id,deployment_id,issued_at)
               values (%s,%s,%s,%s,%s,%s)
               on conflict (request_id) do nothing returning request_id""",
            (dispatch.request_id, dispatch.origin, identity.code_sha,
             identity.project_id, identity.deployment_id, dispatch.issued_at),
        ).fetchone()
        if row is not None and row != (dispatch.request_id,):
            raise ExecutionRefused("M4_EXECUTION_ADMISSION_REFUSED")
    # Reaching this point means the standalone claim transaction committed.
    return None if row is None else ClaimedExecution(dispatch.request_id, identity.code_sha)

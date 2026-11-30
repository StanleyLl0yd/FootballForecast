"""Current-time consistency checking of untrusted proposed receipt archives.

Caller-supplied issuer documents are NOT authenticated by this module.
Successful consistency checking never proves a trusted original verification
instant, archive anchor, publisher fact or operational authority.
"""
from datetime import UTC, datetime
from json import loads

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_issuer_archive_material import UntrustedIssuerArchiveMaterial
from football_forecast.evaluation.m4_receipt_archive_record import (
    UntrustedReceiptArchiveIdentity,
    UntrustedReceiptArchiveRecord,
    prepare_untrusted_receipt_archive_record,
)
from football_forecast.research.m4_github_time_attestation import (
    ACTOR,
    REPO,
    verify_github_time_jwt,
)


def _deny() -> None:
    raise DataError("M4-A6 untrusted live receipt consistency refused")


def check_untrusted_receipt_live_consistency(
    record: UntrustedReceiptArchiveRecord,
    identity: UntrustedReceiptArchiveIdentity,
    receipt_kind: str,
    token: str,
    body: bytes,
    manifest: bytes | None,
    issuer_material: UntrustedIssuerArchiveMaterial,
    observed_at: datetime,
    claimed_issued_at: datetime,
    claimed_verified_at: datetime,
) -> UntrustedReceiptArchiveRecord:
    """Rebuild a proposed record and check signature/claims at real current time.

    The existing live verifier must still reject expired tokens. There is no
    caller-selected verification clock: claimed_verified_at is only an
    untrusted record field. This helper deliberately returns the original
    untrusted record type, with all authority flags false. It is neither an
    authenticated live receipt nor a historical verifier. Its supplied keys,
    observations, execution identity and manifest remain untrusted.
    """
    if (
        type(record) is not UntrustedReceiptArchiveRecord
        or type(record.record_bytes) is not bytes
        or type(record.record_sha256) is not str
        or len(record.record_sha256) != 64
    ):
        _deny()
    expected = prepare_untrusted_receipt_archive_record(
        identity, receipt_kind, token, body, manifest, issuer_material,
        observed_at, claimed_issued_at, claimed_verified_at,
    )
    if record != expected:
        _deny()
    now = datetime.now(UTC)
    if claimed_verified_at > now:
        _deny()
    # Rebuilding the record already validates the bounded issuer JSON,
    # rejects ambiguous key IDs and recomputes the selected fingerprint.
    # Still, those bytes are caller-supplied and may contain an attacker's
    # public key. Passing signature checks cannot authenticate the issuer.
    metadata = loads(expected.record_bytes)
    keys = tuple(loads(issuer_material.jwks_bytes)["keys"])
    env = {
        "GITHUB_REPOSITORY": REPO,
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_ACTOR": ACTOR,
        "GITHUB_SHA": identity.code_sha,
        "GITHUB_RUN_ID": str(identity.run_id),
        "GITHUB_RUN_ATTEMPT": str(identity.run_attempt),
        "GITHUB_EVENT_NAME": identity.event_name,
    }
    try:
        issued, _ = verify_github_time_jwt(
            token, metadata["expectedAudience"], keys, env, observed_at, now,
            workflow_ref=metadata["workflowRef"],
        )
    except DataError:
        raise DataError("M4-A6 untrusted live receipt consistency refused") from None
    if datetime.fromisoformat(issued.replace("Z", "+00:00")) != claimed_issued_at:
        _deny()
    return expected

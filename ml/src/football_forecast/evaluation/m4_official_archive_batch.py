"""Offline structural pairing of proposed official club receipt archive records.

Neither a complete structural batch nor matching digests attest original
verification, publisher semantics, source permission or archive integrity.
Only the opposing-club route is covered; protocol/KDK raw receipts need
their own separately reviewed source and audience contract.
"""
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_club_report_review import OfficialReportClaim
from football_forecast.evaluation.m4_issuer_archive_material import UntrustedIssuerArchiveMaterial
from football_forecast.evaluation.m4_official_witness_binding import (
    prepare_official_witness_bindings,
)
from football_forecast.evaluation.m4_receipt_archive_record import (
    UntrustedReceiptArchiveIdentity,
    UntrustedReceiptArchiveRecord,
    prepare_untrusted_receipt_archive_record,
)
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)

_MAX_AGE = timedelta(minutes=5)


@dataclass(frozen=True, slots=True)
class UntrustedArchiveReceiptInput:
    identity: UntrustedReceiptArchiveIdentity
    token: str = field(repr=False)
    issuer_material: UntrustedIssuerArchiveMaterial = field(repr=False)
    claimed_issued_at: datetime
    claimed_verified_at: datetime


def _deny() -> None:
    raise DataError("M4-A6 untrusted official archive batch refused")


def prepare_untrusted_official_archive_batch(
    fixture: FrozenFixtureIdentity,
    primary: ProviderResultClaim,
    corroboration: ProviderResultClaim,
    witnesses: tuple[OfficialReportClaim, ...],
    bodies: tuple[bytes, ...],
    raw_receipts: tuple[UntrustedArchiveReceiptInput, ...],
    context_receipts: tuple[UntrustedArchiveReceiptInput, ...],
    inspected_at: datetime,
) -> tuple[tuple[UntrustedReceiptArchiveRecord, UntrustedReceiptArchiveRecord], ...]:
    """Rebuild each raw/context pair for the complete opposing-club witness set.

    Output follows witness order. The observation ID and revision must match
    within a pair, but distinct witnesses cannot share an observation ID.
    All four receipts must share the claimed capture and execution identity.
    No JWT signature or signed claim is checked; even swapped distinct tokens
    may pass structural checks. The future trusted verifier must independently
    verify the exact derived audiences, identities, clocks, provenance and
    complete anchored record linkage. Provider receipts are not verified here.
    """
    if (
        type(inspected_at) is not datetime
        or inspected_at.tzinfo != UTC
        or type(witnesses) is not tuple
        or len(witnesses) != 2
        or type(raw_receipts) is not tuple
        or type(context_receipts) is not tuple
        or len(raw_receipts) != 2
        or len(context_receipts) != 2
        or any(
            type(item) is not UntrustedArchiveReceiptInput
            for item in (*raw_receipts, *context_receipts)
        )
    ):
        _deny()
    bindings = prepare_official_witness_bindings(
        fixture, primary, corroboration, witnesses, bodies, inspected_at,
    )
    latest = max(primary.observed_at, corroboration.observed_at,
                 *(w.observed_at for w in witnesses)).astimezone(UTC)
    earliest_witness = min(w.observed_at for w in witnesses).astimezone(UTC)
    pairs = []
    for witness, body, binding, raw, context in zip(
        witnesses, bodies, bindings, raw_receipts, context_receipts, strict=True,
    ):
        raw_record = prepare_untrusted_receipt_archive_record(
            raw.identity, "club_raw", raw.token, body, None,
            raw.issuer_material, witness.observed_at,
            raw.claimed_issued_at, raw.claimed_verified_at,
        )
        context_record = prepare_untrusted_receipt_archive_record(
            context.identity, "official_context", context.token, body,
            binding.manifest_bytes, context.issuer_material, witness.observed_at,
            context.claimed_issued_at, context.claimed_verified_at,
        )
        if (
            raw.identity.fixture_key != fixture.fixture_key
            or replace(raw.identity, archive_record_id=context.identity.archive_record_id)
                != context.identity
            or not raw.claimed_issued_at <= context.claimed_issued_at
                <= raw.claimed_issued_at + _MAX_AGE
            or context.claimed_issued_at < latest.replace(microsecond=0)
            or raw.claimed_verified_at > inspected_at
            or context.claimed_verified_at > inspected_at
            or raw.claimed_verified_at - witness.observed_at > _MAX_AGE
            or context.claimed_verified_at - earliest_witness > _MAX_AGE
        ):
            _deny()
        pairs.append((raw_record, context_record))

    first = raw_receipts[0].identity
    second = raw_receipts[1].identity
    if (
        (first.capture_id, first.code_sha, first.run_id, first.run_attempt, first.event_name)
        != (second.capture_id, second.code_sha, second.run_id, second.run_attempt,
            second.event_name)
        or len({
            first.capture_id, first.observation_id, second.observation_id,
            *(item.identity.archive_record_id for item in (*raw_receipts, *context_receipts)),
        }) != 7
        or len({item.token for item in (*raw_receipts, *context_receipts)}) != 4
    ):
        _deny()
    return tuple(pairs)

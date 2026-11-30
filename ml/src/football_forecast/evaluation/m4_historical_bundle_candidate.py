"""Candidate-only complete six-receipt historical consistency, no trust or I/O."""
from dataclasses import dataclass, field
from datetime import datetime

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_club_report_review import OfficialReportClaim
from football_forecast.evaluation.m4_historical_receipt_candidate import (
    UntrustedArchiveAnchor,
    UntrustedArchiveAuthority,
    check_untrusted_historical_receipt_candidate,
)
from football_forecast.evaluation.m4_official_archive_batch import (
    UntrustedArchiveReceiptInput,
    prepare_untrusted_official_archive_batch,
)
from football_forecast.evaluation.m4_official_witness_binding import (
    prepare_official_witness_bindings,
)
from football_forecast.evaluation.m4_postmatch_sources import (
    A5PostmatchAnchor,
    parse_matchtv_result_candidate,
    parse_openfoot_score_observation,
)
from football_forecast.evaluation.m4_receipt_archive_record import (
    UntrustedReceiptArchiveRecord,
)
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)
from football_forecast.evaluation.m4_result_oidc import (
    MAX_CORROBORATION_BYTES,
    MAX_OBSERVATION_AGE,
    MAX_PRIMARY_BYTES,
)


@dataclass(frozen=True, slots=True)
class UntrustedAnchoredReceiptInput:
    receipt: UntrustedArchiveReceiptInput = field(repr=False)
    record: UntrustedReceiptArchiveRecord = field(repr=False)
    anchor: UntrustedArchiveAnchor = field(repr=False)


@dataclass(frozen=True, slots=True)
class UntrustedHistoricalBundleCheck:
    fixture_key: str
    provider_record_sha256: tuple[str, str]
    witness_record_sha256: tuple[tuple[str, str], tuple[str, str]]
    issuer_authenticated: bool = field(default=False, init=False)
    original_verification_attested: bool = field(default=False, init=False)
    archive_anchored: bool = field(default=False, init=False)
    historical_receipt_verified: bool = field(default=False, init=False)
    publisher_authenticated: bool = field(default=False, init=False)
    played_final_attested: bool = field(default=False, init=False)
    kdk_clearance_attested: bool = field(default=False, init=False)
    settlement_authorized: bool = field(default=False, init=False)
    scoring_authorized: bool = field(default=False, init=False)
    model_approved: bool = field(default=False, init=False)
    publication_authorized: bool = field(default=False, init=False)
    holdout_2025_26_read: bool = field(default=False, init=False)


def _deny() -> None:
    raise DataError("M4-A6 untrusted historical bundle refused")


def _execution(identity):
    return identity.code_sha, identity.run_id, identity.run_attempt, identity.event_name


def check_untrusted_historical_bundle_candidate(
    fixture: FrozenFixtureIdentity,
    primary: ProviderResultClaim,
    corroboration: ProviderResultClaim,
    witnesses: tuple[OfficialReportClaim, ...],
    bodies: tuple[bytes, ...],
    inspected_at: datetime,
    *,
    a5_anchor: A5PostmatchAnchor,
    provider_bodies: tuple[bytes, bytes],
    provider_receipts: tuple[UntrustedAnchoredReceiptInput, UntrustedAnchoredReceiptInput],
    raw_receipts: tuple[UntrustedAnchoredReceiptInput, UntrustedAnchoredReceiptInput],
    context_receipts: tuple[UntrustedAnchoredReceiptInput, UntrustedAnchoredReceiptInput],
    archiver: UntrustedArchiveAuthority,
    timestamp_authority: UntrustedArchiveAuthority,
) -> UntrustedHistoricalBundleCheck:
    """Check all six exact candidate records under ONE unapproved authority pair.

    Raw provider order is OpenFoot then MatchTV; other pairs follow witness
    order. Provider and club workflows have separate run IDs. Reparse both
    provider bodies at their declared original observation times; the supplied
    A5 anchor remains untrusted. No official report parsing, trusted database
    lineage, KDK evidence or durable replay protection is established. This
    result cannot grant even partial settlement authority.
    """
    batches = (provider_receipts, raw_receipts, context_receipts)
    if (
        type(a5_anchor) is not A5PostmatchAnchor
        or type(fixture) is not FrozenFixtureIdentity
        or a5_anchor.fixture != fixture
        or type(primary) is not ProviderResultClaim
        or type(corroboration) is not ProviderResultClaim
        or any(type(batch) is not tuple or len(batch) != 2 for batch in batches)
        or type(provider_bodies) is not tuple
        or len(provider_bodies) != 2
        or any(type(body) is not bytes for body in provider_bodies)
        or not 2 <= len(provider_bodies[0]) <= MAX_PRIMARY_BYTES
        or not 512 <= len(provider_bodies[1]) <= MAX_CORROBORATION_BYTES
    ):
        _deny()
    inputs = (*provider_receipts, *raw_receipts, *context_receipts)
    if any(
        type(item) is not UntrustedAnchoredReceiptInput
        or type(item.receipt) is not UntrustedArchiveReceiptInput
        or type(item.record) is not UntrustedReceiptArchiveRecord
        or type(item.anchor) is not UntrustedArchiveAnchor
        for item in inputs
    ):
        _deny()
    # A signed byte digest cannot establish that the supplied semantic claim
    # was extracted from those bytes. Never upgrade UNKNOWN on either source.
    if (
        parse_openfoot_score_observation(
            provider_bodies[0], a5_anchor, primary.observed_at,
        ) != primary
        or parse_matchtv_result_candidate(
            provider_bodies[1], a5_anchor, corroboration.observed_at,
        ) != corroboration
    ):
        _deny()
    pairs = prepare_untrusted_official_archive_batch(
        fixture, primary, corroboration, witnesses, bodies,
        tuple(item.receipt for item in raw_receipts),
        tuple(item.receipt for item in context_receipts), inspected_at,
    )
    bindings = prepare_official_witness_bindings(
        fixture, primary, corroboration, witnesses, bodies, inspected_at,
    )
    for i, pair in enumerate(pairs):
        if pair != (raw_receipts[i].record, context_receipts[i].record):
            _deny()
    if primary.observed_at > corroboration.observed_at:
        _deny()

    def check(item, kind, body, manifest, observed_at):
        receipt = item.receipt
        result = check_untrusted_historical_receipt_candidate(
            item.record, receipt.identity, kind, receipt.token, body, manifest,
            receipt.issuer_material, observed_at, receipt.claimed_issued_at,
            receipt.claimed_verified_at, anchor=item.anchor, archiver=archiver,
            timestamp_authority=timestamp_authority,
        )
        return result.record_sha256

    provider_digests = []
    for item, kind, claim, body in zip(
        provider_receipts, ("openfoot_raw", "matchtv_raw"),
        (primary, corroboration), provider_bodies, strict=True,
    ):
        provider_digests.append(check(item, kind, body, None, claim.observed_at))
        receipt = item.receipt
        if (
            receipt.identity.fixture_key != fixture.fixture_key
            or receipt.claimed_verified_at > inspected_at
            or receipt.claimed_verified_at - claim.observed_at > MAX_OBSERVATION_AGE
        ):
            _deny()

    first, second = (item.receipt for item in provider_receipts)
    club_identity = raw_receipts[0].receipt.identity
    identities = tuple(item.receipt.identity for item in inputs)
    if (
        _execution(first.identity) != _execution(second.identity)
        or first.identity.run_id == club_identity.run_id
        or first.claimed_issued_at > second.claimed_issued_at
        or any(identity.capture_id != club_identity.capture_id for identity in identities)
        or len({
            club_identity.capture_id,
            first.identity.observation_id, second.identity.observation_id,
            *(item.receipt.identity.observation_id for item in raw_receipts),
            *(identity.archive_record_id for identity in identities),
        }) != 11
        or len({item.receipt.token for item in inputs}) != 6
    ):
        _deny()

    witness_digests = []
    for raw, context, witness, body, binding in zip(
        raw_receipts, context_receipts, witnesses, bodies, bindings, strict=True,
    ):
        witness_digests.append((
            check(raw, "club_raw", body, None, witness.observed_at),
            check(context, "official_context", body, binding.manifest_bytes, witness.observed_at),
        ))
    return UntrustedHistoricalBundleCheck(
        fixture.fixture_key, (provider_digests[0], provider_digests[1]),
        (witness_digests[0], witness_digests[1]),
    )

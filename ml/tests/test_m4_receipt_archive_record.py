"""Synthetic-only canonical archival record linkage tests."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import dumps, loads
from uuid import UUID

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_issuer_archive_material import prepare_untrusted_issuer_archive
from football_forecast.evaluation.m4_receipt_archive_record import (
    UntrustedReceiptArchiveIdentity,
    prepare_untrusted_receipt_archive_record,
)
from football_forecast.research.m4_github_time_attestation import (
    CLUB_REPORT_WORKFLOW,
    ISSUER,
    JWKS,
    POSTMATCH_WORKFLOW,
)

NOW = datetime(2026, 11, 29, tzinfo=UTC)
IDENTITY = UntrustedReceiptArchiveIdentity(
    archive_record_id=UUID(int=1),
    capture_id=UUID(int=2),
    observation_id=UUID(int=3),
    fixture_key="rpl-2026-27-r15-20261120-1630",
    observation_revision=1,
    code_sha="a" * 40,
    run_id=12345,
    run_attempt=1,
    event_name="issue_comment",
)
BODY = b"synthetic body"
MANIFEST = b'{"synthetic":"context"}'


@pytest.fixture(scope="module")
def case():
    signer = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    key = RSAAlgorithm.to_jwk(signer.public_key(), as_dict=True) | {"kid": "synthetic"}
    discovery = dumps({
        "issuer": ISSUER, "jwks_uri": JWKS,
        "id_token_signing_alg_values_supported": ["RS256"],
    }).encode()
    jwks = dumps({"keys": [key]}).encode()
    material = prepare_untrusted_issuer_archive(discovery, jwks, "synthetic", NOW)
    # Deliberately does not include valid OIDC claims. Structural record
    # preparation is NOT JWT verification and never asserts trust.
    token = jwt.encode({"synthetic": "only"}, signer, algorithm="RS256",
                       headers={"kid": "synthetic"})
    return dict(identity=IDENTITY, receipt_kind="official_context", token=token,
                body=BODY, manifest=MANIFEST, issuer_material=material, observed_at=NOW,
                claimed_issued_at=NOW, claimed_verified_at=NOW + timedelta(seconds=1))


@pytest.mark.parametrize("kind,prefix,workflow,detached", [
    ("openfoot_raw", "openfoot-sha256-", POSTMATCH_WORKFLOW, False),
    ("matchtv_raw", "matchtv-sha256-", POSTMATCH_WORKFLOW, False),
    ("club_raw", "club-report-sha256-", CLUB_REPORT_WORKFLOW, False),
    ("official_context", "official-witness-context-v1-sha256-", CLUB_REPORT_WORKFLOW, True),
    ("kdk_scope", "kdk-scope-v1-sha256-", CLUB_REPORT_WORKFLOW, True),
])
def test_exact_audience_and_record_digest(case, kind, prefix, workflow, detached):
    values = case | {"receipt_kind": kind, "manifest": MANIFEST if detached else None}
    result = prepare_untrusted_receipt_archive_record(**values)
    parsed = loads(result.record_bytes)
    assert parsed["expectedAudience"] == (
        "ff-m4-2026-27-" + prefix + sha256(MANIFEST if detached else BODY).hexdigest()
    )
    assert parsed["workflowRef"] == workflow
    assert parsed["tokenSha256"] == sha256(case["token"].encode()).hexdigest()
    assert parsed["bodySha256"] == sha256(BODY).hexdigest()
    assert parsed["manifestSha256"] == (sha256(MANIFEST).hexdigest() if detached else None)
    assert parsed["captureId"] == str(IDENTITY.capture_id)
    assert parsed["observationId"] == str(IDENTITY.observation_id)
    assert parsed["keySha256"] == case["issuer_material"].selected_key_sha256
    assert parsed["jwksSha256"] == case["issuer_material"].jwks_sha256
    assert parsed["claimedVerifiedAt"] == "2026-11-29T00:00:01.000000+00:00"
    assert result.record_sha256 == sha256(result.record_bytes).hexdigest()
    assert result == prepare_untrusted_receipt_archive_record(**values)
    assert result.record_bytes == dumps(
        parsed, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")
    assert case["token"] not in result.record_bytes.decode()
    assert case["token"] not in repr(result)
    for flag in ("issuer_authenticated", "original_verification_attested", "archive_anchored",
                 "historical_receipt_verified", "kdk_clearance_attested", "settlement_authorized",
                 "scoring_authorized", "model_approved", "publication_authorized",
                 "holdout_2025_26_read"):
        assert getattr(result, flag) is False


@pytest.mark.parametrize("change", [
    {"body": BODY + b"changed"},
    {"manifest": MANIFEST + b" "},
    {"identity": replace(IDENTITY, observation_id=UUID(int=4))},
    {"identity": replace(IDENTITY, capture_id=UUID(int=4))},
    {"identity": replace(IDENTITY, archive_record_id=UUID(int=4))},
    {"identity": replace(IDENTITY, run_attempt=2)},
    {"identity": replace(IDENTITY, code_sha="b" * 40)},
    {"identity": replace(IDENTITY, observation_revision=2)},
    {"claimed_verified_at": NOW + timedelta(seconds=2)},
])
def test_changed_claim_changes_entire_record(case, change):
    original = prepare_untrusted_receipt_archive_record(**case)
    changed = prepare_untrusted_receipt_archive_record(**(case | change))
    assert original.record_sha256 != changed.record_sha256


@pytest.mark.parametrize("change", [
    {"receipt_kind": "unknown"},
    {"receipt_kind": "club_raw"},
    {"manifest": None},
    {"manifest": b"x" * 32769},
    {"body": b""},
    {"token": "not-a-token"},
    {"identity": replace(IDENTITY, observation_id=IDENTITY.capture_id)},
    {"identity": replace(IDENTITY, archive_record_id=UUID(int=0))},
    {"identity": replace(IDENTITY, fixture_key="rpl-2025-26-" + "forbidden")},
    {"identity": replace(IDENTITY, run_id=True)},
    {"identity": replace(IDENTITY, run_attempt=0)},
    {"identity": replace(IDENTITY, code_sha="invalid")},
    {"identity": replace(IDENTITY, event_name="pull_request")},
    {"claimed_verified_at": NOW - timedelta(seconds=1)},
    {"claimed_verified_at": NOW + timedelta(minutes=6)},
    {"claimed_issued_at": NOW - timedelta(seconds=1)},
    {"claimed_issued_at": NOW.replace(tzinfo=None)},
])
def test_wrong_role_identity_shape_and_clock_refused(case, change):
    with pytest.raises(DataError):
        prepare_untrusted_receipt_archive_record(**(case | change))


def test_substituted_material_digest_and_token_header_refused(case):
    for material in (
        replace(case["issuer_material"], selected_key_sha256="b" * 64),
        replace(case["issuer_material"], jwks_sha256="c" * 64),
        replace(case["issuer_material"], claimed_retrieved_at=NOW + timedelta(minutes=1)),
    ):
        with pytest.raises(DataError):
            prepare_untrusted_receipt_archive_record(**(case | {"issuer_material": material}))
    signer = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    for header in ({"kid": "different"}, {"kid": "synthetic", "jku": "https://invalid.example"}):
        token = jwt.encode({"synthetic": "only"}, signer, algorithm="RS256", headers=header)
        with pytest.raises(DataError):
            prepare_untrusted_receipt_archive_record(**(case | {"token": token}))

@pytest.fixture(scope="module")
def live_signers():
    return tuple(
        rsa.generate_private_key(public_exponent=65537, key_size=2048)
        for _ in range(2)
    )


def _live_case(live_signers, *, age=2, lifetime=120, claims_update=None,
               wrong_key=False, issued_offset=0):
    from football_forecast.research.m4_github_time_attestation import (
        ACTOR,
        ACTOR_ID,
        ENVIRONMENT,
        REPO,
        REPO_ID,
    )

    signer, other = live_signers
    now = datetime.now(UTC).replace(microsecond=0)
    issued = now - timedelta(seconds=age)
    observed = issued - timedelta(seconds=3)
    key = RSAAlgorithm.to_jwk(
        (other if wrong_key else signer).public_key(), as_dict=True,
    ) | {"kid": "synthetic"}
    discovery = dumps({
        "issuer": ISSUER, "jwks_uri": JWKS,
        "id_token_signing_alg_values_supported": ["RS256"],
    }).encode()
    material = prepare_untrusted_issuer_archive(
        discovery, dumps({"keys": [key]}).encode(), "synthetic", issued,
    )
    stamp = int(issued.timestamp())
    claims = {
        "iss": ISSUER,
        "aud": "ff-m4-2026-27-official-witness-context-v1-sha256-"
               + sha256(MANIFEST).hexdigest(),
        "sub": f"repo:{REPO}:environment:{ENVIRONMENT}",
        "iat": stamp,
        "nbf": stamp,
        "exp": stamp + lifetime,
        "jti": "synthetic-archive-receipt",
        "repository": REPO,
        "repository_id": REPO_ID,
        "actor": ACTOR,
        "actor_id": ACTOR_ID,
        "ref": "refs/heads/main",
        "sha": IDENTITY.code_sha,
        "run_id": str(IDENTITY.run_id),
        "run_attempt": str(IDENTITY.run_attempt),
        "environment": ENVIRONMENT,
        "workflow_ref": CLUB_REPORT_WORKFLOW,
        "event_name": IDENTITY.event_name,
    }
    claims.update(claims_update or {})
    token = jwt.encode(claims, signer, algorithm="RS256", headers={"kid": "synthetic"})
    return dict(
        identity=IDENTITY, receipt_kind="official_context", token=token,
        body=BODY, manifest=MANIFEST, issuer_material=material, observed_at=observed,
        claimed_issued_at=issued + timedelta(seconds=issued_offset),
        claimed_verified_at=issued + timedelta(seconds=1),
    )


def _check_live(values, record=None):
    from football_forecast.evaluation.m4_receipt_live_consistency import (
        check_untrusted_receipt_live_consistency,
    )

    return check_untrusted_receipt_live_consistency(
        prepare_untrusted_receipt_archive_record(**values) if record is None else record,
        **values,
    )


def test_current_consistency_never_promotes_synthetic_issuer(live_signers):
    values = _live_case(live_signers)
    expected = prepare_untrusted_receipt_archive_record(**values)
    result = _check_live(values, expected)
    assert type(result) is type(expected)
    assert result == expected
    for flag in ("issuer_authenticated", "original_verification_attested", "archive_anchored",
                 "historical_receipt_verified", "kdk_clearance_attested", "settlement_authorized",
                 "scoring_authorized", "model_approved", "publication_authorized",
                 "holdout_2025_26_read"):
        assert getattr(result, flag) is False
    assert values["token"] not in repr(result)


@pytest.mark.parametrize("options", [
    {"age": 600, "lifetime": 60},
    {"age": 600, "lifetime": 900},
    {"wrong_key": True},
    {"issued_offset": 1},
    {"claims_update": {"aud": "ff-m4-2026-27-wrong"}},
    {"claims_update": {"run_id": "12346"}},
    {"claims_update": {"run_attempt": "2"}},
    {"claims_update": {"workflow_ref": POSTMATCH_WORKFLOW}},
    {"claims_update": {"sha": "b" * 40}},
    {"claims_update": {"iat": True}},
])
def test_current_consistency_refuses_expired_stale_or_wrong_claims(live_signers, options):
    values = _live_case(live_signers, **options)
    record = prepare_untrusted_receipt_archive_record(**values)
    with pytest.raises(DataError):
        _check_live(values, record)


def test_current_consistency_refuses_changed_record_and_future_clock(live_signers):
    values = _live_case(live_signers)
    record = prepare_untrusted_receipt_archive_record(**values)
    modified = record.record_bytes + b" "
    for bad in (
        replace(record, record_bytes=modified, record_sha256=sha256(modified).hexdigest()),
        replace(record, record_sha256="0" * 64),
    ):
        with pytest.raises(DataError):
            _check_live(values, bad)
    for change in (
        {"body": BODY + b"x"},
        {"manifest": MANIFEST + b" "},
        {"identity": replace(IDENTITY, capture_id=UUID(int=9))},
    ):
        with pytest.raises(DataError):
            _check_live(values | change, record)
    future = values | {"claimed_verified_at": datetime.now(UTC) + timedelta(seconds=60)}
    with pytest.raises(DataError):
        _check_live(future)


def test_current_consistency_refuses_structural_only_token(case):
    with pytest.raises(DataError):
        _check_live(case)


@pytest.fixture(scope="module")
def archive_signers():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    return tuple(Ed25519PrivateKey.generate() for _ in range(3))


def _anchor_case(values, archive_signers, *, delay=2):
    from football_forecast.evaluation.m4_historical_receipt_candidate import (
        UntrustedArchiveAnchor,
        UntrustedArchiveAuthority,
        proposed_archiver_statement,
        proposed_timestamp_statement,
    )

    record = prepare_untrusted_receipt_archive_record(**values)
    signer, timestamp, _ = archive_signers
    verified = values["claimed_verified_at"]
    anchored = verified + timedelta(seconds=delay)
    start, stop = verified - timedelta(days=1), verified + timedelta(days=1)
    archiver = UntrustedArchiveAuthority(
        "synthetic-archiver", signer.public_key().public_bytes_raw(), start, stop,
    )
    authority = UntrustedArchiveAuthority(
        "synthetic-timestamp", timestamp.public_key().public_bytes_raw(), start, stop,
    )
    statement = proposed_archiver_statement(
        record.record_sha256, archiver.authority_id, archiver.public_key,
    )
    signature = signer.sign(statement)
    stamp = timestamp.sign(
        proposed_timestamp_statement(
            statement, signature, authority.authority_id, authority.public_key, anchored,
        ),
    )
    return record, dict(anchor=UntrustedArchiveAnchor(signature, stamp, anchored),
                        archiver=archiver, timestamp_authority=authority)


def _check_historical(values, record, config):
    from football_forecast.evaluation.m4_historical_receipt_candidate import (
        check_untrusted_historical_receipt_candidate,
    )

    return check_untrusted_historical_receipt_candidate(record, **values, **config)


def test_proposed_historical_check_expired_now_not_live_or_trusted(live_signers, archive_signers):
    values = _live_case(live_signers, age=600, lifetime=120)
    record, config = _anchor_case(values, archive_signers)
    with pytest.raises(DataError):
        _check_live(values, record)
    result = _check_historical(values, record, config)
    assert type(result) is not type(record)
    assert result.record_sha256 == record.record_sha256
    for flag in ("issuer_authenticated", "original_verification_attested", "archive_anchored",
                 "historical_receipt_verified", "kdk_clearance_attested", "settlement_authorized",
                 "scoring_authorized", "model_approved", "publication_authorized",
                 "holdout_2025_26_read"):
        assert getattr(result, flag) is False
    assert values["token"] not in repr(result)


@pytest.mark.parametrize("options", [
    {"age": 600, "lifetime": 3},
    {"age": 600, "lifetime": 2},
    {"age": 600, "lifetime": 1},
    {"age": 600, "wrong_key": True},
    {"age": 600, "issued_offset": 1},
    {"age": 600, "claims_update": {"aud": "ff-m4-2026-27-wrong"}},
    {"age": 600, "claims_update": {"iss": "https://invalid.example"}},
    {"age": 600, "claims_update": {"run_id": "12346"}},
    {"age": 600, "claims_update": {"run_attempt": "2"}},
    {"age": 600, "claims_update": {"workflow_ref": POSTMATCH_WORKFLOW}},
    {"age": 600, "claims_update": {"sha": "b" * 40}},
    {"age": 600, "claims_update": {"iat": True}},
    {"age": 600, "claims_update": {"sub": "synthetic-wrong-subject"}},
])
def test_proposed_historical_refuses_bad_signed_claims(live_signers, archive_signers, options):
    values = _live_case(live_signers, **options)
    record, config = _anchor_case(values, archive_signers)
    with pytest.raises(DataError):
        _check_historical(values, record, config)


@pytest.mark.parametrize("delay", [-1, 31, 600])
def test_proposed_historical_refuses_early_or_late_anchor(live_signers, archive_signers, delay):
    values = _live_case(live_signers, age=600, lifetime=900)
    record, config = _anchor_case(values, archive_signers, delay=delay)
    with pytest.raises(DataError):
        _check_historical(values, record, config)


def test_proposed_historical_refuses_substituted_keys_and_signatures(live_signers, archive_signers):
    values = _live_case(live_signers, age=600)
    record, config = _anchor_case(values, archive_signers)
    anchor, archiver, authority = (
        config["anchor"], config["archiver"], config["timestamp_authority"],
    )
    other_key = archive_signers[2].public_key().public_bytes_raw()
    for patch in (
        {"anchor": replace(anchor, archiver_signature=b"x" * 64)},
        {"anchor": replace(anchor, timestamp_signature=b"x" * 64)},
        {"anchor": replace(anchor, anchored_at=anchor.anchored_at + timedelta(seconds=1))},
        {"archiver": replace(archiver, public_key=other_key)},
        {"timestamp_authority": replace(authority, public_key=other_key)},
        {"timestamp_authority": replace(authority, public_key=archiver.public_key)},
        {"timestamp_authority": replace(authority, authority_id=archiver.authority_id)},
        {"archiver": replace(archiver, compromised=True)},
        {"timestamp_authority": replace(authority, compromised=True)},
        {"archiver": replace(archiver, valid_until=anchor.anchored_at)},
        {"timestamp_authority": replace(authority, valid_from=anchor.anchored_at
                                       + timedelta(seconds=1))},
    ):
        with pytest.raises(DataError):
            _check_historical(values, record, config | patch)
    for change in (
        {"body": BODY + b"x"},
        {"manifest": MANIFEST + b" "},
        {"identity": replace(IDENTITY, capture_id=UUID(int=9))},
        {"claimed_verified_at": values["claimed_verified_at"] + timedelta(seconds=1)},
    ):
        changed = values | change
        with pytest.raises(DataError):
            _check_historical(changed, prepare_untrusted_receipt_archive_record(**changed), config)


def test_proposed_historical_rejects_expired_at_original_and_late_freshness(
    live_signers, archive_signers,
):
    for lifetime, original_age in ((10, 20), (900, 299)):
        values = _live_case(live_signers, age=600, lifetime=lifetime)
        values["claimed_verified_at"] = values["claimed_issued_at"] + timedelta(
            seconds=original_age,
        )
        record, config = _anchor_case(values, archive_signers)
        with pytest.raises(DataError):
            _check_historical(values, record, config)


def test_proposed_historical_rejects_future_anchor(live_signers, archive_signers):
    values = _live_case(live_signers, age=2)
    record, config = _anchor_case(values, archive_signers, delay=20)
    with pytest.raises(DataError):
        _check_historical(values, record, config)


def test_proposed_historical_retired_key_must_match_anchored_jwks(live_signers, archive_signers):
    values = _live_case(live_signers, age=600)
    record, config = _anchor_case(values, archive_signers)
    assert _check_historical(values, record, config).record_sha256 == record.record_sha256
    material = values["issuer_material"]
    rotated_key = RSAAlgorithm.to_jwk(
        live_signers[1].public_key(), as_dict=True,
    ) | {"kid": "synthetic"}
    rotated = prepare_untrusted_issuer_archive(
        material.discovery_bytes, dumps({"keys": [rotated_key]}).encode(),
        material.selected_kid, material.claimed_retrieved_at,
    )
    changed = values | {"issuer_material": rotated}
    new_record, new_config = _anchor_case(changed, archive_signers)
    with pytest.raises(DataError):
        _check_historical(changed, new_record, config)
    with pytest.raises(DataError):
        _check_historical(changed, new_record, new_config)


def test_proposed_historical_refuses_duplicate_signed_claim(live_signers, archive_signers):
    from jwt.utils import base64url_decode

    values = _live_case(live_signers, age=600)
    payload = base64url_decode(values["token"].split(".")[1].encode("ascii"))
    payload = payload[:-1] + b',"aud":"duplicate"}'
    token = jwt.api_jws.encode(
        payload, live_signers[0], algorithm="RS256", headers={"kid": "synthetic"},
    )
    changed = values | {"token": token}
    record, config = _anchor_case(changed, archive_signers)
    with pytest.raises(DataError):
        _check_historical(changed, record, config)


@pytest.mark.parametrize("y", [
    bytes(32),
    b"\x01" + bytes(31),
    bytes.fromhex("26e8958fc2b227b045c3f489f2ef98f0d5dfac05d3c63339b13802886d53fc05"),
    bytes.fromhex("c7176a703d4dd84fba3c0b760d10670f2a2053fa2c39ccc64ec7fd7792ac037a"),
    (2**255 - 20).to_bytes(32, "little"),
    (2**255 - 19).to_bytes(32, "little"),
    (2**255 - 18).to_bytes(32, "little"),
    (2**255 - 1).to_bytes(32, "little"),
])
@pytest.mark.parametrize("sign_bit", [0, 128])
def test_proposed_historical_refuses_small_order_and_noncanonical_keys(
    live_signers, archive_signers, y, sign_bit,
):
    from football_forecast.evaluation.m4_historical_receipt_candidate import (
        proposed_archiver_statement,
        proposed_timestamp_statement,
    )

    key = y[:31] + bytes([y[31] | sign_bit])
    values = _live_case(live_signers, age=600)
    record, config = _anchor_case(values, archive_signers)
    anchor = config["anchor"]
    for role in ("archiver", "timestamp_authority"):
        with pytest.raises(DataError):
            _check_historical(values, record, config | {
                role: replace(config[role], public_key=key),
            })
    with pytest.raises(DataError):
        proposed_archiver_statement(record.record_sha256, "synthetic-archiver", key)
    with pytest.raises(DataError):
        proposed_timestamp_statement(
            b"{}", anchor.archiver_signature, "synthetic-timestamp", key, anchor.anchored_at,
        )


def test_proposed_historical_refuses_identity_key_signature(live_signers, archive_signers):
    # A backend may accept this message-independent signature under the
    # identity point. Refuse the key even if the cryptographic backend accepts it.
    values = _live_case(live_signers, age=600)
    record, config = _anchor_case(values, archive_signers)
    identity = b"\x01" + bytes(31)
    config["timestamp_authority"] = replace(config["timestamp_authority"], public_key=identity)
    config["anchor"] = replace(config["anchor"], timestamp_signature=identity + bytes(32))
    with pytest.raises(DataError):
        _check_historical(values, record, config)

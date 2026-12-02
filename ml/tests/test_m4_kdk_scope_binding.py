"""Synthetic-only KDK scope claims; no actual RFS documents or requests."""
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from json import loads

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_club_report_review import (
    RFS_KDK_ARCHIVE,
    RFS_ROUND15_KDK_AGENDA,
)
from football_forecast.evaluation.m4_kdk_issued_notice import NOTICE_DATE, NOTICE_URL
from football_forecast.evaluation.m4_kdk_scope_binding import (
    AUDIENCE_PREFIX,
    DATED_AUDIENCE_PREFIX,
    KdkDocumentClaim,
    prepare_kdk_dated_scope_binding,
    prepare_kdk_scope_binding,
    verify_kdk_scope_receipt,
)
from football_forecast.evaluation.m4_result_admission import FrozenFixtureIdentity
from football_forecast.research.m4_github_time_attestation import (
    ACTOR,
    ACTOR_ID,
    CLUB_REPORT_WORKFLOW,
    ENVIRONMENT,
    ISSUER,
    POSTMATCH_WORKFLOW,
    REPO,
    REPO_ID,
)

NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)
SCOPE = NOW - timedelta(seconds=30)
LATEST = NOW - timedelta(minutes=2)
BODY = b"synthetic archive " * 40
AGENDA = b"synthetic agenda " * 40
DECISION = b"synthetic decision " * 40
FIXTURE = FrozenFixtureIdentity(
    "rpl-2026-27-r15-20261121-1000", "synthetic:match",
    datetime(2026, 11, 21, 10, tzinfo=UTC), "orenburg", "baltika",
)
ARCHIVE = KdkDocumentClaim(
    "ARCHIVE", RFS_KDK_ARCHIVE, sha256(BODY).hexdigest(), NOW,
)
NOTICE = KdkDocumentClaim(
    "AGENDA", RFS_ROUND15_KDK_AGENDA, sha256(AGENDA).hexdigest(), NOW,
)
ORDER = KdkDocumentClaim(
    "DECISION", "https://www.rfs.ru/news/999999999",
    sha256(DECISION).hexdigest(), NOW,
    datetime(2026, 11, 26, 14, tzinfo=UTC), "NO_ADVERSE_CLAIM",
    FIXTURE.fixture_key,
)


def bind(docs=(ARCHIVE, NOTICE), bodies=(BODY, AGENDA), **changes):
    args = dict(
        fixture=FIXTURE, scope_from=FIXTURE.kickoff_at,
        scope_through=SCOPE, latest_evidence_at=LATEST, inspected_at=NOW,
        documents=docs, bodies=bodies,
    )
    return prepare_kdk_scope_binding(**(args | changes))


def test_canonical_manifest_binds_exact_bytes_and_stays_pending_after_hearing():
    first = bind()
    second = bind((NOTICE, ARCHIVE), (AGENDA, BODY))
    assert first == second
    assert first.manifest_sha256 == sha256(first.manifest_bytes).hexdigest()
    assert first.audience == AUDIENCE_PREFIX + first.manifest_sha256
    assert first.classification == "PRIVATE_KDK_PENDING_REVIEW_REQUIRED"
    assert loads(first.manifest_bytes)["scopeComplete"] is False
    assert not first.scope_complete
    assert not first.kdk_clearance_attested
    assert not first.github_digest_time_attested
    assert not first.publisher_authenticated
    assert not first.played_final_attested
    assert not first.scoring_authorized
    assert not first.settlement_authorized
    assert not first.model_approved
    assert not first.publication_authorized
    assert not first.holdout_2025_26_read


@pytest.mark.parametrize(("disposition", "expected"), [
    ("NO_ADVERSE_CLAIM", "PRIVATE_KDK_PENDING_REVIEW_REQUIRED"),
    ("PENDING", "PRIVATE_KDK_PENDING_REVIEW_REQUIRED"),
    ("AMBIGUOUS", "PRIVATE_KDK_AMBIGUOUS_CLAIM_BLOCKED"),
    ("ADVERSE", "PRIVATE_KDK_ADVERSE_CLAIM_BLOCKED"),
])
def test_claimed_decision_never_clears_known_pending_scope(disposition, expected):
    result = bind((ARCHIVE, NOTICE, replace(ORDER, disposition=disposition)),
                  (BODY, AGENDA, DECISION))
    assert result.classification == expected
    assert result.manifest_sha256 != bind().manifest_sha256
    assert not result.kdk_clearance_attested


def test_non_agenda_fixture_remains_unreviewed_not_cleared():
    fixture = FrozenFixtureIdentity(
        "rpl-2026-27-r15-20261121-1430", "synthetic:other",
        datetime(2026, 11, 21, 14, 30, tzinfo=UTC), "rubin", "zenit",
    )
    result = bind((ARCHIVE,), (BODY,), fixture=fixture)
    assert result.classification == "PRIVATE_KDK_SCOPE_UNREVIEWED"
    assert not result.scope_complete


@pytest.mark.parametrize("docs,bodies", [
    ((ARCHIVE,), (BODY,)),
    ((NOTICE,), (AGENDA,)),
    ((ARCHIVE, NOTICE), (AGENDA, BODY)),
    ((ARCHIVE, NOTICE, ARCHIVE), (BODY, AGENDA, BODY)),
    ((replace(ARCHIVE, locator="https://example.invalid/archive"), NOTICE), (BODY, AGENDA)),
    ((ARCHIVE, replace(NOTICE, kind="DECISION")), (BODY, AGENDA)),
    ((ARCHIVE, replace(NOTICE, observed_at=SCOPE - timedelta(seconds=1))), (BODY, AGENDA)),
    ((ARCHIVE, NOTICE, replace(ORDER, fixture_key="other")), (BODY, AGENDA, DECISION)),
    ((ARCHIVE, NOTICE, replace(ORDER, issued_at=NOW)), (BODY, AGENDA, DECISION)),
    ((ARCHIVE, NOTICE, replace(ORDER, issued_at=FIXTURE.kickoff_at)), (BODY, AGENDA, DECISION)),
    ((ARCHIVE, NOTICE, replace(ORDER, locator="https://www.rfs.ru/news/999?x=1")),
     (BODY, AGENDA, DECISION)),
])
def test_invalid_document_metadata_or_bytes_fail_closed(docs, bodies):
    with pytest.raises(DataError):
        bind(docs, bodies)


@pytest.mark.parametrize("changes", [
    {"scope_from": FIXTURE.kickoff_at + timedelta(seconds=1)},
    {"scope_through": LATEST - timedelta(seconds=1)},
    {"scope_through": NOW + timedelta(seconds=1)},
    {"latest_evidence_at": NOW},
    {"inspected_at": NOW + timedelta(minutes=6)},
    {"scope_from": datetime(2025, 7, 1, tzinfo=UTC)},
    {"fixture": replace(FIXTURE, home_club_key="baltika", away_club_key="orenburg")},
])
def test_invalid_scope_and_identity_fail_closed(changes):
    with pytest.raises(DataError):
        bind(**changes)


@pytest.fixture(scope="module")
def receipt_key():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = loads(RSAAlgorithm.to_jwk(key.public_key()))
    jwk.update(kid="synthetic-kdk-scope", alg="RS256", use="sig")
    return key, jwk


def signed_scope(receipt_key, *, age=0, disposition=None):
    key, jwk = receipt_key
    now = datetime.now(UTC).replace(microsecond=0) - timedelta(seconds=age)
    docs = (
        replace(ARCHIVE, observed_at=now - timedelta(seconds=2)),
        replace(NOTICE, observed_at=now - timedelta(seconds=1)),
    )
    bodies = (BODY, AGENDA)
    if disposition is not None:
        docs += (replace(ORDER, observed_at=now, disposition=disposition),)
        bodies += (DECISION,)
    args = dict(
        fixture=FIXTURE, scope_from=FIXTURE.kickoff_at,
        scope_through=now - timedelta(seconds=3),
        latest_evidence_at=now - timedelta(minutes=2),
        inspected_at=now, documents=docs, bodies=bodies,
    )
    binding = prepare_kdk_scope_binding(**args)
    env = {
        "GITHUB_REPOSITORY": REPO, "GITHUB_REF": "refs/heads/main",
        "GITHUB_ACTOR": ACTOR, "GITHUB_EVENT_NAME": "issue_comment",
        "GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "988876512",
        "GITHUB_RUN_ATTEMPT": "1",
    }

    def sign(**changes):
        stamp = int(now.timestamp())
        claims = {
            "iss": ISSUER, "aud": binding.audience,
            "sub": f"repo:{REPO}:environment:{ENVIRONMENT}",
            "iat": stamp, "nbf": stamp, "exp": stamp + 300,
            "jti": "synthetic-kdk-scope-" + binding.manifest_sha256[-20:],
            "repository": REPO, "repository_id": REPO_ID,
            "actor": ACTOR, "actor_id": ACTOR_ID,
            "ref": "refs/heads/main", "sha": env["GITHUB_SHA"],
            "run_id": env["GITHUB_RUN_ID"],
            "run_attempt": env["GITHUB_RUN_ATTEMPT"],
            "environment": ENVIRONMENT, "workflow_ref": CLUB_REPORT_WORKFLOW,
            "event_name": env["GITHUB_EVENT_NAME"],
        }
        return jwt.encode(
            claims | changes, key, algorithm="RS256",
            headers={"kid": jwk["kid"]},
        )

    return args | dict(
        token=sign(), trusted_github_jwks=(jwk,), github_env=env,
        verified_at=now,
    ), binding, sign


@pytest.mark.parametrize("disposition", [None, "NO_ADVERSE_CLAIM", "ADVERSE", "AMBIGUOUS"])
def test_signed_scope_is_only_runner_commitment(receipt_key, disposition):
    args, binding, _ = signed_scope(receipt_key, disposition=disposition)
    receipt = verify_kdk_scope_receipt(**args)
    assert receipt.manifest_sha256 == binding.manifest_sha256
    assert receipt.classification == binding.classification
    assert receipt.token_sha256 == sha256(args["token"].encode("ascii")).hexdigest()
    assert receipt.issued_at == args["verified_at"]
    assert receipt.github_digest_time_attested
    assert not receipt.scope_complete
    for flag in (
        "publisher_authenticated", "kdk_clearance_attested", "played_final_attested",
        "settlement_authorized", "scoring_authorized", "model_approved",
        "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(receipt, flag) is False
    assert args["token"] not in repr(receipt)
    assert receipt.signing_jwk_json not in repr(receipt)


@pytest.mark.parametrize("changes", [
    {"aud": "ff-m4-2026-27-rfs-kdk-sha256-" + "a" * 64},
    {"aud": "ff-m4-2026-27-official-witness-context-v1-sha256-" + "a" * 64},
    {"workflow_ref": POSTMATCH_WORKFLOW},
    {"run_id": "99999999"},
    {"run_attempt": "2"},
    {"sha": "b" * 40},
    {"environment": "production"},
    {"iss": "https://example.invalid"},
])
def test_signed_scope_rejects_other_audience_and_identity(receipt_key, changes):
    args, _, sign = signed_scope(receipt_key)
    with pytest.raises(DataError):
        verify_kdk_scope_receipt(**(args | {"token": sign(**changes)}))


def test_signed_scope_rejects_body_and_claim_substitution(receipt_key):
    args, _, _ = signed_scope(receipt_key, disposition="NO_ADVERSE_CLAIM")
    docs = args["documents"]
    mutations = (
        {"bodies": (BODY + b"!", AGENDA, DECISION)},
        {"documents": (*docs[:2], replace(docs[2], disposition="ADVERSE"))},
        {"fixture": replace(FIXTURE, source_match_id="synthetic:other")},
        {"scope_from": FIXTURE.kickoff_at - timedelta(days=1)},
        {"latest_evidence_at": args["latest_evidence_at"] - timedelta(seconds=1)},
        {"documents": docs[:2], "bodies": (BODY, AGENDA)},
        {"trusted_github_jwks": args["trusted_github_jwks"] * 2},
        {"trusted_github_jwks": ({**args["trusted_github_jwks"][0], "kid": "wrong"},)},
        {"github_env": {**args["github_env"], "GITHUB_RUN_ATTEMPT": "2"}},
    )
    for change in mutations:
        with pytest.raises(DataError):
            verify_kdk_scope_receipt(**(args | change))


def test_signed_scope_rejects_preinspection_and_stale_receipts(receipt_key):
    args, _, sign = signed_scope(receipt_key)
    stamp = int(args["inspected_at"].timestamp())
    with pytest.raises(DataError):
        verify_kdk_scope_receipt(**(args | {"token": sign(iat=stamp - 1, nbf=stamp - 1)}))
    for delay in (-1, 301):
        with pytest.raises(DataError):
            verify_kdk_scope_receipt(**(args | {
                "verified_at": args["inspected_at"] + timedelta(seconds=delay),
            }))


def test_expired_scope_receipt_cannot_be_revived_by_old_caller_clock(receipt_key):
    args, _, _ = signed_scope(receipt_key, age=601)
    with pytest.raises(DataError):
        verify_kdk_scope_receipt(**args)


# A publisher's calendar date is not an independently established UTC issuance
# instant. Only the already reviewed notice is admitted to the dated candidate.
DATED_ORDER = replace(
    ORDER, locator=NOTICE_URL, issued_at=None, published_date=NOTICE_DATE,
)


def bind_dated(docs=(ARCHIVE, NOTICE, DATED_ORDER), bodies=(BODY, AGENDA, DECISION),
               **changes):
    args = dict(
        fixture=FIXTURE, scope_from=FIXTURE.kickoff_at,
        scope_through=SCOPE, latest_evidence_at=LATEST, inspected_at=NOW,
        documents=docs, bodies=bodies,
    )
    return prepare_kdk_dated_scope_binding(**(args | changes))


def test_dated_scope_distinguishes_publication_date_and_observation_utc():
    result = bind_dated()
    assert result == bind_dated(
        (DATED_ORDER, NOTICE, ARCHIVE), (DECISION, AGENDA, BODY),
    )
    manifest = loads(result.manifest_bytes)
    assert manifest["schema"] == "ff-m4-kdk-scope-v2"
    assert result.audience == DATED_AUDIENCE_PREFIX + result.manifest_sha256
    assert result.manifest_sha256 == sha256(result.manifest_bytes).hexdigest()
    entry = next(doc for doc in manifest["documents"] if doc["kind"] == "DECISION")
    assert entry["publishedDate"] == "2026-11-26"
    assert entry["issuedAt"] is None
    assert entry["observedAt"] == NOW.isoformat(timespec="microseconds")
    assert entry["bodySha256"] == sha256(DECISION).hexdigest()
    assert result.classification == "PRIVATE_KDK_PENDING_REVIEW_REQUIRED"
    for flag in (
        "scope_complete", "github_digest_time_attested", "publisher_authenticated",
        "kdk_clearance_attested", "played_final_attested", "settlement_authorized",
        "scoring_authorized", "model_approved", "publication_authorized",
        "holdout_2025_26_read",
    ):
        assert getattr(result, flag) is False


def test_v1_schema_and_receipt_do_not_admit_date_only_metadata():
    original = bind((ARCHIVE, NOTICE, ORDER), (BODY, AGENDA, DECISION))
    manifest = loads(original.manifest_bytes)
    assert manifest["schema"] == "ff-m4-kdk-scope-v1"
    assert all("publishedDate" not in doc for doc in manifest["documents"])
    assert original.audience.startswith(AUDIENCE_PREFIX)
    with pytest.raises(DataError):
        bind((ARCHIVE, NOTICE, DATED_ORDER), (BODY, AGENDA, DECISION))
    version_two = bind_dated((ARCHIVE, NOTICE, ORDER), (BODY, AGENDA, DECISION))
    assert version_two.manifest_sha256 != original.manifest_sha256
    assert version_two.audience.startswith(DATED_AUDIENCE_PREFIX)


@pytest.mark.parametrize("change", [
    {"published_date": datetime(2026, 11, 26, tzinfo=UTC)},
    {"published_date": date(2026, 11, 25)},
    {"published_date": date(2026, 11, 27)},
    {"published_date": "2026-11-26"},
    {"issued_at": ORDER.issued_at},
    {"locator": ORDER.locator},
    {"fixture_key": "other"},
    {"published_date": None},
])
def test_dated_scope_rejects_unreviewed_or_invented_date_metadata(change):
    with pytest.raises(DataError):
        bind_dated((ARCHIVE, NOTICE, replace(DATED_ORDER, **change)))


def test_dated_scope_rejects_date_claim_on_archive_or_agenda():
    for index in (0, 1):
        docs = [ARCHIVE, NOTICE, DATED_ORDER]
        docs[index] = replace(docs[index], published_date=NOTICE_DATE)
        with pytest.raises(DataError):
            bind_dated(tuple(docs))


def test_dated_scope_rejects_future_publication_date():
    clock = datetime(2026, 11, 25, 12, tzinfo=UTC)
    with pytest.raises(DataError):
        bind_dated(
            tuple(replace(doc, observed_at=clock) for doc in (ARCHIVE, NOTICE, DATED_ORDER)),
            scope_through=clock - timedelta(seconds=30),
            latest_evidence_at=clock - timedelta(minutes=2),
            inspected_at=clock,
        )


def test_dated_scope_rejects_body_substitution_and_retains_adverse_claim():
    with pytest.raises(DataError):
        bind_dated(bodies=(BODY, AGENDA, DECISION + b"!"))
    result = bind_dated((ARCHIVE, NOTICE, replace(DATED_ORDER, disposition="ADVERSE")))
    assert result.classification == "PRIVATE_KDK_ADVERSE_CLAIM_BLOCKED"
    assert not result.kdk_clearance_attested


def test_v1_receipt_rejects_dated_scope_claim(receipt_key):
    args, _, _ = signed_scope(receipt_key, disposition="NO_ADVERSE_CLAIM")
    docs = args["documents"]
    dated_order = replace(
        docs[2], locator=NOTICE_URL, issued_at=None, published_date=NOTICE_DATE,
    )
    with pytest.raises(DataError):
        verify_kdk_scope_receipt(**(args | {"documents": (*docs[:2], dated_order)}))

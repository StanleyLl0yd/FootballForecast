"""Synthetic practical A6 evidence claims; no external source or DB reads."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_club_report_review import (
    CLUB_REPORTS,
    MATCH_PROTOCOL_REFERENCES,
    SECOND_CLUB_REPORTS,
    DirectedGoalClaim,
    OfficialReportClaim,
    assess_practical_result_claims,
)
from football_forecast.evaluation.m4_postmatch_sources import MATCHTV_MATCH_IDS
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)
from football_forecast.research.m4_future_rpl_identity import DIRECTED

NOW = datetime(2026, 11, 24, 12, tzinfo=UTC)
EVENTS = ("KICKOFF", "HALF_TIME", "SECOND_HALF", "FULL_TIME")


def _case(slot="2026-11-21T12:15:00Z", score=(1, 2), protocol=False):
    kickoff = datetime.fromisoformat(slot)
    key = "rpl-2026-27-r15-" + kickoff.strftime("%Y%m%d-%H%M")
    home, away = DIRECTED[slot]
    fixture = FrozenFixtureIdentity(key, "synthetic:fixture", kickoff, home, away)
    common = dict(
        fixture_key=key, kickoff_at=kickoff, home_club_key=home,
        away_club_key=away, observed_at=kickoff + timedelta(hours=3),
        home_goals=score[0], away_goals=score[1],
        status="score_displayed_unverified", result_kind="unknown",
    )
    first = ProviderResultClaim(
        issuer="openfoot", source_fixture_ref=fixture.source_match_id,
        source_response_sha256="a" * 64, **common,
    )
    other = ProviderResultClaim(
        issuer="matchtv", source_fixture_ref="matchtv:" + MATCHTV_MATCH_IDS[key],
        source_response_sha256="b" * 64, **common,
    )
    goals = tuple(
        [DirectedGoalClaim(home, n + 1, 0) for n in range(score[0])]
        + [DirectedGoalClaim(away, score[0], n + 1) for n in range(score[1])]
    )
    if protocol:
        number, url = MATCH_PROTOCOL_REFERENCES[key]
        pins = (("rpl_protocol:" + number, url),)
    else:
        pins = (CLUB_REPORTS[key], SECOND_CLUB_REPORTS[key])
    witnesses = tuple(
        OfficialReportClaim(
            key, publisher, url, digest * 64, fixture.season, 15, kickoff,
            kickoff + timedelta(hours=4), home, away, *score, EVENTS, goals,
        )
        for (publisher, url), digest in zip(pins, "cd", strict=False)
    )
    return fixture, first, other, witnesses


def _assess(case=None):
    return assess_practical_result_claims(*(_case() if case is None else case), NOW)


def _mutate(**changes):
    f, a, b, w = _case()
    return f, a, b, (replace(w[0], **changes), w[1])


def _assert_no_authority(review):
    for flag in (
        "publisher_authenticated", "played_final_attested", "kdk_clearance_attested",
        "settlement_authorized", "scoring_authorized", "model_approved",
        "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(review, flag) is False


def test_two_official_claims_are_candidate_only_and_known_kdk_pending():
    result = _assess()
    assert result.evidence_route == "OPPOSING_CLUB_REPORTS"
    assert result.classification == "PRIVATE_PRACTICAL_CANDIDATE_KDK_PENDING"
    _assert_no_authority(result)


def test_protocol_reference_alternative_does_not_require_publisher_signature():
    result = _assess(_case("2026-11-22T13:30:00Z", protocol=True))
    assert result.evidence_route == "PROTOCOL_REFERENCE"
    assert result.classification == "PRIVATE_PRACTICAL_CANDIDATE_KDK_UNREVIEWED"
    _assert_no_authority(result)


def test_no_agenda_listing_does_not_prove_clearance():
    result = _assess(_case("2026-11-20T16:30:00Z", score=(0, 0)))
    assert result.classification == "PRIVATE_PRACTICAL_CANDIDATE_KDK_UNREVIEWED"
    _assert_no_authority(result)


@pytest.mark.parametrize("changes", [
    {"season": "2025/26"},
    {"round_number": True},
    {"publisher": "unknown"},
    {"url": "https://attacker.example/report"},
    {"response_sha256": "a" * 64},
    {"response_sha256": "d" * 64},
    {"home_club": "fakel"},
    {"away_goals": True},
    {"events": ("KICKOFF", "FULL_TIME")},
    {"goals": ()},
    {"goals": (DirectedGoalClaim("akron", 1, 0),
               DirectedGoalClaim("fakel", 2, 0),
               DirectedGoalClaim("fakel", 3, 0))},
    {"goals": (DirectedGoalClaim("unknown", 1, 0),
               DirectedGoalClaim("fakel", 1, 1),
               DirectedGoalClaim("fakel", 1, 2))},
    {"goals": (DirectedGoalClaim("akron", True, 0),
               DirectedGoalClaim("fakel", 1, 1),
               DirectedGoalClaim("fakel", 1, 2))},
    {"observed_at": NOW + timedelta(seconds=1)},
])
def test_invalid_or_contradictory_semantics_fail_closed(changes):
    with pytest.raises(DataError):
        _assess(_mutate(**changes))


def test_two_valid_but_different_goal_sequences_are_not_corroborated():
    with pytest.raises(DataError):
        _assess(_mutate(goals=(
            DirectedGoalClaim("fakel", 0, 1),
            DirectedGoalClaim("akron", 1, 1),
            DirectedGoalClaim("fakel", 1, 2),
        )))


def test_same_publisher_twice_or_one_club_cannot_replace_official_pair():
    f, a, b, w = _case()
    for invalid in ((w[0], w[0]), (w[0],), (), (w[0], w[1], w[1])):
        with pytest.raises(DataError):
            _assess((f, a, b, invalid))


def test_known_pending_does_not_expire_automatically_after_hearing():
    case = _case()
    result = assess_practical_result_claims(*case, NOW + timedelta(days=10))
    assert result.classification == "PRIVATE_PRACTICAL_CANDIDATE_KDK_PENDING"
    _assert_no_authority(result)


def test_two_sources_must_still_agree_and_technical_claim_refused():
    f, a, b, w = _case()
    for invalid in (replace(a, result_kind="technical"), replace(a, away_goals=0)):
        with pytest.raises(DataError):
            _assess((f, invalid, b, w))


# Context binding tests share the same synthetic structural claims above.
def _binding_case(*, protocol=False):
    from hashlib import sha256

    f, a, b, w = _case(
        "2026-11-22T13:30:00Z" if protocol else "2026-11-21T12:15:00Z",
        protocol=protocol,
    )
    bodies = tuple(
        ("synthetic official witness " + str(i)).encode() * 40
        for i in range(len(w))
    )
    w = tuple(
        replace(report, response_sha256=sha256(body).hexdigest())
        for report, body in zip(w, bodies, strict=True)
    )
    return f, a, b, w, bodies


def _bindings(case=None, inspected_at=NOW):
    from football_forecast.evaluation.m4_official_witness_binding import (
        prepare_official_witness_bindings,
    )

    return prepare_official_witness_bindings(
        *(_binding_case() if case is None else case), inspected_at,
    )


@pytest.mark.parametrize("protocol", [False, True])
def test_official_witness_context_binding_is_canonical_and_unattested(protocol):
    from hashlib import sha256
    from json import loads

    case = _binding_case(protocol=protocol)
    f, a, b, witnesses, bodies = case
    rows = _bindings(case)
    assert len(rows) == len(witnesses)
    assert len({row.audience for row in rows}) == len(rows)
    for row, report in zip(rows, witnesses, strict=True):
        assert row.manifest_sha256 == sha256(row.manifest_bytes).hexdigest()
        assert row.audience.endswith(row.manifest_sha256)
        assert row.body_sha256 == report.response_sha256
        doc = loads(row.manifest_bytes)
        assert doc["fixture"]["sourceMatchId"] == f.source_match_id
        assert doc["fixture"]["fixtureKey"] == f.fixture_key
        assert doc["receiptPublisher"] == report.publisher
        assert len(doc["witnessClaims"]) == len(witnesses)
        assert doc["providerClaims"][0]["resultKind"] == "unknown"
        assert doc["providerClaims"][1]["resultKind"] == "unknown"
        assert row.github_digest_time_attested is False
        _assert_no_authority(row)
        assert "manifest_bytes" not in repr(row)
    assert rows == _bindings(case, NOW + timedelta(seconds=1))
    assert rows == tuple(reversed(_bindings(
        (f, a, b, tuple(reversed(witnesses)), tuple(reversed(bodies))),
    )))


def test_official_witness_binding_refuses_missing_swapped_or_changed_bytes():
    f, a, b, w, bodies = _binding_case()
    for invalid in (
        (), bodies[:1], tuple(reversed(bodies)),
        (bodies[0] + b"x", bodies[1]),
        (bytearray(bodies[0]), bodies[1]),
        (b"", bodies[1]),
    ):
        with pytest.raises(DataError):
            _bindings((f, a, b, w, invalid))


def test_official_witness_binding_changes_with_valid_context_even_for_same_bytes():
    f, a, b, w, bodies = _binding_case()
    original = _bindings((f, a, b, w, bodies))
    # Same body digests with a different claimed observation time, A5 identity
    # or provider digest must produce a different future token audience.
    changes = (
        (f, a, b, (
            replace(w[0], observed_at=w[0].observed_at + timedelta(seconds=1)), w[1],
        ), bodies),
        (
            replace(f, source_match_id="synthetic:other"),
            replace(a, source_fixture_ref="synthetic:other"), b, w, bodies,
        ),
        (f, replace(a, source_response_sha256="e" * 64), b, w, bodies),
    )
    for case in changes:
        revised = _bindings(case)
        assert all(x.audience != y.audience for x, y in zip(original, revised, strict=True))
        assert all(x.body_sha256 == y.body_sha256 for x, y in zip(original, revised, strict=True))


def test_official_witness_binding_inherits_structural_denials():
    f, a, b, w, bodies = _binding_case()
    for bad in (
        replace(w[0], publisher="untrusted"),
        replace(w[0], url="https://synthetic.invalid/other"),
        replace(w[0], events=("KICKOFF", "FULL_TIME")),
        replace(w[0], goals=()),
    ):
        with pytest.raises(DataError):
            _bindings((f, a, b, (bad, w[1]), bodies))


@pytest.fixture(scope="module")
def _receipt_signer():
    from json import loads

    from cryptography.hazmat.primitives.asymmetric import rsa
    from jwt.algorithms import RSAAlgorithm

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = loads(RSAAlgorithm.to_jwk(key.public_key()))
    jwk.update(kid="synthetic-witness-context", alg="RS256", use="sig")
    return key, jwk


def _signed_context_case(
    signer, *, protocol=False, provider_bodies=None, primary_played=False,
):
    import jwt

    from football_forecast.research.m4_github_time_attestation import (
        ACTOR,
        ACTOR_ID,
        CLUB_REPORT_WORKFLOW,
        ENVIRONMENT,
        ISSUER,
        REPO,
        REPO_ID,
    )

    key, jwk = signer
    now = datetime.now(UTC).replace(microsecond=0)
    f, a, b, w, bodies = _binding_case(protocol=protocol)
    w = tuple(replace(report, observed_at=now - timedelta(seconds=2)) for report in w)
    if provider_bodies is not None:
        from hashlib import sha256

        a, b = (
            replace(claim, source_response_sha256=sha256(body).hexdigest(),
                    observed_at=now - timedelta(seconds=4))
            for claim, body in zip((a, b), provider_bodies, strict=True)
        )
    if primary_played:
        a = replace(a, status="finished", result_kind="played")
    case = (f, a, b, w, bodies)
    env = {
        "GITHUB_REPOSITORY": REPO, "GITHUB_REF": "refs/heads/main",
        "GITHUB_ACTOR": ACTOR, "GITHUB_EVENT_NAME": "issue_comment",
        "GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "988876512",
        "GITHUB_RUN_ATTEMPT": "1",
    }

    def sign(audience, **changes):
        stamp = int(now.timestamp())
        claims = {
            "iss": ISSUER, "aud": audience,
            "sub": f"repo:{REPO}:environment:{ENVIRONMENT}",
            "iat": stamp, "nbf": stamp, "exp": stamp + 300,
            "jti": "synthetic-context-" + audience[-20:],
            "repository": REPO, "repository_id": REPO_ID,
            "actor": ACTOR, "actor_id": ACTOR_ID,
            "ref": "refs/heads/main", "sha": env["GITHUB_SHA"],
            "run_id": env["GITHUB_RUN_ID"], "run_attempt": env["GITHUB_RUN_ATTEMPT"],
            "environment": ENVIRONMENT, "workflow_ref": CLUB_REPORT_WORKFLOW,
            "event_name": env["GITHUB_EVENT_NAME"],
        }
        claims.update(changes)
        return jwt.encode(
            claims, key, algorithm="RS256", headers={"kid": jwk["kid"]},
        )

    bindings = _bindings(case, now)
    tokens = tuple(sign(binding.audience) for binding in bindings)
    return case, tokens, (jwk,), env, now, bindings, sign


def _verify_context(case, tokens, keys, env, now):
    from football_forecast.evaluation.m4_official_witness_binding import (
        verify_official_witness_receipts,
    )

    return verify_official_witness_receipts(*case, tokens, keys, env, now)


@pytest.mark.parametrize("protocol", [False, True])
def test_official_context_receipts_verify_only_runner_commitments(_receipt_signer, protocol):
    from hashlib import sha256

    case, tokens, keys, env, now, bindings, _ = _signed_context_case(
        _receipt_signer, protocol=protocol,
    )
    rows = _verify_context(case, tokens, keys, env, now)
    assert len(rows) == len(tokens)
    for row, token, binding in zip(rows, tokens, bindings, strict=True):
        assert row.manifest_sha256 == binding.manifest_sha256
        assert row.body_sha256 == binding.body_sha256
        assert row.token_sha256 == sha256(token.encode("ascii")).hexdigest()
        assert row.issued_at == now
        assert row.github_digest_time_attested is True
        _assert_no_authority(row)
        assert token not in repr(row)
        assert "signing_jwk_json" not in repr(row)


def test_official_context_receipts_deny_raw_digest_tokens_and_replay(_receipt_signer):
    from football_forecast.research.m4_github_time_attestation import POSTMATCH_WORKFLOW

    case, tokens, keys, env, now, bindings, sign = _signed_context_case(_receipt_signer)
    first, second = bindings
    bad_batches = (
        (), tokens[:1], (tokens[0], tokens[0]), tuple(reversed(tokens)),
        (sign("ff-m4-2026-27-club-report-sha256-" + first.body_sha256), tokens[1]),
        (sign(first.audience, workflow_ref=POSTMATCH_WORKFLOW), tokens[1]),
        (sign(first.audience, run_attempt="2"), tokens[1]),
        (sign(first.audience, sha="b" * 40), tokens[1]),
        (sign(second.audience), tokens[1]),
        ("invalid", tokens[1]), ("\u0442\u043e\u043a\u0435\u043d", tokens[1]),
    )
    for invalid in bad_batches:
        with pytest.raises(DataError):
            _verify_context(case, invalid, keys, env, now)
    for changed in (
        {**env, "GITHUB_RUN_ID": "988876513"},
        {**env, "GITHUB_RUN_ATTEMPT": "2"},
        {**env, "GITHUB_REF": "refs/heads/untrusted"},
    ):
        with pytest.raises(DataError):
            _verify_context(case, tokens, keys, changed, now)


def test_official_context_receipts_deny_tampering_and_stale_clocks(_receipt_signer):
    case, tokens, keys, env, now, bindings, sign = _signed_context_case(_receipt_signer)
    f, a, b, w, bodies = case
    for changed in (
        (f, a, b, w, (bodies[0] + b"x", bodies[1])),
        (f, replace(a, source_response_sha256="f" * 64), b, w, bodies),
        (f, a, b, (replace(w[0], observed_at=now - timedelta(seconds=1)), w[1]), bodies),
    ):
        with pytest.raises(DataError):
            _verify_context(changed, tokens, keys, env, now)
    with pytest.raises(DataError):
        _verify_context(case, tokens, keys, env, now + timedelta(minutes=6))
    # A correctly signed receipt that predates another claimed observation
    # by one second is refused even within the shared verifier's clock skew.
    before = int((now - timedelta(seconds=3)).timestamp())
    early = sign(bindings[0].audience, iat=before, nbf=before)
    with pytest.raises(DataError):
        _verify_context(case, (early, tokens[1]), keys, env, now)
    with pytest.raises(DataError):
        _verify_context(case, tokens, (), env, now)
    other_key = {**keys[0], "kid": "unknown"}
    with pytest.raises(DataError):
        _verify_context(case, tokens, (other_key,), env, now)

# The archive preparation below deliberately does not authenticate signatures.
def _archive_batch_case(signer):
    from json import dumps
    from uuid import UUID

    from football_forecast.evaluation.m4_issuer_archive_material import (
        prepare_untrusted_issuer_archive,
    )
    from football_forecast.evaluation.m4_official_archive_batch import (
        UntrustedArchiveReceiptInput,
    )
    from football_forecast.evaluation.m4_receipt_archive_record import (
        UntrustedReceiptArchiveIdentity,
    )
    from football_forecast.research.m4_github_time_attestation import ISSUER, JWKS

    case, tokens, keys, _, now, bindings, sign = _signed_context_case(signer)
    fixture = case[0]
    material = prepare_untrusted_issuer_archive(
        dumps({"issuer": ISSUER, "jwks_uri": JWKS,
               "id_token_signing_alg_values_supported": ["RS256"]}).encode(),
        dumps({"keys": list(keys)}).encode(), keys[0]["kid"], now,
    )
    raw = []
    context = []
    for i, (binding, token) in enumerate(zip(bindings, tokens, strict=True)):
        identity = UntrustedReceiptArchiveIdentity(
            UUID(int=10 + i), UUID(int=1), UUID(int=2 + i), fixture.fixture_key,
            1, "a" * 40, 988876512, 1, "issue_comment",
        )
        raw.append(UntrustedArchiveReceiptInput(
            identity, sign("ff-m4-2026-27-club-report-sha256-" + binding.body_sha256),
            material, now, now,
        ))
        context.append(UntrustedArchiveReceiptInput(
            replace(identity, archive_record_id=UUID(int=20 + i)),
            token, material, now, now,
        ))
    return case, tuple(raw), tuple(context), now, bindings


def _archive_batch(case, raw, context, now):
    from football_forecast.evaluation.m4_official_archive_batch import (
        prepare_untrusted_official_archive_batch,
    )

    return prepare_untrusted_official_archive_batch(*case, raw, context, now)


def test_archive_batch_binds_complete_raw_context_pairs(_receipt_signer):
    from json import loads

    case, raw, context, now, bindings = _archive_batch_case(_receipt_signer)
    pairs = _archive_batch(case, raw, context, now)
    assert len(pairs) == 2
    for (raw_record, context_record), binding in zip(pairs, bindings, strict=True):
        first, second = (loads(record.record_bytes) for record in (raw_record, context_record))
        assert first["observationId"] == second["observationId"]
        assert first["archiveRecordId"] != second["archiveRecordId"]
        assert first["bodySha256"] == second["bodySha256"] == binding.body_sha256
        assert first["manifestSha256"] is None
        assert second["manifestSha256"] == binding.manifest_sha256
        assert second["expectedAudience"] == binding.audience
        assert first["tokenSha256"] != second["tokenSha256"]
        for record in (raw_record, context_record):
            assert not record.archive_anchored
            assert not record.historical_receipt_verified
            assert not record.original_verification_attested
            assert not record.issuer_authenticated
            assert not record.kdk_clearance_attested
            assert not record.scoring_authorized
            assert not record.settlement_authorized
            assert not record.model_approved
            assert not record.publication_authorized
            assert not record.holdout_2025_26_read
    assert pairs == _archive_batch(case, raw, context, now)
    fixture, primary, other, witnesses, bodies = case
    reversed_case = (fixture, primary, other, witnesses[::-1], bodies[::-1])
    assert pairs == _archive_batch(reversed_case, raw[::-1], context[::-1], now)[::-1]


def test_archive_batch_refuses_identity_and_token_reuse(_receipt_signer):
    case, raw, context, now, _ = _archive_batch_case(_receipt_signer)
    for invalid in (
        context[:1],
        (context[0], context[0]),
        context[::-1],
        (replace(context[0], token=raw[0].token), context[1]),
        (replace(context[0], identity=replace(
            context[0].identity, archive_record_id=raw[1].identity.archive_record_id,
        )), context[1]),
        (replace(context[0], identity=replace(
            context[0].identity, observation_revision=2,
        )), context[1]),
        (replace(context[0], identity=replace(
            context[0].identity, run_attempt=2,
        )), context[1]),
    ):
        with pytest.raises(DataError):
            _archive_batch(case, raw, invalid, now)
    for changes in (
        {"capture_id": context[0].identity.observation_id},
        {"run_id": 123},
        {"observation_id": raw[0].identity.observation_id},
    ):
        changed_raw = (raw[0], replace(raw[1], identity=replace(raw[1].identity, **changes)))
        changed_context = (
            context[0], replace(context[1], identity=replace(context[1].identity, **changes)),
        )
        with pytest.raises(DataError):
            _archive_batch(case, changed_raw, changed_context, now)


def test_archive_batch_refuses_clock_body_and_route_mismatch(_receipt_signer):
    case, raw, context, now, _ = _archive_batch_case(_receipt_signer)
    fixture, primary, other, witnesses, bodies = case
    for invalid in (
        (replace(context[0], claimed_issued_at=now - timedelta(seconds=1)), context[1]),
        (replace(context[0], claimed_verified_at=now + timedelta(seconds=1)), context[1]),
        (replace(context[0], claimed_issued_at=now + timedelta(minutes=6),
                 claimed_verified_at=now + timedelta(minutes=6)), context[1]),
    ):
        with pytest.raises(DataError):
            _archive_batch(case, raw, invalid, now)
    for changed_case in (
        (fixture, primary, other, witnesses, (bodies[0] + b"x", bodies[1])),
        (fixture, primary, other, witnesses[:1], bodies[:1]),
        _binding_case(protocol=True),
    ):
        with pytest.raises(DataError):
            _archive_batch(changed_case, raw, context, now)


def test_archive_batch_does_not_claim_to_validate_signed_audience(_receipt_signer):
    case, raw, context, now, _ = _archive_batch_case(_receipt_signer)
    # Distinct swapped tokens can pass the structural layer. The historical
    # cryptographic verifier MUST later reject the mismatched signed audience.
    swapped = (replace(context[0], token=context[1].token),
               replace(context[1], token=context[0].token))
    pairs = _archive_batch(case, raw, swapped, now)
    assert all(not row.historical_receipt_verified for pair in pairs for row in pair)


def _retained_provider_bodies(variant):
    """Entirely synthetic current-season fixture and calendar bodies."""
    from json import dumps

    from football_forecast.evaluation.m4_postmatch_sources import A5PostmatchAnchor
    from football_forecast.research.m4_future_rpl_independent import (
        MATCHTV_DAYS,
        MATCHTV_NAMES,
    )

    fixture = _case()[0]
    anchor = A5PostmatchAnchor(fixture, "synthetic:akron", "synthetic:fakel")
    row = {
        "id": fixture.source_match_id,
        "competitionId": "comp_premier_league_rus",
        "season": fixture.season,
        "kickoffAt": fixture.kickoff_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "finished",
        "homeTeam": {"id": anchor.home_provider_id, "name": "Акрон"},
        "awayTeam": {"id": anchor.away_provider_id, "name": "Факел"},
        "score": {"home": 1, "away": 2},
    }
    if variant in ("played", "unclaimed_played"):
        row["resultKind"] = "played"
    elif variant == "wrong_openfoot_score":
        row["score"] = {"home": 2, "away": 1}
    elif variant == "technical":
        row["technical"] = True
    elif variant == "wrong_provider_id":
        row["homeTeam"]["id"] = "synthetic:wrong"

    primary = dumps({
        "data": [row],
        "meta": {"count": 1, "access": {"authenticated": True}},
    }).encode()
    if variant == "invalid_json":
        primary = b"not-json"

    rows = ["<h3>Тур 15</h3>"]
    for marker, day in MATCHTV_DAYS:
        rows.append("<h4>" + marker + "</h4>")
        for kickoff, (home, away) in DIRECTED.items():
            if not kickoff.startswith(day):
                continue
            h, a = (1, 2) if (home, away) == ("akron", "fakel") else (0, 0)
            if variant == "wrong_matchtv_score" and home == "akron":
                h = 2
            rows.append(
                f"<a>{MATCHTV_NAMES[home]} {h} {MATCHTV_NAMES[away]} {a}</a>"
            )
    calendar = (
        "<html><body>" + "".join(rows) + "<h3>Тур 16</h3>" +
        "x" * 2048 + "</body></html>"
    ).encode()
    return anchor, (primary, calendar)


@pytest.fixture
def historical_bundle(_receipt_signer, request):
    from json import dumps
    from uuid import UUID

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from football_forecast.evaluation.m4_historical_bundle_candidate import (
        UntrustedAnchoredReceiptInput,
    )
    from football_forecast.evaluation.m4_historical_receipt_candidate import (
        UntrustedArchiveAnchor,
        UntrustedArchiveAuthority,
        proposed_archiver_statement,
        proposed_timestamp_statement,
    )
    from football_forecast.evaluation.m4_issuer_archive_material import (
        prepare_untrusted_issuer_archive,
    )
    from football_forecast.evaluation.m4_official_archive_batch import (
        UntrustedArchiveReceiptInput,
    )
    from football_forecast.evaluation.m4_receipt_archive_record import (
        UntrustedReceiptArchiveIdentity,
        prepare_untrusted_receipt_archive_record,
    )
    from football_forecast.evaluation.m4_result_oidc import (
        CORROBORATION_AUDIENCE,
        PRIMARY_AUDIENCE,
    )
    from football_forecast.research.m4_github_time_attestation import (
        ISSUER,
        JWKS,
        POSTMATCH_WORKFLOW,
    )

    variant = getattr(request, "param", None)
    anchor, provider_bodies = _retained_provider_bodies(variant)
    case, tokens, keys, _, now, bindings, sign = _signed_context_case(
        _receipt_signer, provider_bodies=provider_bodies,
        primary_played=(variant == "played"),
    )
    f, a, b, witnesses, bodies = case
    material = prepare_untrusted_issuer_archive(
        dumps({"issuer": ISSUER, "jwks_uri": JWKS,
               "id_token_signing_alg_values_supported": ["RS256"]}).encode(),
        dumps({"keys": list(keys)}).encode(), keys[0]["kid"], now,
    )
    signer, clock = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    start, stop = now - timedelta(days=1), now + timedelta(days=1)
    archiver = UntrustedArchiveAuthority(
        "synthetic-archiver", signer.public_key().public_bytes_raw(), start, stop,
    )
    authority = UntrustedArchiveAuthority(
        "synthetic-clock", clock.public_key().public_bytes_raw(), start, stop,
    )

    def make(identity, kind, token, body, manifest, observed):
        receipt = UntrustedArchiveReceiptInput(identity, token, material, now, now)
        record = prepare_untrusted_receipt_archive_record(
            identity, kind, token, body, manifest, material, observed, now, now,
        )
        statement = proposed_archiver_statement(
            record.record_sha256, archiver.authority_id, archiver.public_key,
        )
        signature = signer.sign(statement)
        stamp = clock.sign(proposed_timestamp_statement(
            statement, signature, authority.authority_id, authority.public_key, now,
        ))
        return UntrustedAnchoredReceiptInput(
            receipt, record, UntrustedArchiveAnchor(signature, stamp, now),
        )

    def identity(archive_id, obs_id, run_id):
        return UntrustedReceiptArchiveIdentity(
            UUID(int=archive_id), UUID(int=1), UUID(int=obs_id), f.fixture_key,
            1, "a" * 40, run_id, 1, "issue_comment",
        )

    providers = tuple(
        make(
            identity(30 + i, 4 + i, 988876511), kind,
            sign(prefix + claim.source_response_sha256,
                 workflow_ref=POSTMATCH_WORKFLOW, run_id="988876511"),
            body, None, claim.observed_at,
        )
        for i, (kind, prefix, claim, body) in enumerate(zip(
            ("openfoot_raw", "matchtv_raw"), (PRIMARY_AUDIENCE, CORROBORATION_AUDIENCE),
            (a, b), provider_bodies, strict=True,
        ))
    )
    raw = tuple(
        make(
            identity(10 + i, 2 + i, 988876512), "club_raw",
            sign("ff-m4-2026-27-club-report-sha256-" + binding.body_sha256),
            body, None, witness.observed_at,
        )
        for i, (witness, body, binding) in enumerate(zip(
            witnesses, bodies, bindings, strict=True,
        ))
    )
    context = tuple(
        make(
            identity(20 + i, 2 + i, 988876512), "official_context",
            token, body, binding.manifest_bytes, witness.observed_at,
        )
        for i, (witness, body, binding, token) in enumerate(zip(
            witnesses, bodies, bindings, tokens, strict=True,
        ))
    )
    args = dict(
        a5_anchor=anchor, provider_bodies=provider_bodies, provider_receipts=providers,
        raw_receipts=raw, context_receipts=context, archiver=archiver,
        timestamp_authority=authority,
    )
    return case, now, args, make, bindings


def _check_bundle(case, now, args):
    from football_forecast.evaluation.m4_historical_bundle_candidate import (
        check_untrusted_historical_bundle_candidate,
    )

    return check_untrusted_historical_bundle_candidate(*case, now, **args)


def test_historical_bundle_checks_all_six_without_authority(historical_bundle):
    case, now, args, _, _ = historical_bundle
    result = _check_bundle(case, now, args)
    assert result.fixture_key == case[0].fixture_key
    assert result.provider_record_sha256 == tuple(
        item.record.record_sha256 for item in args["provider_receipts"]
    )
    assert result.witness_record_sha256 == tuple(
        (raw.record.record_sha256, context.record.record_sha256)
        for raw, context in zip(args["raw_receipts"], args["context_receipts"], strict=True)
    )
    _assert_no_authority(result)
    assert not result.issuer_authenticated
    assert not result.original_verification_attested
    assert not result.archive_anchored
    assert not result.historical_receipt_verified
    for role in ("provider_receipts", "raw_receipts", "context_receipts"):
        assert args[role][0].receipt.token not in repr(result)
    f, a, b, witnesses, bodies = case
    reordered = _check_bundle((f, a, b, witnesses[::-1], bodies[::-1]), now, args | {
        "raw_receipts": args["raw_receipts"][::-1],
        "context_receipts": args["context_receipts"][::-1],
    })
    assert reordered.witness_record_sha256 == result.witness_record_sha256[::-1]


@pytest.mark.parametrize("role", ["provider_receipts", "raw_receipts", "context_receipts"])
def test_historical_bundle_requires_every_record_and_anchor(historical_bundle, role):
    case, now, args, _, _ = historical_bundle
    first, second = args[role]
    for invalid in (
        (), (first,), (first, first), (second, first),
        (replace(first, anchor=second.anchor), second),
        (replace(first, record=second.record), second),
    ):
        with pytest.raises(DataError):
            _check_bundle(case, now, args | {role: invalid})


def test_historical_bundle_rejects_reanchored_wrong_audience(historical_bundle):
    case, now, args, make, bindings = historical_bundle
    first, second = args["context_receipts"]
    # New valid synthetic signatures over swapped JWTs are not sufficient.
    swapped = tuple(
        make(
            item.receipt.identity, "official_context", other.receipt.token,
            body, binding.manifest_bytes, witness.observed_at,
        )
        for item, other, body, binding, witness in zip(
            (first, second), (second, first), case[4], bindings, case[3], strict=True,
        )
    )
    with pytest.raises(DataError):
        _check_bundle(case, now, args | {"context_receipts": swapped})


def test_historical_bundle_rejects_provider_replay_and_substitution(historical_bundle):
    from uuid import UUID

    case, now, args, make, _ = historical_bundle
    first, second = args["provider_receipts"]
    body = args["provider_bodies"][0]
    for changed in (
        {"capture_id": UUID(int=99)},
        {"observation_id": args["raw_receipts"][0].receipt.identity.observation_id},
        {"archive_record_id": args["context_receipts"][0].receipt.identity.archive_record_id},
    ):
        replayed = make(
            replace(first.receipt.identity, **changed), "openfoot_raw",
            first.receipt.token, body, None, case[1].observed_at,
        )
        with pytest.raises(DataError):
            _check_bundle(case, now, args | {"provider_receipts": (replayed, second)})
    with pytest.raises(DataError):
        _check_bundle(case, now, args | {
            "provider_bodies": (body + b"x", args["provider_bodies"][1]),
        })


@pytest.mark.parametrize("historical_bundle", ["played"], indirect=True)
def test_historical_bundle_retains_explicit_openfoot_played_claim(historical_bundle):
    case, now, args, _, _ = historical_bundle
    assert case[1].result_kind == "played"
    assert case[2].result_kind == "unknown"
    _assert_no_authority(_check_bundle(case, now, args))


@pytest.mark.parametrize("historical_bundle", [
    "unclaimed_played", "wrong_openfoot_score", "technical",
    "wrong_provider_id", "invalid_json", "wrong_matchtv_score",
], indirect=True)
def test_historical_bundle_refuses_semantic_mismatch_even_when_signed(historical_bundle):
    # All six receipts and manifests are created for these exact body digests.
    # Matching cryptographic records must not hide contradictory provider text.
    case, now, args, _, _ = historical_bundle
    with pytest.raises(DataError):
        _check_bundle(case, now, args)


def test_historical_bundle_refuses_wrong_a5_anchor_or_upgraded_claim(historical_bundle):
    case, now, args, _, _ = historical_bundle
    f, a, b, witnesses, bodies = case
    for anchor in (
        replace(args["a5_anchor"], fixture=replace(f, source_match_id="synthetic:other")),
        replace(args["a5_anchor"], home_provider_id="synthetic:other"),
        None,
    ):
        with pytest.raises(DataError):
            _check_bundle(case, now, args | {"a5_anchor": anchor})
    with pytest.raises(DataError):
        _check_bundle(
            (f, a, replace(b, status="finished", result_kind="played"), witnesses, bodies),
            now, args,
        )

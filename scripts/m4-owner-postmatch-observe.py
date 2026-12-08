#!/usr/bin/env python3
"""Protected owner-only M4-A6 read-only 2026/27 post-match evidence probe.

Read immutable A5 identity/forecast kind, then newly fetch bounded OpenFoot
single-fixture responses and fixed current-season MatchTV calendar. Validate
source-specific *claims*, corroborate scores, and independently GitHub-sign
each pair of freshly acquired raw-response digests. This is NOT played-final
attestation or result settlement. Only the separately authorized aggregate
mode may append one private metrics row. No individual data in logs/artifacts.
"""
import os
import re
import ssl
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import dumps
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import (
    HTTPRedirectHandler, HTTPSHandler, Request, build_opener,
)

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_club_report_review import PENDING_KDK_FIXTURES
from football_forecast.evaluation.m4_manual_result_review import (
    CANDIDATE,
    assess_manual_result_review,
    parse_manual_review_batch,
)
from football_forecast.evaluation.m4_postmatch_sources import (
    _verify_anchor,
    OPENFOOT_REFUSAL_CATEGORIES,
    A5PostmatchAnchor,
    OpenFootObservationRefused,
    parse_matchtv_result_candidate,
    parse_openfoot_score_observation,
    parse_openfoot_team_score_observation,
    postmatch_round_ids,
)
from football_forecast.evaluation.m4_preliminary_metrics_store import (
    STORE_MODE,
    PreliminaryStorageRefused,
    require_unstored_cohort,
    store_summary,
)
from football_forecast.evaluation.m4_preliminary_provider_evaluation import (
    ProviderPair,
    summarize_provider_agreement,
)
from football_forecast.evaluation.m4_private_prospective import (
    UNIFORM_1X2_BASELINE,
    ShadowVersion,
)
from football_forecast.evaluation.m4_result_admission import (
    FrozenFixtureIdentity,
    ProviderResultClaim,
)
from football_forecast.evaluation.m4_result_oidc import (
    CORROBORATION_AUDIENCE, PRIMARY_AUDIENCE,
)
from football_forecast.evaluation.m4_unattested_digest import (
    verify_unattested_postmatch_score_digests,
)
from football_forecast.research.m4_future_rpl_independent import MATCHTV_URL
from football_forecast.research.m4_future_rpl_source import COMPETITION
from football_forecast.research.m4_github_time_attestation import (
    _keys_from_github, _token_for_audience,
)

STAGE = "OWNER_GATE"
READONLY_MODE = "M4_RESULT_READONLY"
MANUAL_MODE = "M4_RESULT_MANUAL_REVIEW_READONLY"
PRELIMINARY_MODE = "M4_PRELIMINARY_METRICS_READONLY"
_REVIEWED_PRELIMINARY_EXCLUSIONS: dict[int, tuple[str, ...]] = {}
MAX_JSON = 150_000
MAX_HTML = 8_000_000
FROZEN_MODEL_SHA = "b3eeb4cf950c38507572c6c6b4e3db7f133cf7cc2ee0593b2d940c66394b0a0c"
GH_ENV_KEYS = (
    "GITHUB_REPOSITORY", "GITHUB_REF", "GITHUB_ACTOR", "GITHUB_EVENT_NAME",
    "GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT",
    "ACTIONS_ID_TOKEN_REQUEST_URL", "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        raise URLError("M4 A6 redirect refused")


def _deny():
    raise DataError("M4-A6 protected readonly verification refused")


def _gate():
    expected = {
        "GITHUB_REPOSITORY": "StanleyLl0yd/FootballForecast",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_ACTOR": "StanleyLl0yd",
        "GITHUB_ACTOR_ID": "131160519",
        "GITHUB_TRIGGERING_ACTOR": "StanleyLl0yd",
        "M4_RESULT_READONLY_GATE": "true",
    }
    if (any(os.getenv(k) != v for k, v in expected.items())
            or os.getenv("M4_RESULT_READONLY_MODE") not in (
                READONLY_MODE, MANUAL_MODE, PRELIMINARY_MODE, STORE_MODE,
            )
            or os.getenv("GITHUB_EVENT_NAME") not in ("issue_comment", "workflow_dispatch")
            or not os.getenv("GITHUB_RUN_ID", "").isdigit()
            or not os.getenv("GITHUB_RUN_ATTEMPT", "").isdigit()
            or len(os.getenv("GITHUB_SHA", "")) != 40):
        _deny()
    key = os.getenv("OPENFOOT_API_KEY", "")
    if not key.startswith("of_live_") or not 16 <= len(key) <= 264:
        _deny()
    for name in ("PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD", "PGSSLROOTCERT"):
        if not os.getenv(name):
            _deny()
    return key


def _preliminary_context(mode):
    raw = os.getenv("M4_PRELIMINARY_ROUND", "15")
    if raw == "15":
        return 15, tuple(sorted(PENDING_KDK_FIXTURES))
    if (mode not in (PRELIMINARY_MODE, STORE_MODE)
            or re.fullmatch(r"1[89]|2[0-9]|30", raw) is None):
        _deny()
    round_number = int(raw)
    ids = postmatch_round_ids(round_number)
    exclusions = _REVIEWED_PRELIMINARY_EXCLUSIONS.get(round_number)
    if (type(exclusions) is not tuple or len(exclusions) > 8
            or any(type(key) is not str or key not in ids for key in exclusions)
            or len(set(exclusions)) != len(exclusions)):
        _deny()
    return round_number, exclusions


def _manual_input():
    # Consume the private owner-supplied record, never workflow/event payload
    # or a repository file. Reject malformed input before DB/network access.
    mode = os.getenv("M4_RESULT_READONLY_MODE")
    raw = os.environ.pop("M4_MANUAL_REVIEW_JSON", "")
    if mode == MANUAL_MODE:
        return parse_manual_review_batch(raw, datetime.now(UTC))
    if mode not in (READONLY_MODE, PRELIMINARY_MODE, STORE_MODE) or raw:
        _deny()
    return {}


def _manual_review_counts(anchors, kinds, reviews):
    # Counts are only private-candidate coverage, never scored outcomes.
    if len(anchors) != 8 or len(kinds) != 8:
        _deny()
    anchor_keys = {anchor.fixture.fixture_key for anchor in anchors}
    if set(reviews) - anchor_keys:
        _deny()
    submitted = candidates = forecast_candidates = 0
    for anchor, kind in zip(anchors, kinds, strict=True):
        review = reviews.get(anchor.fixture.fixture_key)
        if review is None:
            continue
        submitted += 1
        if review.classification == CANDIDATE:
            candidates += 1
            if kind == "FORECAST":
                forecast_candidates += 1
    return {
        "manualReviewedFixtures": submitted,
        "manualCandidateFixtures": candidates,
        "manualForecastCandidates": forecast_candidates,
        "manualExcludedForecasts": 6 - forecast_candidates,
    }


def _connection():
    import psycopg
    return psycopg.connect(
        host=os.environ["PGHOST"], user=os.environ["PGUSER"],
        dbname=os.environ["PGDATABASE"], password=os.environ["PGPASSWORD"],
        sslmode="verify-full", sslrootcert=os.environ["PGSSLROOTCERT"],
        connect_timeout=10,
        options="-c default_transaction_read_only=on -c statement_timeout=90000",
    )


def _read_immutable_a5(*, preliminary=False, round_number=15):
    if not preliminary and round_number != 15:
        _deny()
    ids = postmatch_round_ids(round_number)
    # Only the separate preliminary mode reads probabilities.
    extra = (
        ",e.fixture_key,e.previous_entry_id,e.idempotency_sha256,"
        "e.home_win,e.draw,e.away_win,e.abstention_reason,"
        "greatest(c.source_observed_at,c.kickoff_observed_at)"
        if preliminary else ""
    )
    with _connection() as conn, conn.cursor() as cur:
        cur.execute("set transaction isolation level REPEATABLE READ READ ONLY")
        if preliminary:
            require_unstored_cohort(cur, round_number)
        cur.execute(
            """select c.fixture_key,c.kickoff_at,c.home_club_key,c.away_club_key,
                      p.source_match_id,p.home_provider_team_id,
                      p.away_provider_team_id,c.captured_at,p.committed_at,
                      e.entry_kind,e.entry_state,e.committed_at,
                      e.publication_allowed,e.holdout_2025_26_read,e.revision,
                      m.model_sha256,m.model_state,m.production_approved,
                      m.public_release_allowed,m.holdout_2025_26_read"""
            + extra + """
               from ff_private.ff_m4_future_captures c
               join ff_private.ff_m4_time_proofs p on p.capture_id=c.id
               join ff_private.ff_m4_shadow_entries e on e.capture_id=c.id
               join ff_private.ff_m4_candidate_models m on m.id=e.model_id
               where c.competition='RPL' and c.season='2026/27'
                 and c.fixture_key like %s
               order by c.kickoff_at,c.fixture_key""",
            (f"rpl-2026-27-r{round_number}-%",),
        )
        rows = cur.fetchall()
        conn.rollback()
    if len(rows) != 8:
        _deny()
    anchors = []
    kinds = []
    versions = []
    seen_ids = set()
    for row in rows:
        (key, kickoff, home, away, source_id, home_id, away_id, captured,
         proof_committed, kind, state, shadow_committed, publication, holdout,
         revision, model_sha, model_state, approved, public_model, holdout_model) = row[:20]
        if (type(key) is not str or key in seen_ids
                or not isinstance(kickoff, datetime)
                or kickoff.utcoffset() != timedelta(0)
                or not (captured < kickoff - timedelta(minutes=15)
                        and proof_committed < kickoff - timedelta(minutes=15)
                        and shadow_committed < kickoff - timedelta(minutes=15))
                or revision != 1
                or kind not in ("FORECAST", "ABSTAIN")
                or state != "PRIVATE_SHADOW_UNAPPROVED"
                or publication is not False or holdout is not False
                or model_sha != FROZEN_MODEL_SHA
                or model_state != "SHADOW_CANDIDATE_UNAPPROVED"
                or approved is not False or public_model is not False
                or holdout_model is not False):
            _deny()
        seen_ids.add(key)
        anchors.append(A5PostmatchAnchor(
            fixture=FrozenFixtureIdentity(
                fixture_key=key, source_match_id=source_id,
                kickoff_at=kickoff.astimezone(UTC),
                home_club_key=home, away_club_key=away,
            ),
            home_provider_id=home_id,
            away_provider_id=away_id,
        ))
        kinds.append(kind)
        if preliminary:
            (entry_key, previous_id, input_sha, h, draw, a, reason, observed) = row[20:]
            if entry_key != key or previous_id is not None:
                _deny()
            if kind == "ABSTAIN" and any(v is not None for v in (h, draw, a)):
                _deny()
            if not isinstance(observed, datetime) or not observed <= captured <= proof_committed:
                _deny()
            versions.append(ShadowVersion(
                fixture_key=key, revision=revision, kickoff_at=kickoff,
                observed_at=observed, committed_at=shadow_committed,
                model_sha256=model_sha, input_sha256=input_sha, kind=kind,
                probs=(h, draw, a) if kind == "FORECAST" else None,
                prior=UNIFORM_1X2_BASELINE if kind == "FORECAST" else None,
                abstention_reason=reason,
            ))
    if set(seen_ids) != set(ids):
        _deny()
    if round_number == 15 and (kinds.count("FORECAST"), kinds.count("ABSTAIN")) != (6, 2):
        _deny()
    if preliminary:
        return tuple(anchors), tuple(kinds), tuple(versions)
    return tuple(anchors), tuple(kinds)


def _fetch(opener, url, headers, content_type, limit):
    with opener.open(Request(url, headers=headers, method="GET"), timeout=15) as response:
        if response.status != 200 or content_type not in response.headers.get(
            "Content-Type", ""
        ).lower():
            _deny()
        raw = response.read(limit + 1)
    if not 2 <= len(raw) <= limit:
        _deny()
    return raw


def _source_status_capability(claim: ProviderResultClaim) -> str:
    """Describe only the source field's shape, NEVER the actual final truth."""
    if type(claim) is not ProviderResultClaim or claim.issuer != "openfoot":
        _deny()
    if (claim.status, claim.result_kind) == ("finished", "played"):
        return "explicit_played_field"
    if (claim.status, claim.result_kind) == (
        "score_displayed_unverified", "unknown"
    ):
        return "unknown_played_field"
    _deny()


def main():
    global STAGE
    key = _gate()
    STAGE = "MANUAL_INPUT"
    mode = os.getenv("M4_RESULT_READONLY_MODE")
    manual_mode = mode == MANUAL_MODE
    preliminary_mode = mode in (PRELIMINARY_MODE, STORE_MODE)
    round_number, known_exclusions = _preliminary_context(mode)
    manual_input = _manual_input()
    manual_reviews = {}
    STAGE = "IMMUTABLE_A5_READ"
    versions = ()
    preliminary_pairs = []
    preliminary_refusals = set()
    if preliminary_mode:
        anchors, kinds, versions = _read_immutable_a5(
            preliminary=True, round_number=round_number,
        )
        # Validate all original forecasts and identities before I/O.
        inspected_at = datetime.now(UTC)
        summarize_provider_agreement(
            versions, (), known_exclusions, inspected_at, round_number=round_number,
        )
        for anchor in anchors:
            _verify_anchor(anchor, inspected_at, round_number=round_number)
        if not any(kind == "FORECAST" and anchor.fixture.fixture_key not in known_exclusions
                   for anchor, kind in zip(anchors, kinds, strict=True)):
            STAGE = "PRELIMINARY_NO_ELIGIBLE_PROVIDER_PAIRS"
            _deny()
    else:
        anchors, kinds = _read_immutable_a5()
    opener = build_opener(_NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    STAGE = "TRUSTED_GITHUB_KEY_DISCOVERY"
    jwks = _keys_from_github()
    STAGE = "LIVE_POSTMATCH_CLAIMS"
    digests = []
    openfoot_played_field_count = 0
    openfoot_unknown_field_count = 0
    github_env = {name: os.environ[name] for name in GH_ENV_KEYS}
    for ordinal, anchor in enumerate(anchors, 1):
        fixture = anchor.fixture
        if preliminary_mode and (
            kinds[ordinal - 1] == "ABSTAIN" or fixture.fixture_key in known_exclusions
        ):
            continue
        STAGE = "POSTMATCH_SOURCE_" + str(ordinal)
        day = fixture.kickoff_at.date().isoformat()
        query = {"competition": COMPETITION, "season": "2026/27",
                 "team": anchor.home_provider_id}
        if not preliminary_mode:
            query["date"] = day
        primary_body = _fetch(
            opener, "https://openfootapi.com/v1/matches?" + urlencode(query),
            {"Accept": "application/json", "Authorization": "Bearer " + key,
             "User-Agent": "FootballForecast-M4-A6-Owner-Readonly/1"},
            "application/json", MAX_JSON,
        )
        primary_observed = datetime.now(UTC)
        try:
            if preliminary_mode:
                primary = parse_openfoot_team_score_observation(
                    primary_body, anchor, primary_observed, round_number=round_number,
                )
            else:
                primary = parse_openfoot_score_observation(
                    primary_body, anchor, primary_observed,
                )
        except OpenFootObservationRefused as exc:
            if exc.category not in OPENFOOT_REFUSAL_CATEGORIES:
                _deny()
            if preliminary_mode:
                preliminary_refusals.add("OPENFOOT_" + exc.category)
                continue
            STAGE = "OPENFOOT_" + exc.category
            raise
        except DataError:
            if preliminary_mode:
                preliminary_refusals.add("OPENFOOT_INVALID_ANCHOR")
                continue
            raise
        # Aggregate ONLY the presence of the explicit source status field.
        # This is NOT authentication of real played/technical final status.
        status_bucket = _source_status_capability(primary)
        if status_bucket == "explicit_played_field":
            openfoot_played_field_count += 1
        elif status_bucket == "unknown_played_field":
            openfoot_unknown_field_count += 1
        else:
            _deny()
        STAGE = "POSTMATCH_INDEPENDENT_" + str(ordinal)
        # Only the reviewed current-season calendar. Individual MatchTV
        # detail pages embed the sealed 2025/26 H2H and MUST NOT be fetched.
        corroboration_body = _fetch(
            opener, MATCHTV_URL,
            {"Accept": "text/html", "User-Agent": "FootballForecast-M4-A6-Readonly/1"},
            "text/html", MAX_HTML,
        )
        corroboration_observed = datetime.now(UTC)
        try:
            corroboration = parse_matchtv_result_candidate(
                corroboration_body, anchor, corroboration_observed, round_number=round_number,
            )
        except DataError:
            if preliminary_mode:
                preliminary_refusals.add("MATCHTV_PARSE")
                continue
            raise
        if preliminary_mode and (primary.home_goals, primary.away_goals) != (
            corroboration.home_goals, corroboration.away_goals
        ):
            preliminary_refusals.add("PROVIDER_DISAGREEMENT")
            continue
        STAGE = "POSTMATCH_GITHUB_DIGEST_" + str(ordinal)
        primary_token = _token_for_audience(
            PRIMARY_AUDIENCE + primary.source_response_sha256, github_env,
        )
        corroboration_token = _token_for_audience(
            CORROBORATION_AUDIENCE + corroboration.source_response_sha256,
            github_env,
        )
        compared_at = datetime.now(UTC)
        evidence = verify_unattested_postmatch_score_digests(
            fixture, primary, corroboration, primary_body,
            corroboration_body, primary_token, corroboration_token,
            jwks, github_env, compared_at, round_number=round_number,
        )
        if (not evidence.github_digest_time_attested
                or evidence.publisher_authenticity_attested
                or evidence.independent_played_final_attested
                or evidence.settlement_authorized
                or evidence.scoring_authorized
                or evidence.publication_authorized
                or evidence.model_approved
                or evidence.holdout_2025_26_read):
            _deny()
        if preliminary_mode:
            preliminary_pairs.append(ProviderPair(fixture, primary, corroboration, compared_at))
            continue
        # The manual route reuses the already verified provider comparison;
        # it never fetches a club or RFS document and cannot sign its bytes.
        if fixture.fixture_key in manual_input:
            STAGE = "MANUAL_COMPARE_" + str(ordinal)
            review = assess_manual_result_review(
                fixture, primary, corroboration,
                manual_input[fixture.fixture_key], datetime.now(UTC),
            )
            if (
                sha256(review.manifest_bytes).hexdigest() != review.manifest_sha256
                or review.publisher_authenticated
                or review.github_digest_time_attested
                or review.played_final_attested
                or review.kdk_clearance_attested
                or review.settlement_authorized
                or review.scoring_authorized
                or review.model_approved
                or review.publication_authorized
                or review.holdout_2025_26_read
            ):
                _deny()
            manual_reviews[fixture.fixture_key] = review
        # Only digest-derived opaque proof, never scores or match details.
        digests.append(sha256(
            (evidence.primary_token_sha256 +
             evidence.corroboration_token_sha256).encode()
        ).hexdigest())
    if preliminary_mode:
        STAGE = "PRELIMINARY_PRIVATE_COMPUTATION"
        summary = summarize_provider_agreement(
            versions, tuple(preliminary_pairs), known_exclusions,
            datetime.now(UTC), round_number=round_number,
        )
        # Public repository: no metrics, count of included outcomes, per-fixture
        # labels or reversible metric digest in the receipt. This is a rehearsal
        # of protected computation, not a private delivery channel.
        if summary.preliminary_scored == 0:
            # One fixed aggregate failure class only; no fixture, score,
            # provider payload, counts or private identifiers in logs.
            STAGE = (
                "PRELIMINARY_NO_ELIGIBLE_" + next(iter(preliminary_refusals))
                if len(preliminary_refusals) == 1
                else "PRELIMINARY_NO_ELIGIBLE_PROVIDER_PAIRS"
            )
            _deny()
        if mode == STORE_MODE:
            STAGE = "PRELIMINARY_AGGREGATE_STORE_CONNECTION"
            connection = _connection()
            STAGE = "PRELIMINARY_AGGREGATE_STORE_VALIDATION"
            try:
                receipt = store_summary(
                    connection, summary, os.environ["GITHUB_RUN_ID"],
                    os.environ["GITHUB_RUN_ATTEMPT"], os.environ["GITHUB_SHA"],
                )
            except PreliminaryStorageRefused as exc:
                STAGE = "PRELIMINARY_AGGREGATE_STORE_" + exc.phase
                raise
            print(dumps(receipt, sort_keys=True, separators=(",", ":")))
            return
        print(dumps({
            "kind": "M4_PRIVATE_PRELIMINARY_COMPUTED_NOT_EXPORTED",
            "runId": os.environ["GITHUB_RUN_ID"],
            "codeSha": os.environ["GITHUB_SHA"],
            "databaseWrite": False,
            "playedFinalAttested": False,
            "settlementAuthorized": False,
            "publicationAuthorized": False,
            "holdout2025_26Read": False,
        }, sort_keys=True, separators=(",", ":")))
        return

    STAGE = "FINAL_READONLY_RECEIPT"
    if (len(digests) != 8 or
            openfoot_played_field_count + openfoot_unknown_field_count != 8):
        _deny()
    if set(manual_input) != set(manual_reviews):
        _deny()
    manual_counts = _manual_review_counts(anchors, kinds, manual_reviews)
    print(dumps({
        "kind": "M4_PRIVATE_POSTMATCH_UNATTESTED_READONLY",
        "manualReviewMode": manual_mode,
        **manual_counts,
        "runId": os.environ["GITHUB_RUN_ID"],
        "codeSha": os.environ["GITHUB_SHA"],
        "fixtures": len(anchors),
        "forecasts": kinds.count("FORECAST"),
        "abstentions": kinds.count("ABSTAIN"),
        "candidates": len(digests),
        "openfootExplicitPlayedFieldCount": openfoot_played_field_count,
        "openfootUnknownPlayedFieldCount": openfoot_unknown_field_count,
        "matchtvUnknownPlayedFieldCount": len(digests),
        "sourceStatusSchemaOnly": True,
        "batchTokenDigestSha256": sha256("|".join(digests).encode()).hexdigest(),
        "githubDigestTimeVerified": True,
        "publisherAuthenticityAttested": False,
        "playedFinalAttested": False,
        "databaseWrite": False,
        "settlementAuthorized": False,
        "scoringAuthorized": False,
        "publicationAuthorized": False,
        "holdout2025_26Read": False,
    }, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Only a bounded hard-coded stage and fixture ordinal, no credentials,
        # private source content, team names, IDs, scores, JWTs or response.
        print("M4_PRIVATE_POSTMATCH_REFUSED_AT=" + STAGE, file=sys.stderr)
        sys.exit(2)

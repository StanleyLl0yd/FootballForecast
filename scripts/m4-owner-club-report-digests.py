#!/usr/bin/env python3
"""M4-A6: protected owner-only public club report raw-byte READONLY probe.

Only pinned club-operated pages describing 2026/27 round-15 matches.
No historical fixture search or follows, DB credentials, private A5 queries,
scores, predictions or fetched bodies in logs. Eight GitHub OIDC RS256 digest
time proofs verify PROTECTED runner observations, NOT publisher signatures
or original first-serving times. No played-final or KDK clearance.

Operationally paused: the current source-use review permits no new
automated club-document request. Pinned locators are not access grants.
"""
import os
import re
import ssl
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import dumps
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_club_report_review import CLUB_REPORTS
from football_forecast.research.m4_github_time_attestation import (
    CLUB_REPORT_WORKFLOW,
    _keys_from_github,
    _token_for_audience,
    verify_github_time_jwt,
)

STAGE = "OWNER_GATE"
MAX_HTML = 8_000_000
AUDIENCE = "ff-m4-2026-27-club-report-sha256-"
# Empty by design. Only a separate reviewed source-use decision may change
# this immutable code-level allowlist. No environment or dispatch override.
AUTOMATED_SOURCE_USE_APPROVED: frozenset[str] = frozenset()
GH_ENV_KEYS = (
    "GITHUB_REPOSITORY",
    "GITHUB_REF",
    "GITHUB_ACTOR",
    "GITHUB_EVENT_NAME",
    "GITHUB_SHA",
    "GITHUB_RUN_ID",
    "GITHUB_RUN_ATTEMPT",
    "ACTIONS_ID_TOKEN_REQUEST_URL",
    "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
)


_SAFE_CAUSES = frozenset({
    "REDIRECT", "HTTP_401", "HTTP_403", "HTTP_404", "HTTP_410",
    "HTTP_429", "HTTP_5XX", "HTTP_OTHER", "MIME", "BODY_SIZE",
    "TRANSPORT", "NON_200",
})


class _ClubSourceRefusal(DataError):
    """Known-safe local code; untrusted response content never escapes."""

    def __init__(self, cause: str):
        if cause not in _SAFE_CAUSES:
            cause = "HTTP_OTHER"
        self.cause = cause
        super().__init__("M4-A6 protected club source redirect/status refused")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        raise _ClubSourceRefusal("REDIRECT")


def _deny():
    raise DataError("M4-A6 protected club report read-only digest refusal")


def _gate():
    expected = {
        "GITHUB_REPOSITORY": "StanleyLl0yd/FootballForecast",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_ACTOR": "StanleyLl0yd",
        "GITHUB_ACTOR_ID": "131160519",
        "GITHUB_TRIGGERING_ACTOR": "StanleyLl0yd",
        "M4_CLUB_READONLY_GATE": "true",
        "M4_CLUB_READONLY_MODE": "M4_CLUB_READONLY",
    }
    if (
        any(os.getenv(key) != value for key, value in expected.items())
        or os.getenv("GITHUB_EVENT_NAME") not in ("issue_comment", "workflow_dispatch")
        or re.fullmatch(r"[a-f0-9]{40}", os.getenv("GITHUB_SHA", "")) is None
        or not os.getenv("GITHUB_RUN_ID", "").isdigit()
        or not os.getenv("GITHUB_RUN_ATTEMPT", "").isdigit()
        or not os.getenv("ACTIONS_ID_TOKEN_REQUEST_URL")
        or not os.getenv("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    ):
        _deny()


def _require_source_use(urls: frozenset[str]) -> None:
    if not urls or not urls <= AUTOMATED_SOURCE_USE_APPROVED:
        raise DataError("M4-A6 club source use not approved")


def _fetch_html(opener, url: str) -> bytes:
    if url not in {value[1] for value in CLUB_REPORTS.values()}:
        _deny()
    if not url.startswith("https://"):
        _deny()
    _require_source_use(frozenset({url}))
    try:
        with opener.open(
            Request(
                url,
                headers={
                    "Accept": "text/html",
                    "User-Agent": "FootballForecast-M4-A6-Club-Readonly/1",
                },
                method="GET",
            ),
            timeout=15,
        ) as response:
            if response.status != 200:
                raise _ClubSourceRefusal("NON_200")
            # The media type must be exactly text/html, not a substring
            # embedded in an unrelated or attacker-controlled MIME value.
            media_type = response.headers.get(
                "Content-Type", ""
            ).split(";", 1)[0].strip().lower()
            if media_type != "text/html":
                raise _ClubSourceRefusal("MIME")
            body = response.read(MAX_HTML + 1)
    except HTTPError as exc:
        # Only allowlisted numeric status categories; NEVER include response
        # headers, text, request URL, query string or exception messages.
        if exc.code in (401, 403, 404, 410, 429):
            raise _ClubSourceRefusal("HTTP_" + str(exc.code)) from None
        if 500 <= exc.code <= 599:
            raise _ClubSourceRefusal("HTTP_5XX") from None
        raise _ClubSourceRefusal("HTTP_OTHER") from None
    except URLError:
        raise _ClubSourceRefusal("TRANSPORT") from None
    if not 512 <= len(body) <= MAX_HTML:
        raise _ClubSourceRefusal("BODY_SIZE")
    return body


def main():
    global STAGE
    _gate()
    if len(CLUB_REPORTS) != 8:
        _deny()
    # Preflight the entire batch before any network call, even GitHub key
    # discovery. A partial permitted subset cannot run the legacy batch.
    STAGE = "SOURCE_USE_GATE"
    _require_source_use(frozenset(url for _, url in CLUB_REPORTS.values()))
    STAGE = "TRUSTED_GITHUB_KEY_DISCOVERY"
    jwks = _keys_from_github()
    env = {key: os.environ[key] for key in GH_ENV_KEYS}
    opener = build_opener(
        _NoRedirect(), HTTPSHandler(context=ssl.create_default_context())
    )
    digests: list[str] = []
    body_digests: set[str] = set()
    for i, (fixture_key, (_publisher, url)) in enumerate(
        sorted(CLUB_REPORTS.items()), 1
    ):
        STAGE = "PINNED_CURRENT_SEASON_CLUB_" + str(i)
        if not fixture_key.startswith("rpl-2026-27-r15-"):
            _deny()
        # No generic match/season endpoints and no redirect-following.
        body = _fetch_html(opener, url)
        observed_at = datetime.now(UTC)
        primary_digest = sha256(body).hexdigest()
        del body
        # A unique OIDC token per request cannot prove unique source bytes.
        # Reject a repeated HTML body BEFORE timestamp-token issuance.
        if primary_digest in body_digests:
            _deny()
        body_digests.add(primary_digest)
        STAGE = "GITHUB_CLUB_DIGEST_" + str(i)
        token = _token_for_audience(AUDIENCE + primary_digest, env)
        verified_at = datetime.now(UTC)
        issued, _public_jwk = verify_github_time_jwt(
            token, AUDIENCE + primary_digest, jwks, env,
            observed_at, verified_at, workflow_ref=CLUB_REPORT_WORKFLOW,
        )
        issued_at = datetime.fromisoformat(issued.replace("Z", "+00:00"))
        kickoff = datetime.strptime(
            fixture_key[-13:], "%Y%m%d-%H%M"
        ).replace(tzinfo=UTC)
        if (
            issued_at < kickoff + timedelta(minutes=90)
            or issued_at < observed_at.replace(microsecond=0)
            or issued_at > verified_at + timedelta(seconds=5)
        ):
            _deny()
        # No body, source URL, fixture score, or token is printed/uploaded.
        digests.append(sha256(
            (primary_digest + sha256(token.encode("ascii")).hexdigest()).encode()
        ).hexdigest())
    STAGE = "AGGREGATE_READONLY_RECEIPT"
    if len(digests) != 8 or len(set(digests)) != 8 or len(body_digests) != 8:
        _deny()
    print(dumps({
        "kind": "M4_PRIVATE_CLUB_RAW_DIGESTS_UNATTESTED_READONLY",
        "runId": os.environ["GITHUB_RUN_ID"],
        "codeSha": os.environ["GITHUB_SHA"],
        "clubBodies": len(digests),
        "batchTokenDigestSha256": sha256("|".join(digests).encode()).hexdigest(),
        "githubDigestTimeVerified": True,
        "publisherFirstServingAttested": False,
        "officialMatchProtocolAttested": False,
        "onFieldPlayedAttested": False,
        "kdkClearanceAttested": False,
        "databaseWrite": False,
        "settlementAuthorized": False,
        "scoringAuthorized": False,
        "modelApproved": False,
        "publicationAuthorized": False,
        "holdout2025_26Read": False,
    }, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except _ClubSourceRefusal as exc:
        # Only fixed stage/ordinal and hard-coded transport category, no URL,
        # response, sensitive HTTP headers, JWT, body or dynamic error string.
        print(
            "M4_PRIVATE_CLUB_READONLY_REFUSED_AT=" + STAGE +
            "_CAUSE_" + exc.cause, file=sys.stderr,
        )
        sys.exit(2)
    except Exception:
        print("M4_PRIVATE_CLUB_READONLY_REFUSED_AT=" + STAGE, file=sys.stderr)
        sys.exit(2)

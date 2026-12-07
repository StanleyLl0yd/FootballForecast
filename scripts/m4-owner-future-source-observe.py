#!/usr/bin/env python3
"""A5 protected network-only 15th-round source probe. No prediction or DB I/O.

Hard-coded 2026/27 future round. On ANY missing/revised fixture, report
unavailable privately and refuse to treat the cohort as an actual observation.
This probe does not separately corroborate club mapping or persist receipts.
"""
import os
import re
import ssl
import sys
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from json import dumps
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener, HTTPSHandler

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_github_time_attestation import (
    attest_future_source_digests,
    safe_oidc_phase,
)
from football_forecast.research.m4_future_rpl_identity import (
    verify_directed_future_identities,
)
from football_forecast.research.m4_future_rpl_independent import (
    MATCHTV_URL, MAX_CALENDAR_BYTES, verify_live_matchtv_calendar,
)
from football_forecast.research.m4_future_rpl_source import (
    CALENDAR, COMPETITION, FIRST_KICKOFF, M4_START, MAX_BYTES_PER_DAY,
    inspect_future_rpl_source,
)


STAGE = "PRECHECK"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        raise URLError("unexpected source redirect")


def main() -> None:
    global STAGE
    if (
        os.environ.get("GITHUB_REPOSITORY") != "StanleyLl0yd/FootballForecast"
        or os.environ.get("GITHUB_REF") != "refs/heads/main"
        or os.environ.get("GITHUB_ACTOR") != "StanleyLl0yd"
        or os.environ.get("M4_FUTURE_READONLY_GATE") != "true"
    ):
        raise RuntimeError("M4: owner/repository/gate not verified")
    # The legacy one-round probe must not consume source quota after expiry.
    if not M4_START < datetime.now(UTC) < FIRST_KICKOFF - timedelta(minutes=15):
        raise DataError("M4: expired or premature future source window")
    key = os.environ.get("OPENFOOT_API_KEY", "")
    if not key.startswith("of_live_") or not 16 <= len(key) <= 264:
        raise RuntimeError("M4: source credential unavailable")
    client = build_opener(NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    STAGE = "OPENFOOT_REQUEST"
    data = {}
    for day in CALENDAR:
        url = (
            "https://openfootapi.com/v1/matches?competition=" +
            COMPETITION + "&date=" + day
        )
        request = Request(url, headers={
            "Accept": "application/json",
            "Authorization": "Bearer " + key,
            "User-Agent": "FootballForecast-M4-Private-Source-Observation/1",
        }, method="GET")
        with client.open(request, timeout=15) as response:
            if (response.status != 200 or
                    "application/json" not in response.headers.get(
                        "Content-Type", "").lower()):
                raise RuntimeError("M4: source response unexpected")
            body = response.read(MAX_BYTES_PER_DAY + 1)
            if not 2 <= len(body) <= MAX_BYTES_PER_DAY:
                raise RuntimeError("M4: oversized or empty source")
            data[day] = body
    STAGE = "OPENFOOT_VALIDATE"
    receipt = inspect_future_rpl_source(data, datetime.now(UTC))
    # The source-ID/name validator is static; it is NOT independent evidence.
    STAGE = "INDEPENDENT_IDENTITY_VALIDATE"
    verify_directed_future_identities(data)
    # One genuinely NEW separate HTTPS publisher observation, not the static
    # predeclared dates/teams. Missing/changed/blocked publisher => fail closed.
    STAGE = "INDEPENDENT_CALENDAR_REQUEST"
    request = Request(MATCHTV_URL, headers={
        "Accept": "text/html",
        "User-Agent": "FootballForecast-M4-Private-Schedule-Corroboration/1",
    }, method="GET")
    with client.open(request, timeout=15) as response:
        if (response.status != 200 or
                "text/html" not in response.headers.get("Content-Type", "").lower()):
            raise RuntimeError("M4: independent calendar response unavailable")
        calendar = response.read(MAX_CALENDAR_BYTES + 1)
    calendar_observed = datetime.now(UTC)
    STAGE = "INDEPENDENT_CALENDAR_VALIDATE"
    calendar_digest = verify_live_matchtv_calendar(calendar, calendar_observed)
    if (receipt.forecast_written or receipt.public_forecasts_written or
            receipt.model_approved or receipt.holdout_2025_26_read or
            receipt.genuine_as_of_attested or
            receipt.independent_source_confirmed):
        raise RuntimeError("M4: unauthorized future source receipt")
    # No team names, IDs, match scores, source bytes, API keys or predictions
    # are ever emitted to the workflow logs or stored in GitHub artifacts.
    STAGE = "RECEIPT_FINALIZE"
    STAGE = "GITHUB_SIGNED_TIME"
    # The GitHub OIDC service signs the exact two independently observed
    # source digests after both bounded HTTPS reads, against runner identity.
    from datetime import datetime as _datetime

    source_observed = _datetime.fromisoformat(
        receipt.observation_completed_utc.replace("Z", "+00:00"))
    proof = attest_future_source_digests(
        receipt.source_envelopes_sha256, calendar_digest,
        source_observed, calendar_observed,
    )
    STAGE = "RECEIPT_FINALIZE"
    report = asdict(receipt)
    report["github_oidc_time_verified"] = True
    report["github_oidc_issuer"] = "https://token.actions.githubusercontent.com"
    report["source_oidc_issued_utc"] = proof.source_issued_utc
    report["kickoff_oidc_issued_utc"] = proof.kickoff_issued_utc
    report["source_oidc_jwt_sha256"] = proof.source_token_sha256
    report["kickoff_oidc_jwt_sha256"] = proof.kickoff_token_sha256
    report["immutable_pg_capture"] = False
    report["live_independent_calendar_observed_utc"] = calendar_observed.strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    report["live_independent_calendar_sha256"] = calendar_digest
    report["live_independent_calendar_verified"] = True
    report["live_independent_calendar_source"] = "MATCHTV_LIVE"
    print(dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Safe allowlisted stage and numeric indicators only. Never source body,
        # URL, provider error, team name/ID, match ID, token or private response.
        print("M4_UNAPPROVED_FUTURE_SOURCE_STAGE=" + STAGE, file=sys.stderr)
        if STAGE == "GITHUB_SIGNED_TIME":
            # Only an internally predetermined stage; never emit a JWT,
            # claim, signing key, provider body, request URL, or exception.
            print("M4_UNAPPROVED_OIDC_PHASE=" + safe_oidc_phase(),
                  file=sys.stderr)
        code = str(exc) if isinstance(exc, DataError) else ""
        if STAGE == "INDEPENDENT_CALENDAR_VALIDATE" and re.fullmatch(
            r"M4_(?:CALENDAR_(?:BOUND_(?:SMALL|LARGE)|CLOCK|UTF8|"
            r"SLOT_[1-8]_REJECT_COUNT_[0-9]_MARKERS_[01]{4})|"
            r"MATCHTV_(?:BOUND_(?:SMALL|LARGE)|CLOCK|UTF8|ROUND|DAYS|DAY_ORDER|"
            r"SLOT_[1-8]_UNVERIFIED))", code,
        ):
            print("M4_UNAPPROVED_CALENDAR_REASON=" + code, file=sys.stderr)
        sys.exit(2)

"""Compare one current-season day against MatchTV. Aggregate evidence only."""
import hashlib
import json
import urllib.error
import urllib.request
from datetime import UTC, datetime

from football_forecast.research.m4_footyferret_current import compare_day
from football_forecast.research.m4_future_rpl_independent import (
    MATCHTV_SEASON_URL,
    MAX_CALENDAR_BYTES,
)

DAY = "2026-12-05"
ORIGIN = "https://footyferret.com"
PATH = f"/api/v1/days/{DAY}.json"
MAX_BYTES = 2_000_000
SLUG = "premier-league-russia"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def extract_rows(payload):
    if not isinstance(payload, dict):
        raise ValueError("invalid envelope")
    required = {"kind", "url", "api", "updated_utc", "attribution", "terms", "data"}
    if not required.issubset(payload):
        raise ValueError("missing documented envelope fields")
    if payload["api"] not in (PATH, ORIGIN + PATH):
        raise ValueError("unexpected source endpoint")
    # Only emit schema shape and exact RPL group count, never match rows,
    # arbitrary strings, teams, provider predictions or other competitions.
    data = payload["data"]
    if not isinstance(data, dict):
        raise ValueError("unrecognized day data shape")
    if data.get("date") != DAY:
        raise ValueError("unexpected day")
    groups = data.get("competitions", data.get("groups"))
    if not isinstance(groups, list) or len(groups) > 500:
        raise ValueError("unrecognized competition grouping")
    matching = []
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError("unrecognized competition entry")
        comp = group.get("competition")
        slug = group.get("slug", group.get("competition_slug"))
        if isinstance(comp, dict):
            slug = comp.get("slug", slug)
        elif isinstance(comp, str) and comp == SLUG:
            slug = comp
        if slug == SLUG:
            matching.append(group)
    if len(matching) != 1:
        raise ValueError(f"exact RPL groups={len(matching)}")
    rows = matching[0].get("matches", matching[0].get("fixtures"))
    if not isinstance(rows, list) or not 1 <= len(rows) <= 8:
        raise ValueError("unrecognized or incomplete RPL day rows")
    if not all(isinstance(row, dict) for row in rows):
        raise ValueError("invalid match object")
    return rows


def fetch(url, content_type, limit):
    request = urllib.request.Request(url, headers={
        "Accept": content_type,
        "User-Agent": "FootballForecast-current-reference/1.0 "
        "(https://github.com/StanleyLl0yd/FootballForecast)",
    })
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=15) as response:
        if response.status != 200 or response.headers.get_content_type() != content_type:
            raise ValueError("unexpected HTTP response")
        raw = response.read(limit + 1)
    if not 0 < len(raw) <= limit:
        raise ValueError("response size exceeded")
    return raw


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON key")
        value[key] = item
    return value


def main():
    stage = "FOOTYFERRET_FETCH"
    try:
        body = fetch(ORIGIN + PATH, "application/json", MAX_BYTES)
        stage = "FOOTYFERRET_ENVELOPE"
        rows = extract_rows(json.loads(body, object_pairs_hook=unique_object))
        stage = "MATCHTV_FETCH"
        calendar = fetch(MATCHTV_SEASON_URL, "text/html", MAX_CALENDAR_BYTES)
        stage = "FACT_COMPARISON"
        result = compare_day(rows, calendar, datetime.now(UTC))
        result["response_sha256"] = hashlib.sha256(body).hexdigest()
        result["reference_sha256"] = hashlib.sha256(calendar).hexdigest()
        print(json.dumps(result, sort_keys=True))
        if not result["day_agreement"]:
            raise SystemExit(1)
    except urllib.error.HTTPError as error:
        print(f"UNVERIFIED: {stage} HTTP {error.code}")
        raise SystemExit(1) from None
    except Exception as error:
        known = {
            "FF_DAY_ROWS", "FF_DAY_SCOPE", "FF_DAY_ADVERSE", "FF_DAY_IDENTITY",
            "FF_DAY_DATE", "FF_DAY_DUPLICATE", "FF_DAY_SCORE",
            "FF_REFERENCE_SIZE", "FF_REFERENCE_ROUND", "FF_REFERENCE_AMBIGUITY",
            "FF_REFERENCE_DUPLICATE", "FF_REFERENCE_ROWS", "FF_OBSERVATION_CLOCK",
        }
        code = str(error) if str(error) in known else "REFUSED"
        print(f"UNVERIFIED: {stage} {code}")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()

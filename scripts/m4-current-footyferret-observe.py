"""One bounded current-season day observation. No storage or provider payload logs."""
import hashlib
import json
import urllib.error
import urllib.request

DAY = "2026-12-05"
ORIGIN = "https://footyferret.com"
PATH = f"/api/v1/days/{DAY}.json"
MAX_BYTES = 2_000_000
SLUG = "premier-league-russia"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def inspect(payload):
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
    safe_keys = {
        "date", "day", "date_utc", "competitions", "groups", "matches",
        "totals", "summary", "fixtures", "count", "season",
    }
    shape = sorted(safe_keys.intersection(data))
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
    allowed_fields = {
        "slug", "id", "kickoff", "kickoff_utc", "date", "status", "state",
        "home", "away", "home_team", "away_team", "score", "home_score",
        "away_score", "result", "final_score", "season",
    }
    fields = sorted(set.intersection(*(set(row) for row in rows)) & allowed_fields)
    return {
        "kind": "CURRENT_DAY_SHAPE_OBSERVED",
        "date": DAY,
        "rpl_rows": len(rows),
        "recognized_data_fields": shape,
        "recognized_match_fields": fields,
        "results_verified": False,
        "full_season_verified": False,
        "persisted_rows": 0,
    }


def main():
    request = urllib.request.Request(
        ORIGIN + PATH,
        headers={
            "Accept": "application/json",
            "User-Agent": "FootballForecast-current-reference/1.0 "
            "(https://github.com/StanleyLl0yd/FootballForecast)",
        },
    )
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=15) as response:
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                raise ValueError("unexpected HTTP response")
            body = response.read(MAX_BYTES + 1)
        if not 0 < len(body) <= MAX_BYTES:
            raise ValueError("response size exceeded")
        result = inspect(json.loads(body))
        result["response_sha256"] = hashlib.sha256(body).hexdigest()
        print(json.dumps(result, sort_keys=True))
    except urllib.error.HTTPError as error:
        print(f"UNVERIFIED: HTTP {error.code}")
        raise SystemExit(1) from None
    except ValueError as error:
        # Only errors generated above have fixed text; JSON parse errors may
        # describe provider input. Never print those.
        if isinstance(error, json.JSONDecodeError):
            print("UNVERIFIED: invalid JSON")
        else:
            print(f"UNVERIFIED: {error}")
        raise SystemExit(1) from None
    except Exception:
        print("UNVERIFIED: transport or response failure")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()

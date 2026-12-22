"""Observe or persist only corroborated 2026/27 facts. No source body logs."""
import json
import os
import ssl
import sys
from datetime import UTC, datetime
from hashlib import sha256
from zoneinfo import ZoneInfo
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

from football_forecast.research.m4_current_catalog import corroborate_current_catalog
from football_forecast.research.m4_future_rpl_independent import MATCHTV_SEASON_URL, MAX_CALENDAR_BYTES
from football_forecast.research.m4_rsssf_current import SOURCE_URL


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url, limit):
    opener = build_opener(NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    req = Request(url, headers={
        "User-Agent": "FootballForecast-current-reference/1.0",
        "Accept": "text/html",
    })
    with opener.open(req, timeout=25) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("unexpected HTTP response")
        raw = response.read(limit + 1)
    if not 1 <= len(raw) <= limit:
        raise ValueError("source size")
    return raw


def persist(report, rsssf, matchtv, observed):
    import psycopg
    from psycopg.types.json import Jsonb

    if os.getenv("M4_CATALOG_AUTHORIZED") != "true" or os.getenv("GITHUB_REF") != "refs/heads/main":
        raise ValueError("protected main required")
    with psycopg.connect(
        sslmode="verify-full", sslrootcert=os.environ["PGSSLROOTCERT"], connect_timeout=10,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """insert into ff_private.ff_current_rpl_catalog_observations
                   (observed_at,rsssf_sha256,matchtv_sha256,code_sha,github_run_id,
                    github_run_attempt,rsssf_unique_candidates,matchtv_unique_candidates,
                    agreed_finished,agreed_scheduled,excluded,facts)
                   values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                   on conflict(github_run_id,github_run_attempt) do nothing returning id""",
                (observed, sha256(rsssf).hexdigest(), sha256(matchtv).hexdigest(),
                 os.environ["GITHUB_SHA"], int(os.environ["GITHUB_RUN_ID"]),
                 int(os.environ["GITHUB_RUN_ATTEMPT"]), report["rsssf_unique_candidates"],
                 report["matchtv_unique_candidates"], report["agreed_finished"],
                 report["agreed_scheduled"], report["excluded"], Jsonb(report["facts"])),
            )
            if cur.fetchone() is None:
                raise ValueError("duplicate observation attempt")


class CatalogRefused(ValueError):
    """Fixed stage/reason marker, never an upstream URL, body or DB error."""


def execute_stage(stage, operation, *args):
    try:
        return operation(*args)
    except HTTPError:
        reason = "HTTP"
    except URLError as exc:
        reason = "TIMEOUT" if isinstance(exc.reason, TimeoutError) else "NETWORK"
    except TimeoutError:
        reason = "TIMEOUT"
    except ValueError:
        reason = "VALIDATION"
    except Exception:
        reason = "FAILURE"
    raise CatalogRefused(f"CURRENT_RPL_CATALOG_{stage}_{reason}") from None


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("observe", "persist"):
        raise ValueError("mode")
    rsssf = execute_stage("RSSSF", fetch, SOURCE_URL, 3_000_000)
    matchtv = execute_stage("MATCHTV", fetch, MATCHTV_SEASON_URL, MAX_CALENDAR_BYTES)
    observed = datetime.now(UTC)
    report = execute_stage("CORROBORATE", corroborate_current_catalog, rsssf, matchtv, observed)
    if sys.argv[1] == "persist":
        execute_stage("PERSIST", persist, report, rsssf, matchtv, observed)
    counts = {key: value for key, value in report.items() if key != "facts"}
    print(json.dumps({
        "kind": "CURRENT_RPL_CATALOG_OBSERVATION",
        "mode": sys.argv[1], **counts,
        "rsssf_sha256": sha256(rsssf).hexdigest(),
        "matchtv_sha256": sha256(matchtv).hexdigest(),
        "observed_moscow_day": observed.astimezone(
            ZoneInfo("Europe/Moscow")
        ).date().isoformat(),
        "exact_kickoff_attested": False, "played_final_attested": False,
        "holdout_2025_26_read": False, "public_rows_written": 0,
    }, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except CatalogRefused as exc:
        print(str(exc))
        print("CURRENT_RPL_CATALOG_REFUSED")
        raise SystemExit(1) from None
    except Exception:
        print("CURRENT_RPL_CATALOG_REFUSED")
        raise SystemExit(1) from None


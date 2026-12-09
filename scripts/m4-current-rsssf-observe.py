#!/usr/bin/env python3
"""One bounded current RPL page; aggregate diagnostics only, no credentials."""
import json
from datetime import datetime
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_rsssf_current import SOURCE_URL, audit_current_rsssf


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    request = Request(SOURCE_URL, headers={
        "User-Agent": "FootballForecast-current-reference/1.0",
        "Accept": "text/html",
    })
    with build_opener(NoRedirect()).open(request, timeout=25) as response:
        if response.geturl() != SOURCE_URL or response.status != 200:
            raise ValueError("unexpected source response")
        data = response.read(3_000_001)
    day = datetime.now(ZoneInfo("Europe/Moscow")).date()
    print(json.dumps(audit_current_rsssf(data, day), sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except DataError as exc:
        raise SystemExit(f"UNVERIFIED: {exc}") from None
    except Exception as exc:
        raise SystemExit(f"UNVERIFIED: {type(exc).__name__}") from None

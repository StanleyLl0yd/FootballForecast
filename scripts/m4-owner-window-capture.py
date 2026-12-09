#!/usr/bin/env python3
"""Protected owner runner for preliminary private window forecasts.

One bounded current-season calendar GET, one verified frozen model, one
transaction per fixture. No source rows, model bytes, probabilities, IDs,
or database exceptions in stdout/stderr. Never writes the strict A5 ledger.
"""
import json
import os
import re
import ssl
import sys
from datetime import UTC, datetime
from hashlib import sha256
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

import psycopg

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_future_rpl_independent import (
    MATCHTV_SEASON_URL,
    MAX_CALENDAR_BYTES,
)
from football_forecast.research.m4_future_shadow import FROZEN_MODEL_SHA256, sealed_candidate_from_row
from football_forecast.research.m4_private_candidate import private_candidate_distribution
from football_forecast.research.m4_window_calendar import (
    discover_window_fixtures,
    unambiguous_provider_ids,
)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise DataError("M4_WINDOW_REDIRECT_REFUSED")


def gate():
    if (
        os.getenv("GITHUB_REPOSITORY") != "StanleyLl0yd/FootballForecast"
        or os.getenv("GITHUB_REF") != "refs/heads/main"
        or os.getenv("GITHUB_ACTOR") != "StanleyLl0yd"
        or os.getenv("GITHUB_ACTOR_ID") != "131160519"
        or os.getenv("GITHUB_TRIGGERING_ACTOR") != "StanleyLl0yd"
        or os.getenv("GITHUB_EVENT_NAME") not in {"issue_comment", "schedule", "workflow_dispatch"}
        or os.getenv("M4_WINDOW_AUTHORIZED") != "true"
        or not re.fullmatch(r"[a-f0-9]{40}", os.getenv("GITHUB_SHA", ""))
        or not all(re.fullmatch(r"[1-9]\d*", os.getenv(key, ""))
                   for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"))
    ):
        raise DataError("M4_WINDOW_OWNER_GATE")


def connect():
    return psycopg.connect(
        host=os.environ["PGHOST"], user=os.environ["PGUSER"],
        dbname=os.environ["PGDATABASE"], password=os.environ["PGPASSWORD"],
        sslmode="verify-full", sslrootcert=os.environ["PGSSLROOTCERT"],
        connect_timeout=10, options="-c statement_timeout=90000",
        autocommit=True,
    )


def fetch_calendar():
    opener = build_opener(NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    req = Request(MATCHTV_SEASON_URL, headers={
        "Accept": "text/html",
        "User-Agent": "FootballForecast-M4-Private-Window/1",
    }, method="GET")
    with opener.open(req, timeout=15) as response:
        if response.status != 200 or response.headers.get_content_type() != "text/html":
            raise DataError("M4_WINDOW_SOURCE_UNAVAILABLE")
        raw = response.read(MAX_CALENDAR_BYTES + 1)
    if not 1 <= len(raw) <= MAX_CALENDAR_BYTES:
        raise DataError("M4_WINDOW_SOURCE_BOUND")
    return raw, datetime.now(UTC)


def private_model_and_ids(cur):
    cur.execute(
        """select id,model_version,training_scope,training_matches,
                  distinct_clubs,source_manifest_sha256,eligible_rows_sha256,
                  model_sha256,model_bytes,model_state,production_approved,
                  public_release_allowed,holdout_2025_26_read,github_run_id
           from ff_private.ff_m4_candidate_models where model_sha256=%s""",
        (FROZEN_MODEL_SHA256,),
    )
    row = cur.fetchone()
    if row is None or cur.fetchone() is not None:
        raise DataError("M4_WINDOW_FROZEN_MODEL_ABSENT")
    model_id, candidate = sealed_candidate_from_row(row)
    cur.execute(
        """select c.home_club_key,p.home_provider_team_id
           from ff_private.ff_m4_future_captures c
           join ff_private.ff_m4_time_proofs p on p.capture_id=c.id
           where c.competition='RPL' and c.season='2026/27'
             and c.source_issuer='openfoot' and c.kickoff_issuer='matchtv'
             and not (c.publication_allowed or p.publication_allowed
                      or c.holdout_2025_26_read or p.holdout_2025_26_read
                      or p.model_approved)
           union
           select c.away_club_key,p.away_provider_team_id
           from ff_private.ff_m4_future_captures c
           join ff_private.ff_m4_time_proofs p on p.capture_id=c.id
           where c.competition='RPL' and c.season='2026/27'
             and c.source_issuer='openfoot' and c.kickoff_issuer='matchtv'
             and not (c.publication_allowed or p.publication_allowed
                      or c.holdout_2025_26_read or p.holdout_2025_26_read
                      or p.model_approved)"""
    )
    return model_id, candidate, unambiguous_provider_ids(cur.fetchall())


def decision(candidate, ids, fixture):
    home_id, away_id = ids.get(fixture.home), ids.get(fixture.away)
    if not home_id or not away_id or home_id == away_id:
        return ("ABSTAIN", "UNKNOWN_OR_AMBIGUOUS_CLUB_ID", home_id, away_id, *([None] * 5))
    model_ids = {row[0] for row in json.loads(candidate.artifact_bytes)["teams"]}
    if home_id not in model_ids or away_id not in model_ids:
        return ("ABSTAIN", "UNKNOWN_MODEL_CLUB_ID", home_id, away_id, *([None] * 5))
    result = private_candidate_distribution(candidate, home_id, away_id)
    result.validate()
    return ("FORECAST", None, home_id, away_id, result.home_win, result.draw,
            result.away_win, result.expected_home, result.expected_away)


def store(cur, fixture, model_id, prediction, digest, observed_at):
    cur.execute("select pg_advisory_xact_lock(hashtextextended(%s,0))",
                ("window:" + fixture.key,))
    previous = cur.execute(
        """select id,revision,round_number,window_start,window_end
           from ff_private.ff_m4_window_forecasts
           where fixture_key=%s and model_id=%s order by revision desc limit 1""",
        (fixture.key, model_id),
    ).fetchone()
    schedule = (fixture.round_number, fixture.window_start, fixture.window_end)
    if previous is not None and tuple(previous[2:]) == schedule:
        return "UNCHANGED"
    revision = 1 if previous is None else previous[1] + 1
    predecessor = None if previous is None else previous[0]
    row = cur.execute(
        """insert into ff_private.ff_m4_window_forecasts
           (round_number,home_club_key,away_club_key,window_start,window_end,
            model_id,revision,previous_entry_id,source_sha256,observed_at,code_sha,
            github_run_id,github_run_attempt,entry_kind,abstention_reason,
            home_provider_id,away_provider_id,home_win,draw,away_win,expected_home,expected_away)
           values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
           returning fixture_key,revision,entry_kind,kickoff_at,publication_allowed,
                     committed_at,window_start""",
        (fixture.round_number, fixture.home, fixture.away, fixture.window_start, fixture.window_end,
         model_id, revision, predecessor, digest, observed_at, os.environ["GITHUB_SHA"],
         int(os.environ["GITHUB_RUN_ID"]), int(os.environ["GITHUB_RUN_ATTEMPT"]), *prediction),
    ).fetchone()
    if (row is None or row[:5] != (fixture.key, revision, prediction[0], None, False)
            or row[5] > fixture.earliest_utc or row[6] != fixture.window_start):
        raise DataError("M4_WINDOW_READBACK")
    return "STORED"


def main():
    gate()
    with connect() as conn:
        with conn.transaction(), conn.cursor() as cur:
            cur.execute("set transaction read only")
            if cur.execute(
                "select to_regclass('ff_private.ff_m4_window_forecasts') is not null"
            ).fetchone() != (True,):
                print("M4_WINDOW_NOT_INSTALLED")
                return
            model_id, candidate, ids = private_model_and_ids(cur)
        raw, observed_at = fetch_calendar()
        fixtures = discover_window_fixtures(raw, observed_at)
        if not fixtures:
            print("M4_WINDOW_NO_ELIGIBLE_FIXTURES")
            return
        digest = sha256(raw).hexdigest()
        failed = 0
        # A match-level failure rolls back only that match, not its peers.
        for fixture in fixtures:
            try:
                prediction = decision(candidate, ids, fixture)
                with conn.transaction(), conn.cursor() as cur:
                    store(cur, fixture, model_id, prediction, digest, observed_at)
            except (DataError, psycopg.Error, ValueError):
                failed += 1
        if failed:
            # Do not publish match-level statuses, counts, or private details.
            print("M4_WINDOW_PARTIAL_FAILURE")
            sys.exit(1)
        print("M4_WINDOW_CYCLE_COMPLETED_PRIVATE")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Never serialize provider/DB errors or model values in public Actions.
        print("M4_WINDOW_CYCLE_REFUSED", file=sys.stderr)
        sys.exit(1)

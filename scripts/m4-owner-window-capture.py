#!/usr/bin/env python3
"""Protected owner runner for preliminary private window forecasts.

One bounded current-season calendar GET, one verified frozen model, one
transaction per fixture. No source rows, model bytes, probabilities, IDs,
or database exceptions in stdout/stderr. Never writes the strict A5 ledger.
"""
import hmac
import json
import os
import re
import ssl
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

import psycopg

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_window_results import (
    CalendarResult, ResultAgreement, calendar_results, compare_result, due_result_keys,
)
from football_forecast.research.m4_cold_start_prospective import prospective_pair
from football_forecast.research.m4_current_form import METHOD, current_form_distribution
from football_forecast.research.m4_current_form_source import ResultEvidence, admit_current_form
from football_forecast.research.m4_future_rpl_independent import (
    MATCHTV_SEASON_URL,
    MAX_CALENDAR_BYTES,
)
from football_forecast.research.m4_future_rpl_source import COMPETITION, MAX_BYTES_PER_DAY
from football_forecast.research.m4_future_shadow import FROZEN_MODEL_SHA256, sealed_candidate_from_row
from football_forecast.research.m4_private_candidate import private_candidate_distribution
from football_forecast.research.m4_round_refresh import (
    RefreshAnchor, baseline_refresh_status, nearest_round_displays, refresh_cutoff,
    refresh_period_start,
)
from football_forecast.research.m4_rpl_rest_context import admit_rpl_rest_context
from football_forecast.research.m4_window_calendar import (
    WindowFixture,
    discover_window_fixtures,
    planned_window,
    reviewed_model_ids,
    scheduled_displays,
    unambiguous_provider_ids,
)
from football_forecast.research.m4_window_execution import (
    ClaimedExecution, claim_once, execution_claim_sql, execution_insert_sql,
)
from football_forecast.research.m4_window_kickoff import (
    CalendarAnchor,
    corroborate_calendar_day,
    corroborate_scheduled_day,
    day_cutoff,
    pending_calendar_dates,
    pending_schedule_days,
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
        or os.getenv("M4_EXTRA_REFRESH", "false") not in {"true", "false"}
        or (os.getenv("M4_EXTRA_REFRESH") == "true"
            and os.getenv("GITHUB_EVENT_NAME") != "issue_comment")
        or not re.fullmatch(r"[a-f0-9]{40}", os.getenv("GITHUB_SHA", ""))
        or not all(re.fullmatch(r"[1-9]\d*", os.getenv(key, ""))
                   for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"))
    ):
        raise DataError("M4_WINDOW_OWNER_GATE")


CA_DER_SHA256 = "807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa"
DEFAULT_CA_PATH = Path(__file__).resolve().parent / "certs" / "supabase-root-2021-ca.crt"


def verified_ca_path() -> str:
    raw = os.environ.get("PGSSLROOTCERT", "")
    if raw == "system":
        raise DataError("M4_WINDOW_CA_REFUSED")
    path = Path(raw) if raw else DEFAULT_CA_PATH
    try:
        if not path.is_file() or path.is_symlink():
            raise DataError("M4_WINDOW_CA_REFUSED")
        resolved = path.resolve(strict=True)
        pem = resolved.read_text(encoding="ascii")
        der = ssl.PEM_cert_to_DER_cert(pem)
        if not hmac.compare_digest(sha256(der).hexdigest(), CA_DER_SHA256):
            raise DataError("M4_WINDOW_CA_REFUSED")
        not_after_raw = ssl._ssl._test_decode_cert(str(resolved))["notAfter"]
        not_after = datetime.strptime(
            not_after_raw, "%b %d %H:%M:%S %Y GMT"
        ).replace(tzinfo=UTC)
        if not_after <= datetime.now(UTC) + timedelta(hours=24):
            raise DataError("M4_WINDOW_CA_REFUSED")
    except DataError:
        raise
    except (OSError, UnicodeError, ssl.SSLError, ValueError, KeyError):
        raise DataError("M4_WINDOW_CA_REFUSED") from None
    return str(resolved)


def connect():
    port = os.environ.get("PGPORT", "")
    if port and port != "5432":
        raise DataError("M4_WINDOW_PORT_REFUSED")
    host = os.environ.get("PGHOST", "")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host):
        raise DataError("M4_WINDOW_HOST_REFUSED")
    sslrootcert = verified_ca_path()
    return psycopg.connect(
        host=host, port=5432, user=os.environ["PGUSER"],
        dbname=os.environ["PGDATABASE"], password=os.environ["PGPASSWORD"],
        sslmode="verify-full", sslrootcert=sslrootcert,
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
    resolved = reviewed_model_ids(ids, model_ids)
    model_home, model_away = resolved.get(fixture.home), resolved.get(fixture.away)
    if not model_home or not model_away or model_home == model_away:
        return ("ABSTAIN", "UNKNOWN_MODEL_CLUB_ID", home_id, away_id, *([None] * 5))
    result = private_candidate_distribution(candidate, model_home, model_away)
    result.validate()
    return ("FORECAST", None, home_id, away_id, result.home_win, result.draw,
            result.away_win, result.expected_home, result.expected_away)


def lineage_values(execution):
    if execution is None:
        return (os.environ["GITHUB_SHA"], int(os.environ["GITHUB_RUN_ID"]),
                int(os.environ["GITHUB_RUN_ATTEMPT"]))
    if not isinstance(execution, ClaimedExecution):
        raise DataError("M4_WINDOW_EXECUTION_REFUSED")
    return (execution.code_sha, execution.request_id)


def insert_with_lineage(cur, statement, params, execution):
    return cur.execute(execution_insert_sql(statement, claimed=execution is not None), params)


def store(cur, fixture, model_id, prediction, digest, observed_at, *, execution=None):
    cur.execute("select pg_advisory_xact_lock(hashtextextended(%s,0))",
                ("window:" + fixture.key,))
    previous = cur.execute(
        """select id from ff_private.ff_m4_window_forecasts
           where fixture_key=%s and model_id=%s limit 1""",
        (fixture.key, model_id),
    ).fetchone()
    # Schedule changes are metadata, not fresh outputs of a fixed model.
    if previous is not None:
        return "UNCHANGED"
    revision = 1
    predecessor = None
    row = insert_with_lineage(
        cur, """insert into ff_private.ff_m4_window_forecasts
           (round_number,home_club_key,away_club_key,window_start,window_end,
            model_id,revision,previous_entry_id,source_sha256,observed_at,@lineage_columns@,entry_kind,abstention_reason,
            home_provider_id,away_provider_id,home_win,draw,away_win,expected_home,expected_away)
           values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,@lineage_values@,%s,%s,%s,%s,%s,%s,%s,%s,%s)
           returning fixture_key,revision,entry_kind,kickoff_at,publication_allowed,
                     committed_at,window_start""",
        (fixture.round_number, fixture.home, fixture.away, fixture.window_start, fixture.window_end,
         model_id, revision, predecessor, digest, observed_at, *lineage_values(execution), *prediction), execution,
    ).fetchone()
    if (row is None or row[:5] != (fixture.key, revision, prediction[0], None, False)
            or row[5] > fixture.earliest_utc or row[6] != fixture.window_start):
        raise DataError("M4_WINDOW_READBACK")
    return "STORED"



def fetch_openfoot_day(day):
    """Bounded permitted current-season exact-day source; never query TBA."""
    key = os.getenv("OPENFOOT_API_KEY", "")
    if not key.startswith("of_live_") or not 16 <= len(key) <= 264:
        raise DataError("M4_WINDOW_EXACT_SOURCE_CREDENTIAL")
    opener = build_opener(NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    endpoint = "https://openfootapi.com/v1/matches?" + urlencode({
        "competition": COMPETITION, "season": "2026/27", "date": day,
    })
    # One request per date; later cycles handle an empty/unavailable day.
    req = Request(endpoint, headers={
        "Accept": "application/json", "Authorization": "Bearer " + key,
        "User-Agent": "FootballForecast-M4-Private-Window/1",
    }, method="GET")
    with opener.open(req, timeout=15) as response:
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise DataError("M4_WINDOW_EXACT_SOURCE_UNAVAILABLE")
        raw = response.read(MAX_BYTES_PER_DAY + 1)
    if not 2 <= len(raw) <= MAX_BYTES_PER_DAY:
        raise DataError("M4_WINDOW_EXACT_SOURCE_BOUND")
    return raw, datetime.now(UTC)


def refine_known_fixtures(conn, raw, observed_at, model_id, ids, *, execution=None):
    """Append changed, corroborated schedule metadata; no new model output."""
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("set transaction read only")
        if cur.execute(
            "select to_regclass('ff_private.ff_m4_window_schedule_revisions') is not null"
        ).fetchone() != (True,):
            return 0
        anchors = {
            row[0]: row[1:] for row in cur.execute(
                """select f.fixture_key,f.id,s.id,s.revision,s.round_number,
                          s.scheduled_kickoff_at,s.source_match_id,
                          (to_jsonb(s)->>'agreed_local_day')::date
                   from ff_private.ff_m4_window_forecasts f
                   left join lateral (
                     select * from ff_private.ff_m4_window_schedule_revisions
                     where fixture_key=f.fixture_key order by revision desc limit 1
                   ) s on true
                   where f.model_id=%s and f.revision=1""", (model_id,),
            ).fetchall()
        }
    days = pending_schedule_days(
        scheduled_displays(raw, observed_at),
        {key: (row[3], row[4]) for key, row in anchors.items()
         if row[4] is not None or row[6] is None
         or observed_at + timedelta(minutes=15) <= day_cutoff(row[6])},
        observed_at,
    )
    failed = 0
    # Four distinct UTC days maximum per scheduled cycle, no optional retries.
    for day in days:
        try:
            body, provider_at = fetch_openfoot_day(day)
            agreed = corroborate_scheduled_day(body, tuple(days[day]), ids, provider_at)
        except (DataError, OSError, ValueError):
            failed += 1
            continue
        for display in days[day]:
            match_id = agreed.get(display.key)
            if match_id is None:
                continue
            anchor, previous, revision, _, _, previous_match, _ = anchors[display.key]
            if previous_match is not None and previous_match != match_id:
                continue
            try:
                with conn.transaction(), conn.cursor() as cur:
                    row = insert_with_lineage(
                        cur, """insert into ff_private.ff_m4_window_schedule_revisions
                           (window_forecast_id,fixture_key,revision,previous_id,round_number,
                            scheduled_kickoff_at,source_match_id,matchtv_sha256,openfoot_sha256,
                            matchtv_observed_at,openfoot_observed_at,@lineage_columns@)
                           values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,@lineage_values@)
                           returning window_forecast_id,scheduled_kickoff_at,actual_kickoff_attested""",
                        (anchor, display.key, (revision or 0)+1, previous, display.round_number,
                         display.candidate_kickoff, match_id, sha256(raw).hexdigest(),
                         sha256(body).hexdigest(), observed_at, provider_at, *lineage_values(execution)), execution,
                    ).fetchone()
                    if row != (anchor, display.candidate_kickoff, False):
                        raise DataError("M4_WINDOW_EXACT_READBACK")
            except (DataError, psycopg.Error, ValueError):
                failed += 1
    return failed



def fetch_openfoot_team(home_id):
    """Reuse the already exercised free Starter current-season club route."""
    key = os.getenv("OPENFOOT_API_KEY", "")
    if not key.startswith("of_live_") or not 16 <= len(key) <= 264:
        raise DataError("M4_WINDOW_RESULT_SOURCE_CREDENTIAL")
    opener = build_opener(NoRedirect(), HTTPSHandler(context=ssl.create_default_context()))
    query = urlencode({"competition": COMPETITION, "season": "2026/27", "team": home_id})
    req = Request("https://openfootapi.com/v1/matches?" + query, headers={
        "Accept": "application/json", "Authorization": "Bearer " + key,
        "User-Agent": "FootballForecast-M4-Private-Window/1",
    }, method="GET")
    with opener.open(req, timeout=15) as response:
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise DataError("M4_WINDOW_RESULT_SOURCE_UNAVAILABLE")
        raw = response.read(MAX_BYTES_PER_DAY + 1)
    if not 2 <= len(raw) <= MAX_BYTES_PER_DAY:
        raise DataError("M4_WINDOW_RESULT_SOURCE_BOUND")
    return raw, datetime.now(UTC)



def refine_calendar_dates(conn, raw, observed_at, model_id, candidate, ids, *, execution=None):
    """Corroborate only material changed dates or otherwise uncovered next-round matches."""
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("set transaction read only")
        if cur.execute(
            """select exists(select 1 from information_schema.columns
               where table_schema='ff_private'
                 and table_name='ff_m4_window_schedule_revisions'
                 and column_name='agreed_local_day')"""
        ).fetchone() != (True,):
            return 0
        anchors = {}
        tracked = {}
        for row in cur.execute(
            """select f.fixture_key,f.id,f.round_number,f.home_club_key,f.away_club_key,
                      f.window_start,f.window_end,s.id,s.revision,s.round_number,
                      coalesce(s.agreed_local_day,
                        (s.scheduled_kickoff_at at time zone 'Europe/Moscow')::date),
                      s.scheduled_kickoff_at,s.source_match_id
               from ff_private.ff_m4_window_forecasts f
               left join lateral (
                 select * from ff_private.ff_m4_window_schedule_revisions
                 where fixture_key=f.fixture_key order by revision desc limit 1
               ) s on true
               where f.model_id=%s and f.revision=1""", (model_id,),
        ).fetchall():
            key, anchor, number, home, away, start, end, prev, revision, sr, day, at, mid = row
            tracked[key] = CalendarAnchor(WindowFixture(number, home, away, start, end),
                                          sr, day, at)
            anchors[key] = (anchor, prev, revision, mid)
    pending = pending_calendar_dates(scheduled_displays(raw, observed_at), tracked, observed_at)
    failed = 0
    pages = {}
    # At most four additional home-club pages; no retry or holdout route.
    for display in pending:
        home_id, away_id = ids.get(display.home), ids.get(display.away)
        if not home_id or not away_id:
            continue
        if home_id not in pages:
            if len(pages) >= 4:
                continue
            try:
                pages[home_id] = fetch_openfoot_team(home_id)
            except (DataError, OSError, ValueError):
                pages[home_id] = None
                failed += 1
        if pages[home_id] is None:
            continue
        body, provider_at = pages[home_id]
        anchor, previous, revision, previous_match = anchors.get(
            display.key, (None, None, None, None),
        )
        try:
            agreement = corroborate_calendar_day(
                body, display, home_id, away_id, provider_at, previous_match,
            )
            if agreement is None:
                continue
            with conn.transaction(), conn.cursor() as cur:
                if anchor is None:
                    # An uncovered match is admitted only after two-source
                    # agreement and before midnight of the agreed day.
                    fixture = WindowFixture(display.round_number, display.home, display.away,
                                            agreement.scheduled_day, agreement.scheduled_day)
                    prediction = decision(candidate, ids, fixture)
                    if store(cur, fixture, model_id, prediction, sha256(raw).hexdigest(),
                             observed_at, execution=execution) != "STORED":
                        continue
                    anchor, = cur.execute(
                        """select id from ff_private.ff_m4_window_forecasts
                           where fixture_key=%s and model_id=%s and revision=1""",
                        (display.key, model_id),
                    ).fetchone()
                row = insert_with_lineage(
                    cur, """insert into ff_private.ff_m4_window_schedule_revisions
                       (window_forecast_id,fixture_key,revision,previous_id,round_number,
                        agreed_local_day,scheduled_kickoff_at,source_match_id,
                        matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
                        @lineage_columns@)
                       values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,@lineage_values@)
                       returning window_forecast_id,agreed_local_day,
                                 scheduled_kickoff_at,actual_kickoff_attested""",
                    (anchor, display.key, (revision or 0)+1, previous, display.round_number,
                     agreement.scheduled_day, agreement.scheduled_kickoff, agreement.match_id,
                     sha256(raw).hexdigest(), sha256(body).hexdigest(), observed_at, provider_at,
                     *lineage_values(execution)), execution,
                ).fetchone()
                if row != (anchor, agreement.scheduled_day, agreement.scheduled_kickoff, False):
                    raise DataError("M4_WINDOW_DATE_READBACK")
        except (DataError, psycopg.Error, ValueError):
            failed += 1
    return failed


def capture_cold_start(conn, raw, observed_at, model_id, candidate, ids, *, execution=None):
    """Separate prospective research only; reuse the current source fetch."""
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("set transaction read only")
        if cur.execute(
            "select to_regclass('ff_private.ff_m4_cold_start_forecasts') is not null "
            "and to_regclass('ff_private.ff_m4_cold_start_result_revisions') is not null"
        ).fetchone() != (True,):
            return 0
        originals = {
            row[0]: row[1:] for row in cur.execute(
                """select f.fixture_key,f.id,f.round_number,f.window_start,f.window_end,
                          f.home_provider_id,f.away_provider_id,f.abstention_reason
                   from ff_private.ff_m4_window_forecasts f
                   where f.model_id=%s and f.revision=1 and f.entry_kind='ABSTAIN'
                     and f.abstention_reason='UNKNOWN_MODEL_CLUB_ID'
                     and not exists(select 1 from ff_private.ff_m4_cold_start_forecasts c
                                    where c.original_id=f.id)
                     and not exists(select 1 from ff_private.ff_m4_window_forecasts p
                                    where p.fixture_key=f.fixture_key and p.model_id=f.model_id
                                      and p.revision<>1)
                     and not exists(select 1 from ff_private.ff_m4_window_result_revisions o
                                    where o.fixture_key=f.fixture_key)
                     and not exists(select 1 from ff_private.ff_m4_window_schedule_revisions s
                                    where s.fixture_key=f.fixture_key and
                                      (s.round_number<>f.round_number or
                                       coalesce(s.agreed_local_day,(s.scheduled_kickoff_at
                                         at time zone 'Europe/Moscow')::date)
                                         not between f.window_start and f.window_end))""",
                (model_id,),
            ).fetchall()
        }
    failed = 0
    digest = sha256(raw).hexdigest()
    for display in scheduled_displays(raw, observed_at):
        original = originals.get(display.key)
        if original is None:
            continue
        fixture = planned_window(display)
        anchor, number, start, end, home_id, away_id, reason = original
        if ((number, start, end) != (fixture.round_number, fixture.window_start, fixture.window_end)
                or not start <= display.local_day <= end
                or observed_at + timedelta(minutes=15) > fixture.earliest_utc):
            continue
        try:
            pair = prospective_pair(
                candidate, ids, fixture.home, fixture.away,
                original_provider_ids=(home_id, away_id), original_reason=reason,
            )
            if pair is None:
                continue
            h, a = pair.model_keys
            c, l = pair.challenger, pair.league
            with conn.transaction(), conn.cursor() as cur:
                row = insert_with_lineage(
                    cur, """insert into ff_private.ff_m4_cold_start_forecasts (
                         original_id,fixture_key,round_number,window_start,window_end,displayed_day,
                         model_sha256,home_model_key,away_model_key,home_unseen,away_unseen,
                         home_win,draw,away_win,league_home_win,league_draw,league_away_win,
                         source_sha256,observed_at,@lineage_columns@)
                       values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                               %s,%s,%s,%s,%s,%s,%s,%s,@lineage_values@)
                       returning original_id,fixture_key,committed_at,publication_allowed""",
                    (anchor, fixture.key, number, start, end, display.local_day,
                     candidate.artifact_sha256, h, a, h in pair.unseen_ids, a in pair.unseen_ids,
                     c.home_win, c.draw, c.away_win, l.home_win, l.draw, l.away_win,
                     digest, observed_at, *lineage_values(execution)), execution,
                ).fetchone()
                if (row is None or row[:2] != (anchor, fixture.key) or row[3] is not False
                        or row[2] + timedelta(minutes=15) > fixture.earliest_utc):
                    raise DataError("M4_COLD_START_READBACK")
        except (DataError, psycopg.Error, ValueError):
            failed += 1
    return failed


def evaluate_window_results(conn, raw, observed_at, model_id, *, execution=None):
    """Evaluate independently, retaining result corrections as immutable revisions."""
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("set transaction read only")
        if cur.execute(
            "select to_regclass('ff_private.ff_m4_window_result_revisions') is not null"
        ).fetchone() != (True,):
            return 0
        anchors = {
            row[0]: row[1:] for row in cur.execute(
                """select f.fixture_key,f.id,f.home_provider_id,f.away_provider_id,
                          f.committed_at,coalesce(s.source_match_id,a.source_match_id),
                          p.id,p.revision,p.result_day,p.state,p.reason,p.source_match_id,
                          p.reported_kickoff_at,p.home_goals,p.away_goals
                   from ff_private.ff_m4_window_forecasts f
                   left join lateral (
                     select source_match_id from ff_private.ff_m4_window_schedule_revisions
                     where fixture_key=f.fixture_key order by revision desc limit 1
                   ) s on true
                   left join lateral (
                     select source_match_id from ff_private.ff_m4_window_result_revisions
                     where fixture_key=f.fixture_key and source_match_id is not null
                     order by revision desc limit 1
                   ) a on true
                   left join lateral (
                     select * from ff_private.ff_m4_window_result_revisions
                     where fixture_key=f.fixture_key order by revision desc limit 1
                   ) p on true
                   where f.model_id=%s and f.revision=1 and f.entry_kind='FORECAST'""",
                (model_id,),
            ).fetchall()
        }
        cold_keys = set()
        if cur.execute(
            "select to_regclass('ff_private.ff_m4_cold_start_forecasts') is not null "
            "and to_regclass('ff_private.ff_m4_cold_start_result_revisions') is not null"
        ).fetchone() == (True,):
            cold = {
                row[0]: row[1:] for row in cur.execute(
                    """select c.fixture_key,c.id,f.home_provider_id,f.away_provider_id,
                              c.committed_at,coalesce(s.source_match_id,a.source_match_id),
                              p.id,p.revision,p.result_day,p.state,p.reason,p.source_match_id,
                              p.reported_kickoff_at,p.home_goals,p.away_goals
                       from ff_private.ff_m4_cold_start_forecasts c
                       join ff_private.ff_m4_window_forecasts f on f.id=c.original_id
                       left join lateral (
                         select source_match_id from ff_private.ff_m4_window_schedule_revisions
                         where fixture_key=c.fixture_key order by revision desc limit 1
                       ) s on true
                       left join lateral (
                         select source_match_id from ff_private.ff_m4_cold_start_result_revisions
                         where fixture_key=c.fixture_key and source_match_id is not null
                         order by revision desc limit 1
                       ) a on true
                       left join lateral (
                         select * from ff_private.ff_m4_cold_start_result_revisions
                         where cold_start_id=c.id order by revision desc limit 1
                       ) p on true
                       where f.model_id=%s""",
                    (model_id,),
                ).fetchall()
            }
            if anchors.keys() & cold.keys():
                raise DataError("M4_COLD_START_RESULT_OVERLAP")
            cold_keys = set(cold)
            anchors.update(cold)
    displays = calendar_results(raw, observed_at)
    # A formerly scored match that is explicitly displayed again as scheduled
    # is unresolved, not silently retained as a played result.
    for display in scheduled_displays(raw, observed_at):
        prior = anchors.get(display.key)
        if prior is not None and prior[8] == "AGREED" and display.key not in displays:
            displays[display.key] = CalendarResult(
                display.home, display.away, display.local_day, (0, 0), True,
            )
    # Preserve the champion correction budget; research uses only spare slots.
    pending = due_result_keys(
        displays, {key: row[8] for key, row in anchors.items() if key not in cold_keys},
        observed_at,
    )
    pending += due_result_keys(
        displays, {key: anchors[key][8] for key in cold_keys}, observed_at,
    )[:16-len(pending)]
    failed = 0
    pages = {}
    for key in pending:
        display = displays[key]
        anchor, home_id, away_id, issued, match_id, previous, revision, *prior = anchors[key]
        provider_digest = None
        provider_at = None
        try:
            if display.ambiguous:
                result = ResultAgreement("UNRESOLVED", "CALENDAR_AMBIGUITY")
            else:
                if home_id not in pages:
                    pages[home_id] = fetch_openfoot_team(home_id)
                provider_raw, provider_at = pages[home_id]
                provider_digest = sha256(provider_raw).hexdigest()
                result = compare_result(provider_raw, display, home_id, away_id,
                                        issued, observed_at, provider_at, match_id)
            goals = result.goals or (None, None)
            state = (display.local_day, result.state, result.reason, result.source_match_id,
                     result.reported_kickoff, *goals)
            if tuple(prior) == state:
                continue
            with conn.transaction(), conn.cursor() as cur:
                statement = (
                    """insert into ff_private.ff_m4_cold_start_result_revisions
                       (cold_start_id,fixture_key,revision,previous_id,result_day,state,reason,
                        source_match_id,reported_kickoff_at,home_goals,away_goals,matchtv_sha256,
                        openfoot_sha256,matchtv_observed_at,openfoot_observed_at,@lineage_columns@)
                       values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,@lineage_values@)
                       returning cold_start_id,state,actual_kickoff_attested,played_final_attested""" if key in cold_keys else
                    """insert into ff_private.ff_m4_window_result_revisions
                       (window_forecast_id,fixture_key,revision,previous_id,result_day,state,reason,
                        source_match_id,reported_kickoff_at,home_goals,away_goals,matchtv_sha256,
                        openfoot_sha256,matchtv_observed_at,openfoot_observed_at,@lineage_columns@)
                       values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,@lineage_values@)
                       returning window_forecast_id,state,actual_kickoff_attested,played_final_attested"""
                )
                row = insert_with_lineage(
                    cur, statement,
                    (anchor, key, (revision or 0)+1, previous, *state, sha256(raw).hexdigest(),
                     provider_digest, observed_at, provider_at, *lineage_values(execution)), execution,
                ).fetchone()
                if row != (anchor, result.state, False, False):
                    raise DataError("M4_WINDOW_RESULT_READBACK")
        except (DataError, OSError, psycopg.Error, ValueError):
            failed += 1
    return failed


def record_round_refreshes(conn, raw, observed_at, model_id, candidate, ids, *, extra_check=False, execution=None):
    """Recheck the nearest round using the existing source and frozen candidate."""
    period_start = refresh_period_start(
        observed_at, spring_result_seen=bool(calendar_results(raw, observed_at)),
        extra_check=extra_check,
    )
    displays = nearest_round_displays(scheduled_displays(raw, observed_at), observed_at)
    if not displays:
        return 0
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("set transaction read only")
        if cur.execute(
            "select to_regclass('ff_private.ff_m4_round_refresh_checks') is not null"
        ).fetchone() != (True,):
            return 0
        originals = {
            row[0]: row[1:] for row in cur.execute(
                """select f.fixture_key,f.id,f.round_number,f.window_start,f.window_end,
                          s.id,s.round_number,coalesce(s.agreed_local_day,
                            (s.scheduled_kickoff_at at time zone 'Europe/Moscow')::date),
                          s.scheduled_kickoff_at,
                          f.entry_kind,f.abstention_reason,f.home_provider_id,f.away_provider_id,
                          f.home_win,f.draw,f.away_win,f.expected_home,f.expected_away
                   from ff_private.ff_m4_window_forecasts f
                   left join lateral (
                     select * from ff_private.ff_m4_window_schedule_revisions
                     where fixture_key=f.fixture_key and window_forecast_id=f.id
                     order by revision desc limit 1
                   ) s on true
                   where f.model_id=%s and f.revision=1
                     and not exists(select 1 from ff_private.ff_m4_round_refresh_checks c
                         where c.original_id=f.id and c.check_day >= %s)
                     and not exists(select 1 from ff_private.ff_m4_window_forecasts p
                         where p.fixture_key=f.fixture_key and p.model_id=f.model_id
                           and p.revision<>1)
                     and not exists(select 1 from ff_private.ff_m4_window_result_revisions o
                         where o.fixture_key=f.fixture_key)
                     and not exists(select 1 from ff_private.ff_m4_cold_start_result_revisions o
                         where o.fixture_key=f.fixture_key)""",
                (model_id, period_start),
            ).fetchall()
        }
    failed = 0
    digest = sha256(raw).hexdigest()
    for display in displays:
        original = originals.get(display.key)
        if original is None:
            continue
        anchor = RefreshAnchor(*original[:8])
        cutoff = refresh_cutoff(display, anchor, observed_at)
        if cutoff is None:
            continue
        try:
            status = baseline_refresh_status(tuple(original[8:]), decision(candidate, ids, display))
            with conn.transaction(), conn.cursor() as cur:
                row = insert_with_lineage(
                    cur, """insert into ff_private.ff_m4_round_refresh_checks (
                         original_id,fixture_key,round_number,schedule_id,displayed_day,
                         candidate_kickoff_at,model_sha256,status,source_sha256,observed_at,
                         @lineage_columns@)
                       values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,@lineage_values@)
                       on conflict(original_id,check_day) do nothing
                       returning original_id,fixture_key,status,checked_at,publication_allowed""",
                    (anchor.original_id, display.key, display.round_number, anchor.schedule_id,
                     display.local_day, display.candidate_kickoff, candidate.artifact_sha256,
                     status, digest, observed_at, *lineage_values(execution)), execution,
                ).fetchone()
                if row is not None and (row[:3] != (anchor.original_id, display.key, status)
                        or row[3]+timedelta(minutes=15)>cutoff or row[4] is not False):
                    raise DataError("M4_ROUND_REFRESH_READBACK")
        except (DataError, psycopg.Error, ValueError):
            failed += 1
    return failed


def store_rpl_rest_context(conn, *, refresh_id, catalog_id, context, ids, corrections, home, away,
                          execution=None):
    """Persist only independently admitted calendar context, never a new forecast."""
    fingerprint = sha256(json.dumps({
        "method": "m4-rpl-calendar-separation-v1",
        "catalog": str(catalog_id), "target": [home, away], "ids": sorted(ids.items()),
        "corrections": sorted(
            [[s.home, s.away, s.day.isoformat(), s.state, s.home_goals, s.away_goals,
              s.committed_at.isoformat()] for s in corrections],
            key=lambda row: json.dumps(row, separators=(",", ":")),
        ),
    }, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    previous = tuple(g.previous_match_day if g is not None else None
                     for g in (context.home, context.away))
    with conn.transaction(), conn.cursor() as cur:
        params = (refresh_id, catalog_id, context.input_cut_at, fingerprint,
                  context.window_start, context.window_end, *previous)
        if execution is not None:
            if not isinstance(execution, ClaimedExecution):
                raise DataError("M4_WINDOW_EXECUTION_REFUSED")
            params = (*params, execution.request_id)
        row = cur.execute(execution_claim_sql(
            """insert into ff_private.ff_m4_rpl_rest_context (
                 refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end,
                 home_previous_day,away_previous_day@execution_claim_column@)
               values (%s,%s,%s,%s,%s,%s,%s,%s@execution_claim_value@)
               returning refresh_id,catalog_id,source_cut_at,window_start,window_end,
                         home_previous_day,away_previous_day,committed_at,publication_allowed""",
            claimed=execution is not None), params,
        ).fetchone()
        expected = (refresh_id, catalog_id, context.input_cut_at,
                    context.window_start, context.window_end, *previous)
        if (row is None or row[:7] != expected or row[7] < context.input_cut_at
                or row[7]+timedelta(minutes=15)>day_cutoff(context.window_start)
                or row[8] is not False):
            raise DataError("M4_RPL_REST_CONTEXT_READBACK")


def capture_current_form(conn, model_id, candidate, ids, *, execution=None):
    """Reuse the actual same-run D1 checks and latest immutable current facts."""
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("set transaction read only")
        if cur.execute(
            "select to_regclass('ff_private.ff_m4_current_form_forecasts') is not null"
        ).fetchone() != (True,):
            return 0
        rest_installed = cur.execute(
            "select to_regclass('ff_private.ff_m4_rpl_rest_context') is not null"
        ).fetchone() == (True,)
        source_cut = cur.execute("select clock_timestamp()").fetchone()[0].astimezone(UTC)
        catalog = cur.execute(
            """select id,observed_at,committed_at,agreed_finished,agreed_scheduled,facts
               from ff_private.ff_current_rpl_catalog_observations
               where season='2026/27' and not (publication_allowed or holdout_2025_26_read)
                 and committed_at<=%s
               order by observed_at desc,committed_at desc,
                        github_run_id desc,github_run_attempt desc
               limit 1""", (source_cut,),
        ).fetchone()
        if catalog is None:
            return 0
        if execution is None:
            refresh_ids = cur.execute(
                """select id from ff_private.ff_m4_round_refresh_checks
                   where code_sha=%s and github_run_id=%s and github_run_attempt=%s""",
                lineage_values(execution),
            ).fetchall()
        else:
            refresh_ids = cur.execute(
                """select id from ff_private.ff_m4_round_refresh_checks
                   where code_sha=%s and vercel_execution_id=%s""",
                lineage_values(execution),
            ).fetchall()
        if not refresh_ids:
            return 0
        originals = cur.execute(
            """select r.id,f.id,f.fixture_key,f.home_club_key,f.away_club_key,
                      f.home_provider_id,f.away_provider_id,r.round_number,r.displayed_day,
                      f.window_start,r.schedule_id,
                      exists(select 1 from ff_private.ff_m4_current_form_forecasts c
                             where c.refresh_id=r.id) as form_captured,
                      p.id,p.revision,p.home_win,p.draw,p.away_win,p.expected_home,p.expected_away
               from ff_private.ff_m4_round_refresh_checks r
               join ff_private.ff_m4_window_forecasts f on f.id=r.original_id
               left join lateral (
                 select * from ff_private.ff_m4_current_form_forecasts
                 where original_id=f.id order by revision desc limit 1
               ) p on true
               where f.model_id=%s and f.season='2026/27' and f.revision=1
                 and f.entry_kind='FORECAST' and r.status='UNCHANGED_FORECAST'
                 and r.id=any(%s::uuid[]) and r.checked_at<=%s""",
            (model_id, [row[0] for row in refresh_ids], source_cut),
        ).fetchall()
        if not originals:
            return 0
        rest_captured = set()
        if rest_installed:
            rest_captured = {row[0] for row in cur.execute(
                """select refresh_id from ff_private.ff_m4_rpl_rest_context
                   where refresh_id=any(%s)""", ([row[0] for row in originals],),
            ).fetchall()}
        # Both result ledgers are current-window-only; no R15 or holdout query.
        corrections = tuple(ResultEvidence(
            h, a, day, state, hg, ag, committed.astimezone(UTC),
        ) for h, a, day, state, hg, ag, committed in cur.execute(
            """select h,a,result_day,state,hg,ag,committed_at from (
                 select distinct on (s.fixture_key)
                   f.home_club_key h,f.away_club_key a,s.result_day as result_day,s.state,
                   s.home_goals hg,s.away_goals ag,s.committed_at
                 from ff_private.ff_m4_window_result_revisions s
                 join ff_private.ff_m4_window_forecasts f on f.id=s.window_forecast_id
                 where f.season='2026/27' and f.revision=1 and s.committed_at<=%s
                   and not(s.publication_allowed or s.holdout_2025_26_read)
                 order by s.fixture_key,s.revision desc
               ) champion
               union all
               select h,a,result_day,state,hg,ag,committed_at from (
                 select distinct on (s.fixture_key)
                   f.home_club_key h,f.away_club_key a,s.result_day as result_day,s.state,
                   s.home_goals hg,s.away_goals ag,s.committed_at
                 from ff_private.ff_m4_cold_start_result_revisions s
                 join ff_private.ff_m4_cold_start_forecasts c on c.id=s.cold_start_id
                 join ff_private.ff_m4_window_forecasts f on f.id=c.original_id
                 where f.season='2026/27' and f.revision=1 and s.committed_at<=%s
                   and not(s.publication_allowed or s.holdout_2025_26_read)
                 order by s.fixture_key,s.revision desc
               ) cold""", (source_cut, source_cut),
        ).fetchall())
    catalog_id, observed, committed, finished, scheduled, facts = catalog
    failed = 0
    failure_stages = set()
    for original in originals:
        (refresh_id, original_id, key, home, away, home_id, away_id, number, displayed_day,
         window_start, schedule_id, form_captured, previous_id, revision, *previous_values) = original
        rest_pending = rest_installed and refresh_id not in rest_captured
        if form_captured and not rest_pending:
            continue
        if ids.get(home) != home_id or ids.get(away) != away_id:
            continue
        cutoff = day_cutoff(displayed_day if schedule_id is not None else window_start)
        if source_cut + timedelta(minutes=15) > cutoff:
            continue
        admission = dict(
            observed_at=observed.astimezone(UTC), committed_at=committed.astimezone(UTC),
            as_of=source_cut, facts=facts, agreed_finished=finished,
            agreed_scheduled=scheduled, ids=ids, home=home, away=away,
            target_round=number, target_day=displayed_day, corrections=corrections,
        )
        if rest_pending:
            try:
                context = admit_rpl_rest_context(**admission)
            except (DataError, ValueError):
                context = None
            if (context is not None
                    and source_cut+timedelta(minutes=15)<=day_cutoff(context.window_start)):
                try:
                    store_rpl_rest_context(
                        conn, refresh_id=refresh_id, catalog_id=catalog_id, context=context,
                        ids=ids, corrections=corrections, home=home, away=away,
                        execution=execution,
                    )
                except (DataError, psycopg.Error, ValueError):
                    failed += 1
                    failure_stages.add("M4_D3A_WRITE_FAILURE")
        if form_captured:
            continue
        try:
            form = admit_current_form(**admission)
        except (DataError, ValueError):
            # Missing/contradicted source evidence is a refusal, not zero form.
            continue
        try:
            result = current_form_distribution(
                candidate, ids, home, away, form, issued_at=source_cut, cutoff=cutoff,
            )
            result.validate()
            values = (result.home_win, result.draw, result.away_win,
                      result.expected_home, result.expected_away)
            if previous_id is not None and all(
                abs(old-new)<=1e-12 for old, new in zip(previous_values, values, strict=True)
            ):
                continue
            fingerprint = sha256(json.dumps({
                "method": METHOD, "model": candidate.artifact_sha256,
                "target": [home, away], "ids": sorted(ids.items()),
                "scores": [[s.season, s.day.isoformat(), s.home, s.away,
                            s.home_goals, s.away_goals, s.state] for s in form.scores],
            }, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        except (DataError, ValueError):
            failed += 1
            failure_stages.add("M4_D2_COMPUTATION_FAILURE")
            continue
        try:
            # Supabase can set extra_float_digits=0, which rounds text float8
            # output. Preserve exact stored probabilities in the readback
            # without changing DB settings or relaxing the equality check.
            with conn.transaction(), conn.cursor(binary=True) as cur:
                params = (original_id, refresh_id, catalog_id, key, (revision or 0)+1,
                          previous_id, candidate.artifact_sha256, source_cut, fingerprint, *values)
                if execution is not None:
                    if not isinstance(execution, ClaimedExecution):
                        raise DataError("M4_WINDOW_EXECUTION_REFUSED")
                    params = (*params, execution.request_id)
                row = cur.execute(execution_claim_sql(
                    """insert into ff_private.ff_m4_current_form_forecasts (
                         original_id,refresh_id,catalog_id,fixture_key,revision,previous_id,
                         model_sha256,source_cut_at,input_sha256,home_win,draw,away_win,
                         expected_home,expected_away@execution_claim_column@)
                       values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s@execution_claim_value@)
                       returning original_id,refresh_id,catalog_id,revision,committed_at,
                         publication_allowed,home_win,draw,away_win,expected_home,expected_away""",
                    claimed=execution is not None), params,
                ).fetchone()
                expected = (original_id, refresh_id, catalog_id, (revision or 0)+1)
                if (row is None or row[:4] != expected
                        or row[4] < source_cut or row[4]+timedelta(minutes=15)>cutoff
                        or row[5] is not False or row[6:] != values):
                    raise DataError("M4_CURRENT_FORM_READBACK")
        except (DataError, psycopg.Error, ValueError):
            failed += 1
            failure_stages.add("M4_D2_WRITE_FAILURE")
    # Static stage markers only; no fixture statuses, counts or exception text.
    for stage in sorted(failure_stages):
        print(stage)
    return failed


def run_cycle(conn, *, extra_check, execution=None):
    """Run one admitted cycle on the caller's dedicated database session.

    No request authentication here: the entrypoint must authorize the caller.
    Writes use either real GitHub provenance or a committed Vercel execution claim.
    """
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("set transaction read only")
        if cur.execute(
            "select to_regclass('ff_private.ff_m4_window_forecasts') is not null"
        ).fetchone() != (True,):
            return "M4_WINDOW_NOT_INSTALLED"
        model_id, candidate, ids = private_model_and_ids(cur)
    raw, observed_at = fetch_calendar()
    fixtures = discover_window_fixtures(raw, observed_at)
    digest = sha256(raw).hexdigest()
    failed = 0
    # A match-level failure rolls back only that match, not its peers.
    for fixture in fixtures:
        try:
            prediction = decision(candidate, ids, fixture)
            with conn.transaction(), conn.cursor() as cur:
                store(cur, fixture, model_id, prediction, digest, observed_at, execution=execution)
        except (DataError, psycopg.Error, ValueError):
            failed += 1
    failed += refine_calendar_dates(conn, raw, observed_at, model_id, candidate, ids, execution=execution)
    failed += refine_known_fixtures(conn, raw, observed_at, model_id, ids, execution=execution)
    failed += capture_cold_start(conn, raw, observed_at, model_id, candidate, ids, execution=execution)
    failed += record_round_refreshes(
        conn, raw, observed_at, model_id, candidate, ids,
        extra_check=extra_check, execution=execution,
    )
    failed += capture_current_form(conn, model_id, candidate, ids, execution=execution)
    failed += evaluate_window_results(conn, raw, observed_at, model_id, execution=execution)
    if failed:
        return "M4_WINDOW_PARTIAL_FAILURE"
    return "M4_WINDOW_CYCLE_COMPLETED_PRIVATE"


def execute_serialized_cycle(conn, *, extra_check=False, dispatch=None, identity=None):
    """Serialize all execution transports before any source fetch or write.

    Requires a dedicated PostgreSQL session (not transaction-mode pooling).
    Session locks span per-fixture commits and are released on disconnect.
    """
    if (dispatch is None) != (identity is None) or (dispatch is not None and extra_check):
        raise DataError("M4_WINDOW_EXECUTION_REFUSED")
    key = "ff:m4:window-cycle:executor:v1"
    acquired = conn.execute(
        "select pg_try_advisory_lock(hashtextextended(%s,0))", (key,),
    ).fetchone()
    if acquired != (True,):
        return "M4_WINDOW_BUSY"
    try:
        if dispatch is None:
            return run_cycle(conn, extra_check=extra_check)
        execution = claim_once(conn, dispatch, identity)
        if execution is None:
            return "M4_WINDOW_REPLAY_REFUSED"
        return run_cycle(conn, extra_check=dispatch.extra_check, execution=execution)
    finally:
        released = conn.execute(
            "select pg_advisory_unlock(hashtextextended(%s,0))", (key,),
        ).fetchone()
        if released != (True,):
            raise DataError("M4_WINDOW_LOCK_RELEASE")


def main():
    gate()
    with connect() as conn:
        result = execute_serialized_cycle(
            conn, extra_check=os.getenv("M4_EXTRA_REFRESH") == "true",
        )
    # Do not publish match-level statuses, counts, or private details.
    print(result)
    if result not in {"M4_WINDOW_CYCLE_COMPLETED_PRIVATE", "M4_WINDOW_NOT_INSTALLED"}:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Never serialize provider/DB errors or model values in public Actions.
        print("M4_WINDOW_CYCLE_REFUSED", file=sys.stderr)
        sys.exit(1)


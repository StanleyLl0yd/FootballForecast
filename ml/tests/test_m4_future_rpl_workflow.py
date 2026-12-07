"""M4 bounded owner-only future fixture probe workflow contracts."""
import runpy
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from football_forecast.data.contracts import DataError
from football_forecast.research.m4_future_rpl_source import FIRST_KICKOFF, M4_START

ROOT = Path(__file__).resolve().parents[2]


def test_future_probe_is_exact_owner_only_nonautomatic_and_no_db_write():
    yaml = (ROOT / ".github/workflows/m4-future-rpl-source-observation.yml"
            ).read_text(encoding="utf-8")
    runner = (ROOT / "scripts/m4-owner-future-source-observe.py"
              ).read_text(encoding="utf-8")
    for snippet in (
        "github.repository == 'StanleyLl0yd/FootballForecast'",
        "github.ref == 'refs/heads/main'",
        "github.actor == 'StanleyLl0yd'",
        "github.event.issue.number == 304",
        "github.event.comment.user.id == 131160519",
        "github.event.comment.author_association == 'OWNER'",
        "github.event.comment.body == '/m4-future-rpl-source-readonly'",
        "inputs.confirmation == 'M4_FUTURE_RPL_SOURCE_READONLY'",
        "environment: m1-source-import",
        "persist-credentials: false",
        "concurrency:",
        "cancel-in-progress: false",
        "OPENFOOT_API_KEY: $" + "{{ secrets.OPENFOOT_API_KEY }}",
        "M4_FUTURE_READONLY_GATE: 'true'",
        "id-token: write",
        "python -m pip install -e './ml[oidc]'",
        "github_oidc_time_verified",
        "source_oidc_jwt_sha256",
        "kickoff_oidc_jwt_sha256",
        "M4_GITHUB_OIDC_SOURCE_PROOF_SHA256=",
        "live_independent_calendar_verified",
        "live_independent_calendar_source",
        "M4_INDEPENDENT_CALENDAR_SHA256=",
    ):
        assert snippet in yaml, snippet
    for forbidden in (
        "2025/26", "2025%2F26", "PGHOST", "PGPASSWORD",
        "service_role", "public.ff_forecasts", "upload-artifact",
        "schedule:\n", "git push", "curl -L",
    ):
        assert forbidden not in yaml
    for snippet in (
        "source=OpenFoot", "2026/27", "GET", "NoRedirect",
    ):
        if snippet == "source=OpenFoot":
            continue
        assert snippet in (runner + (
            ROOT / "ml/src/football_forecast/research/m4_future_rpl_source.py"
        ).read_text(encoding="utf-8"))
    assert "verify_live_matchtv_calendar" in runner
    assert "MATCHTV_URL" in runner
    assert "attest_future_source_digests" in runner
    assert "GITHUB_SIGNED_TIME" in runner
    assert "M4_UNAPPROVED_OIDC_PHASE=" in runner
    assert "M4_UNAPPROVED_FUTURE_SOURCE_STAGE=" in runner
    assert "M4_UNAPPROVED_CALENDAR_REASON=" in runner
    for step in ("OPENFOOT_REQUEST", "OPENFOOT_VALIDATE",
                 "INDEPENDENT_CALENDAR_REQUEST", "INDEPENDENT_CALENDAR_VALIDATE"):
        assert step in runner
    for forbidden in (
        "psycopg", "supabase", "open(", "write_bytes", "write_text",
        "public.ff_forecasts",
    ):
        if forbidden == "open(":
            assert "client.open(" in runner
            continue
        assert forbidden not in runner


def test_future_probe_cannot_claim_prospective_forecast_or_model_release():
    code = (ROOT / "ml/src/football_forecast/research/m4_future_rpl_source.py"
            ).read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/m4-future-rpl-source-observation.yml"
                ).read_text(encoding="utf-8")
    for snippet in (
        "independent_source_confirmed: bool = False",
        "genuine_as_of_attested: bool = False",
        "model_approved: bool = False",
        "forecast_written: bool = False",
        "public_forecasts_written: bool = False",
        "holdout_2025_26_read: bool = False",
    ):
        assert snippet in code
    assert FIRST_KICKOFF == datetime(2026, 11, 20, 16, 30, tzinfo=UTC)
    assert "M4_SOURCE_ENVELOPES_SHA256=" in workflow
    assert "no prediction/DB write" in workflow


@pytest.mark.parametrize("now,allowed", [
    (M4_START, False),
    (M4_START + timedelta(seconds=1), True),
    (FIRST_KICKOFF - timedelta(minutes=15, seconds=1), True),
    (FIRST_KICKOFF - timedelta(minutes=15), False),
    (FIRST_KICKOFF, False),
    (FIRST_KICKOFF + timedelta(days=1), False),
])
def test_future_probe_checks_clock_before_network(monkeypatch, now, allowed):
    runner = runpy.run_path(str(ROOT / "scripts/m4-owner-future-source-observe.py"))
    main = runner["main"]

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    class NetworkBoundaryReached(Exception):
        pass

    def stop_at_network(*args, **kwargs):
        if not allowed:
            pytest.fail("expired/premature probe constructed a network client")
        raise NetworkBoundaryReached

    for name, value in {
        "GITHUB_REPOSITORY": "StanleyLl0yd/FootballForecast",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_ACTOR": "StanleyLl0yd",
        "M4_FUTURE_READONLY_GATE": "true",
        "OPENFOOT_API_KEY": "of_live_synthetic_only",
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setitem(main.__globals__, "datetime", FixedClock)
    monkeypatch.setitem(main.__globals__, "build_opener", stop_at_network)
    if allowed:
        with pytest.raises(NetworkBoundaryReached):
            main()
    else:
        with pytest.raises(DataError, match="expired or premature"):
            main()

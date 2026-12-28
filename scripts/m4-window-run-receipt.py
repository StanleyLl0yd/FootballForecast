#!/usr/bin/env python3
"""Protected read-only aggregate run receipt for one M4 window GitHub run."""
import hmac
import json
import os
import re
import ssl
import sys
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path

import psycopg

CA_DER_SHA256 = "807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa"


def _inputs():
    run_id = os.environ.get("M4_RECEIPT_RUN_ID", "")
    run_attempt = os.environ.get("M4_RECEIPT_RUN_ATTEMPT", "")
    code_sha = os.environ.get("M4_RECEIPT_CODE_SHA", "")
    if (
        not re.fullmatch(r"[1-9][0-9]{0,17}", run_id)
        or not re.fullmatch(r"[1-9][0-9]{0,17}", run_attempt)
        or not re.fullmatch(r"[a-f0-9]{40}", code_sha)
    ):
        return None
    for key in ("PGHOST", "PGUSER", "PGDATABASE", "PGPASSWORD", "PGSSLROOTCERT"):
        if not os.environ.get(key):
            return None
    if os.environ.get("PGSSLROOTCERT") == "system":
        return None
    return int(run_id), int(run_attempt), code_sha


def _verified_ca_path():
    raw = os.environ.get("PGSSLROOTCERT", "")
    if not raw or raw == "system":
        return None
    path = Path(raw)
    try:
        if path.is_symlink() or not path.is_file():
            return None
        resolved = path.resolve(strict=True)
        pem = resolved.read_text(encoding="ascii")
        der = ssl.PEM_cert_to_DER_cert(pem)
        if not hmac.compare_digest(sha256(der).hexdigest(), CA_DER_SHA256):
            return None
        not_after_raw = ssl._ssl._test_decode_cert(str(resolved))["notAfter"]
        not_after = datetime.strptime(
            not_after_raw, "%b %d %H:%M:%S %Y GMT"
        ).replace(tzinfo=UTC)
        if not_after <= datetime.now(UTC) + timedelta(hours=24):
            return None
    except (OSError, UnicodeError, ssl.SSLError, ValueError, KeyError):
        return None
    return str(resolved)


def _exists(cur, regclass_name):
    row = cur.execute(
        "select to_regclass(%s) is not null", (regclass_name,)
    ).fetchone()
    return bool(row and row[0] is True)


def _has_column(cur, table, column):
    row = cur.execute(
        """select exists(
             select 1 from information_schema.columns
             where table_schema='ff_private' and table_name=%s and column_name=%s
           )""",
        (table, column),
    ).fetchone()
    return bool(row and row[0] is True)


def _legacy_filter(cur, table, alias):
    base = f"{alias}.publication_allowed=false and {alias}.holdout_2025_26_read=false"
    if _has_column(cur, table, "vercel_execution_id"):
        return base + f" and {alias}.vercel_execution_id is null"
    return base


def _count(cur, query, params):
    return int(cur.execute(query, params).fetchone()[0])


def _collect(cur, values):
    run_id, run_attempt, code_sha = values
    params = (run_id, run_attempt, code_sha)
    receipt = {
        "kind": "M4_WINDOW_RUN_RECEIPT_PRIVATE",
        "code_sha": code_sha,
        "run_id": run_id,
        "run_attempt": run_attempt,
        "d1_created": 0,
        "refresh_checks": 0,
        "refresh_unchanged": 0,
        "d2_rows": 0,
        "d3a_rows": 0,
        "mig0030": _exists(
            cur, "ff_private.ff_m4_window_execution_claims"
        ),
        "mig0031": _exists(
            cur, "ff_private.ff_m4_window_runtime_authorizations"
        ),
        "public_rows_written": 0,
    }
    if not _exists(cur, "ff_private.ff_m4_round_refresh_checks") or not _exists(
        cur, "ff_private.ff_m4_window_forecasts"
    ):
        return receipt
    f_filter = _legacy_filter(cur, "ff_m4_window_forecasts", "f")
    r_filter = _legacy_filter(cur, "ff_m4_round_refresh_checks", "r")
    receipt["d1_created"] = _count(cur, f"""
        select count(*) from ff_private.ff_m4_window_forecasts f
        where f.github_run_id=%s and f.github_run_attempt=%s and f.code_sha=%s
          and f.revision=1 and {f_filter}
        """, params)
    receipt["refresh_checks"] = _count(cur, f"""
        select count(*) from ff_private.ff_m4_round_refresh_checks r
        where r.github_run_id=%s and r.github_run_attempt=%s and r.code_sha=%s
          and {r_filter}
        """, params)
    receipt["refresh_unchanged"] = _count(cur, f"""
        select count(*) from ff_private.ff_m4_round_refresh_checks r
        where r.github_run_id=%s and r.github_run_attempt=%s and r.code_sha=%s
          and r.status='UNCHANGED_FORECAST' and {r_filter}
        """, params)
    if _exists(cur, "ff_private.ff_m4_current_form_forecasts"):
        c_filter = _legacy_filter(cur, "ff_m4_current_form_forecasts", "c")
        receipt["d2_rows"] = _count(cur, f"""
            select count(*) from ff_private.ff_m4_current_form_forecasts c
            join ff_private.ff_m4_round_refresh_checks r on r.id=c.refresh_id
            where r.github_run_id=%s and r.github_run_attempt=%s and r.code_sha=%s
              and {c_filter} and {r_filter}
            """, params)
    if _exists(cur, "ff_private.ff_m4_rpl_rest_context"):
        x_filter = _legacy_filter(cur, "ff_m4_rpl_rest_context", "x")
        receipt["d3a_rows"] = _count(cur, f"""
            select count(*) from ff_private.ff_m4_rpl_rest_context x
            join ff_private.ff_m4_round_refresh_checks r on r.id=x.refresh_id
            where r.github_run_id=%s and r.github_run_attempt=%s and r.code_sha=%s
              and {x_filter} and {r_filter}
            """, params)
    return receipt


def main() -> int:
    values = _inputs()
    if values is None:
        print("M4_RECEIPT_INPUT_REFUSED")
        return 2
    ca_path = _verified_ca_path()
    if ca_path is None:
        print("M4_RECEIPT_CA_REFUSED")
        return 2
    conn = None
    try:
        conn = psycopg.connect(
            host=os.environ["PGHOST"],
            port=5432,
            user=os.environ["PGUSER"],
            dbname=os.environ["PGDATABASE"],
            password=os.environ["PGPASSWORD"],
            sslmode="verify-full",
            sslrootcert=ca_path,
            connect_timeout=10,
            options="-c default_transaction_read_only=on -c statement_timeout=30000",
        )
        conn.execute("set transaction read only")
        with conn.cursor() as cur:
            receipt = _collect(cur, values)
    except Exception:
        print("M4_RECEIPT_QUERY_REFUSED")
        return 2
    finally:
        if conn is not None:
            try:
                conn.rollback()
                conn.close()
            except Exception:
                pass
    print(json.dumps(receipt, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Read-only aggregate receipt script and protected workflow guard tests."""
import importlib.util
import json
import sys
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/m4-window-run-receipt.py"
WORKFLOW = ROOT / ".github/workflows/m4-window-run-receipt.yml"
REPO_CA = ROOT / "security/certs/supabase-root-2021-ca.crt"

EXPECTED_KEYS = {
    "kind", "code_sha", "run_id", "run_attempt", "d1_created",
    "refresh_checks", "refresh_unchanged", "d2_rows", "d3a_rows",
    "mig0030", "mig0031", "public_rows_written",
}


def _load(monkeypatch, driver):
    monkeypatch.setitem(sys.modules, "psycopg", driver)
    spec = importlib.util.spec_from_file_location("m4_receipt_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _env(monkeypatch, tmp_path):
    ca = tmp_path / "ca.crt"
    ca.write_bytes(REPO_CA.read_bytes())
    monkeypatch.setenv("M4_RECEIPT_RUN_ID", "9911223344")
    monkeypatch.setenv("M4_RECEIPT_RUN_ATTEMPT", "2")
    monkeypatch.setenv("M4_RECEIPT_CODE_SHA", "a" * 40)
    monkeypatch.setenv("PGHOST", "db.synthetic.test")
    monkeypatch.setenv("PGUSER", "readonly_user")
    monkeypatch.setenv("PGDATABASE", "postgres")
    monkeypatch.setenv("PGPASSWORD", "synthetic-password")
    monkeypatch.setenv("PGSSLROOTCERT", str(ca))
    return ca


def _fake_driver(*, installed=True, mig0030=False, mig0031=False):
    driver = types.ModuleType("psycopg")
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    conn.cursor.return_value.__exit__.return_value = False
    conn.execute.return_value = MagicMock()
    queries = []

    def execute(sql, params=None):
        queries.append((" ".join(sql.split()), params))
        normalized = " ".join(sql.split())
        if "information_schema.columns" in normalized:
            return MagicMock(fetchone=MagicMock(return_value=(True,)))
        if "to_regclass" in normalized and "and to_regclass" in normalized:
            return MagicMock(fetchone=MagicMock(return_value=(installed,)))
        if "select to_regclass(%s)" in normalized:
            target = params[0]
            value = {
                "ff_private.ff_m4_window_execution_claims": mig0030,
                "ff_private.ff_m4_window_runtime_authorizations": mig0031,
            }.get(target, installed)
            return MagicMock(fetchone=MagicMock(return_value=(value,)))
        if "status='UNCHANGED_FORECAST'" in normalized:
            return MagicMock(fetchone=MagicMock(return_value=(6,)))
        for prefix, value in zip(
            ("select count(*) from ff_private.ff_m4_window_forecasts",
             "select count(*) from ff_private.ff_m4_round_refresh_checks r",
             "select count(*) from ff_private.ff_m4_current_form_forecasts",
             "select count(*) from ff_private.ff_m4_rpl_rest_context"),
            (8, 11, 6, 5), strict=True,
        ):
            if normalized.startswith(prefix):
                return MagicMock(fetchone=MagicMock(return_value=(value,)))
        raise AssertionError(f"unexpected query: {normalized}")

    cur.execute.side_effect = execute
    driver._queries = queries
    driver._conn = conn
    driver.connect = MagicMock(return_value=conn)
    return driver


def test_valid_receipt_emits_aggregate_json_and_rolls_back(monkeypatch, tmp_path, capsys):
    ca = _env(monkeypatch, tmp_path)
    driver = _fake_driver(mig0030=True, mig0031=True)
    module = _load(monkeypatch, driver)
    assert module.main() == 0
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 1
    data = json.loads(out[0])
    assert set(data) == EXPECTED_KEYS
    assert data == {
        "kind": "M4_WINDOW_RUN_RECEIPT_PRIVATE",
        "code_sha": "a" * 40,
        "run_id": 9911223344,
        "run_attempt": 2,
        "d1_created": 8,
        "refresh_checks": 11,
        "refresh_unchanged": 6,
        "d2_rows": 6,
        "d3a_rows": 5,
        "mig0030": True,
        "mig0031": True,
        "public_rows_written": 0,
    }
    kwargs = driver.connect.call_args.kwargs
    assert kwargs["port"] == 5432
    assert kwargs["sslmode"] == "verify-full"
    assert kwargs["sslrootcert"] == str(ca.resolve())
    assert "default_transaction_read_only=on" in kwargs["options"]
    driver._conn.execute.assert_called_once_with("set transaction read only")
    driver._conn.rollback.assert_called_once()
    driver._conn.close.assert_called_once()
    for sql, _ in driver._queries:
        assert sql.lower().startswith("select ")
        for secret_column in ("home_win", "away_win", "home_goals", "fixture_key"):
            assert secret_column not in sql


@pytest.mark.parametrize("value", ["1; drop table", "0", "-1", " 1", ""])
def test_bad_run_id_refused_before_connect(monkeypatch, tmp_path, capsys, value):
    _env(monkeypatch, tmp_path)
    monkeypatch.setenv("M4_RECEIPT_RUN_ID", value)
    driver = _fake_driver()
    module = _load(monkeypatch, driver)
    assert module.main() == 2
    assert capsys.readouterr().out.strip() == "M4_RECEIPT_INPUT_REFUSED"
    driver.connect.assert_not_called()


@pytest.mark.parametrize("value", ["A" * 40, "abc123", "", "g" * 40])
def test_bad_code_sha_refused_before_connect(monkeypatch, tmp_path, capsys, value):
    _env(monkeypatch, tmp_path)
    monkeypatch.setenv("M4_RECEIPT_CODE_SHA", value)
    driver = _fake_driver()
    module = _load(monkeypatch, driver)
    assert module.main() == 2
    assert capsys.readouterr().out.strip() == "M4_RECEIPT_INPUT_REFUSED"
    driver.connect.assert_not_called()


def test_missing_or_system_ca_refused_before_connect(monkeypatch, tmp_path, capsys):
    _env(monkeypatch, tmp_path)
    monkeypatch.delenv("PGSSLROOTCERT")
    driver = _fake_driver()
    module = _load(monkeypatch, driver)
    assert module.main() == 2
    assert capsys.readouterr().out.strip() == "M4_RECEIPT_INPUT_REFUSED"
    monkeypatch.setenv("PGSSLROOTCERT", "system")
    assert module.main() == 2
    assert capsys.readouterr().out.strip() == "M4_RECEIPT_INPUT_REFUSED"
    driver.connect.assert_not_called()


def test_tampered_ca_fingerprint_refused_before_connect(monkeypatch, tmp_path, capsys):
    import base64

    ca = _env(monkeypatch, tmp_path)
    body = base64.b64encode(b"tampered certificate der bytes").decode("ascii")
    tampered = f"-----BEGIN CERTIFICATE-----\n{body}\n-----END CERTIFICATE-----\n"
    for content in (tampered, ca.read_text(encoding="ascii") + tampered):
        ca.write_text(content, encoding="ascii")
        driver = _fake_driver()
        module = _load(monkeypatch, driver)
        assert module.main() == 2
        captured = capsys.readouterr()
        assert captured.out.strip() == "M4_RECEIPT_CA_REFUSED"
        assert captured.err == ""
        assert str(ca) not in captured.out
        driver.connect.assert_not_called()


@pytest.mark.parametrize("hours", [0, 1, 23.5, 24])
def test_near_expiry_ca_refused_before_connect(monkeypatch, tmp_path, capsys, hours):
    ca = _env(monkeypatch, tmp_path)
    driver = _fake_driver()
    module = _load(monkeypatch, driver)
    real_decode = module.ssl._ssl._test_decode_cert

    def fake_decode(path):
        info = dict(real_decode(path))
        expiry = datetime.now(UTC) + timedelta(hours=hours)
        info["notAfter"] = expiry.strftime("%b %d %H:%M:%S %Y GMT")
        return info

    monkeypatch.setattr(module.ssl._ssl, "_test_decode_cert", fake_decode)
    assert module.main() == 2
    captured = capsys.readouterr()
    assert captured.out.strip() == "M4_RECEIPT_CA_REFUSED"
    assert captured.err == ""
    assert str(ca) not in captured.out
    driver.connect.assert_not_called()


def test_ca_more_than_24h_valid_connects(monkeypatch, tmp_path, capsys):
    _env(monkeypatch, tmp_path)
    driver = _fake_driver()
    module = _load(monkeypatch, driver)
    real_decode = module.ssl._ssl._test_decode_cert

    def fake_decode(path):
        info = dict(real_decode(path))
        expiry = datetime.now(UTC) + timedelta(hours=25)
        info["notAfter"] = expiry.strftime("%b %d %H:%M:%S %Y GMT")
        return info

    monkeypatch.setattr(module.ssl._ssl, "_test_decode_cert", fake_decode)
    assert module.main() == 0
    driver.connect.assert_called_once()


@pytest.mark.parametrize("kind", ["missing", "directory", "symlink", "non_ascii", "non_pem"])
def test_unreadable_nonregular_or_invalid_pem_ca_refused(
    monkeypatch, tmp_path, capsys, kind
):
    ca = _env(monkeypatch, tmp_path)
    if kind == "missing":
        ca.unlink()
    elif kind == "directory":
        ca.unlink()
        ca.mkdir()
    elif kind == "symlink":
        real = tmp_path / "real-ca.crt"
        real.write_bytes(REPO_CA.read_bytes())
        ca.unlink()
        ca.symlink_to(real)
    elif kind == "non_ascii":
        ca.write_bytes(b"-----BEGIN CERTIFICATE-----\n\xff\xfe\n-----END CERTIFICATE-----\n")
    elif kind == "non_pem":
        ca.write_text("not a pem certificate\n", encoding="ascii")
    driver = _fake_driver()
    module = _load(monkeypatch, driver)
    assert module.main() == 2
    captured = capsys.readouterr()
    assert captured.out.strip() == "M4_RECEIPT_CA_REFUSED"
    assert captured.err == ""
    assert str(ca) not in captured.out
    driver.connect.assert_not_called()


def test_missing_window_tables_returns_zero_counts(monkeypatch, tmp_path, capsys):
    _env(monkeypatch, tmp_path)
    driver = _fake_driver(installed=False)
    module = _load(monkeypatch, driver)
    assert module.main() == 0
    data = json.loads(capsys.readouterr().out)
    assert data["d1_created"] == data["d2_rows"] == data["d3a_rows"] == 0
    assert data["mig0030"] is False and data["mig0031"] is False


def test_db_error_never_leaks_details(monkeypatch, tmp_path, capsys):
    _env(monkeypatch, tmp_path)
    driver = _fake_driver()
    driver.connect.side_effect = RuntimeError("secret-host-or-password-leak")
    module = _load(monkeypatch, driver)
    assert module.main() == 2
    assert capsys.readouterr().out.strip() == "M4_RECEIPT_QUERY_REFUSED"


def test_workflow_is_manual_owner_gated_and_pins_inputs():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "issue_comment" not in text
    assert "pull_request_target" not in text
    assert "pull_request:" not in text
    assert "schedule:" not in text
    assert "push:" not in text
    assert "workflow_dispatch:" in text
    assert "environment: m1-source-import" in text
    assert "persist-credentials: false" in text
    assert "permissions: {contents: read}" in text
    assert "github.actor_id == '131160519'" in text
    assert "github.triggering_actor == 'StanleyLl0yd'" in text
    assert "github.ref == 'refs/heads/main'" in text
    assert "M4_RECEIPT_RUN_ID: ${{ inputs.run_id }}" in text
    assert "M4_RECEIPT_RUN_ATTEMPT: ${{ inputs.run_attempt }}" in text
    assert "M4_RECEIPT_CODE_SHA: ${{ inputs.code_sha }}" in text
    run_block = text.split("run: |", 1)[1]
    assert "${{ inputs." not in run_block
    assert "807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa" in text
    assert "openssl x509" in text
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- uses:"):
            ref = stripped.split("@", 1)[1].strip()
            assert len(ref) == 40 and all(c in "0123456789abcdef" for c in ref)

"""TLS CA pinning and host/port guards for the window runner without real DB I/O."""
import importlib.util
import sys
import types
from pathlib import Path
from unittest.mock import Mock

import pytest

from football_forecast.data.contracts import DataError

ROOT = Path(__file__).resolve().parents[2]
REPO_CA = ROOT / "security/certs/supabase-root-2021-ca.crt"
RUNNER_PATH = ROOT / "scripts/m4-owner-window-capture.py"


def load_runner(monkeypatch, path=RUNNER_PATH):
    fake_psycopg = types.ModuleType("psycopg")
    fake_psycopg.connect = Mock()
    fake_psycopg.Error = type("Error", (Exception,), {})
    monkeypatch.setitem(sys.modules, "psycopg", fake_psycopg)
    spec = importlib.util.spec_from_file_location("m4_window_connect_tls_test", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module, fake_psycopg


def set_base_env(monkeypatch):
    monkeypatch.setenv("PGHOST", "db.example.test")
    monkeypatch.setenv("PGPORT", "5432")
    monkeypatch.setenv("PGUSER", "synthetic_user")
    monkeypatch.setenv("PGDATABASE", "synthetic_db")
    monkeypatch.setenv("PGPASSWORD", "synthetic-password-not-real")
    monkeypatch.setenv("PGSSLROOTCERT", str(REPO_CA))


def test_connect_pins_port_5432_and_verified_ca(monkeypatch):
    runner, fake_psycopg = load_runner(monkeypatch)
    set_base_env(monkeypatch)
    runner.connect()
    fake_psycopg.connect.assert_called_once()
    kwargs = fake_psycopg.connect.call_args.kwargs
    assert kwargs["port"] == 5432
    assert kwargs["host"] == "db.example.test"
    assert kwargs["sslmode"] == "verify-full"
    assert kwargs["sslrootcert"] == str(REPO_CA.resolve())
    assert kwargs["autocommit"] is True
    assert kwargs["connect_timeout"] == 10
    assert kwargs["options"] == "-c statement_timeout=90000"


@pytest.mark.parametrize("port", ["6543", "5433", "abc", " 5432", "5432 "])
def test_non_session_pooler_port_refused_before_connect(monkeypatch, port):
    runner, fake_psycopg = load_runner(monkeypatch)
    set_base_env(monkeypatch)
    monkeypatch.setenv("PGPORT", port)
    with pytest.raises(DataError, match="M4_WINDOW_PORT_REFUSED"):
        runner.connect()
    fake_psycopg.connect.assert_not_called()


@pytest.mark.parametrize("host", ["", "db.example.test:6543", "db/a", "user@host", "-evil", "a b"])
def test_invalid_host_refused_before_connect(monkeypatch, host):
    runner, fake_psycopg = load_runner(monkeypatch)
    set_base_env(monkeypatch)
    monkeypatch.setenv("PGHOST", host)
    with pytest.raises(DataError, match="M4_WINDOW_HOST_REFUSED"):
        runner.connect()
    fake_psycopg.connect.assert_not_called()


@pytest.mark.parametrize("setting", ["system", str(REPO_CA.parent), str(ROOT / "pyproject.toml")])
def test_untrusted_or_non_file_ca_refused(monkeypatch, tmp_path, setting):
    if setting.endswith("pyproject.toml"):
        non_pem = tmp_path / "not-ca.crt"
        non_pem.write_text("not a certificate\n", encoding="ascii")
        setting = str(non_pem)
    runner, fake_psycopg = load_runner(monkeypatch)
    set_base_env(monkeypatch)
    monkeypatch.setenv("PGSSLROOTCERT", setting)
    with pytest.raises(DataError, match="M4_WINDOW_CA_REFUSED"):
        runner.connect()
    fake_psycopg.connect.assert_not_called()


def test_wrong_pem_bytes_refused(monkeypatch, tmp_path):
    import base64

    body = base64.b64encode(b"synthetic wrong certificate payload").decode("ascii")
    other = tmp_path / "other-ca.crt"
    other.write_text(
        f"-----BEGIN CERTIFICATE-----\n{body}\n-----END CERTIFICATE-----\n",
        encoding="ascii",
    )
    runner, fake_psycopg = load_runner(monkeypatch)
    set_base_env(monkeypatch)
    monkeypatch.setenv("PGSSLROOTCERT", str(other))
    with pytest.raises(DataError, match="M4_WINDOW_CA_REFUSED"):
        runner.connect()
    fake_psycopg.connect.assert_not_called()


def test_unset_pgsslrootcert_uses_bundled_staged_ca(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location(
        "stage_helper_tls_test", ROOT / "scripts/m4-stage-window-worker.py"
    )
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    worker = tmp_path / "runtime/window-worker"
    helper.stage(ROOT, worker)
    runner, fake_psycopg = load_runner(
        monkeypatch, worker / "scripts/m4-owner-window-capture.py"
    )
    set_base_env(monkeypatch)
    monkeypatch.delenv("PGSSLROOTCERT", raising=False)
    monkeypatch.delenv("PGPORT", raising=False)
    runner.connect()
    kwargs = fake_psycopg.connect.call_args.kwargs
    assert kwargs["port"] == 5432
    assert kwargs["sslrootcert"] == str(
        (worker / "scripts/certs/supabase-root-2021-ca.crt").resolve()
    )

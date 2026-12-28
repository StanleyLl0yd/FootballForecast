"""Validate the narrow build input boundary without any host credentials."""
import hashlib
import importlib.util
import json
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from shutil import copyfile

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/m4-stage-window-worker.py"
SPEC = importlib.util.spec_from_file_location("worker_stage_test", SCRIPT)
stage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(stage)


class TestWorkerStage(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.worker = self.root / "runtime/window-worker"
        self.package = self.root / "ml/src/football_forecast"
        self.package.mkdir(parents=True)
        (self.package / "__init__.py").write_text("", encoding="utf-8")
        (self.package / "model.py").write_text("PASS = True", encoding="utf-8")
        (self.package / "private.csv").write_text("never copy", encoding="utf-8")
        scripts = self.root / "scripts"
        scripts.mkdir()
        for filename in ("m4-owner-window-capture.py", "m4-vercel-window.py"):
            (scripts / filename).write_text("# source", encoding="utf-8")
        (scripts / "unrelated.py").write_text("# no", encoding="utf-8")
        certs = self.root / "security/certs"
        certs.mkdir(parents=True)
        repo_ca = SCRIPT.parents[1] / "security/certs/supabase-root-2021-ca.crt"
        (certs / "supabase-root-2021-ca.crt").write_bytes(repo_ca.read_bytes())

    def test_only_python_package_and_two_reviewed_scripts(self):
        stage.stage(self.root, self.worker)
        self.assertEqual(
            {p.relative_to(self.worker).as_posix()
             for p in self.worker.rglob("*") if p.is_file()},
            {
                "football_forecast/__init__.py", "football_forecast/model.py",
                "scripts/__init__.py", "scripts/m4-owner-window-capture.py",
                "scripts/m4-worker-manifest.json",
                "scripts/m4_vercel_window.py",
                "scripts/certs/supabase-root-2021-ca.crt",
            },
        )
        manifest = json.loads(
            (self.worker / "scripts/m4-worker-manifest.json").read_text("ascii")
        )
        self.assertEqual(
            manifest["scripts/certs/supabase-root-2021-ca.crt"],
            hashlib.sha256(
                (self.worker / "scripts/certs/supabase-root-2021-ca.crt").read_bytes()
            ).hexdigest(),
        )
        with self.assertRaisesRegex(ValueError, "M4_WORKER_STAGE_NOT_CLEAN"):
            stage.stage(self.root, self.worker)

    def test_configured_build_command_stages_source(self):
        config = json.loads(
            (SCRIPT.parents[1] / "runtime/window-worker/vercel.json").read_text()
        )
        self.worker.mkdir(parents=True)
        copyfile(SCRIPT, self.root / "scripts" / SCRIPT.name)
        result = subprocess.run(
            shlex.split(config["buildCommand"]), cwd=self.worker,
            check=True, capture_output=True, text=True, timeout=10,
        )
        self.assertIn("M4_WORKER_SOURCE_STAGED", result.stdout)
        self.assertTrue((self.worker / "scripts/m4_vercel_window.py").is_file())

    def test_refuse_symlink_before_staging(self):
        (self.package / "link.py").symlink_to(self.package / "private.csv")
        with self.assertRaisesRegex(ValueError, "M4_WORKER_SOURCE_REFUSED"):
            stage.stage(self.root, self.worker)
        self.assertFalse(self.worker.exists())

    def test_missing_runner_refuses_before_staging(self):
        (self.root / "scripts/m4-owner-window-capture.py").unlink()
        with self.assertRaisesRegex(ValueError, "M4_WORKER_SOURCE_REFUSED"):
            stage.stage(self.root, self.worker)
        self.assertFalse(self.worker.exists())

    def test_missing_or_symlink_ca_refuses_before_any_staging(self):
        ca = self.root / "security/certs/supabase-root-2021-ca.crt"
        saved = ca.read_bytes()
        ca.unlink()
        with self.assertRaisesRegex(ValueError, "M4_WORKER_SOURCE_REFUSED"):
            stage.stage(self.root, self.worker)
        self.assertFalse((self.worker / "football_forecast").exists())
        self.assertFalse((self.worker / "scripts").exists())
        outside = self.root / "outside-ca.crt"
        outside.write_bytes(saved)
        ca.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "M4_WORKER_SOURCE_REFUSED"):
            stage.stage(self.root, self.worker)
        self.assertFalse(self.worker.exists())

    def test_tampered_ca_content_refuses_without_partial_write(self):
        import base64

        ca = self.root / "security/certs/supabase-root-2021-ca.crt"
        saved = ca.read_bytes()
        body = base64.b64encode(b"tampered root certificate payload").decode("ascii")
        for content in (
            f"-----BEGIN CERTIFICATE-----\n{body}\n-----END CERTIFICATE-----\n".encode("ascii"),
            saved + b"\n" + saved,
            b"not a certificate\n",
            b"\xff\xfe non-ascii",
        ):
            ca.write_bytes(content)
            with self.assertRaisesRegex(ValueError, "^M4_WORKER_STAGE_CA_REFUSED$"):
                stage.stage(self.root, self.worker)
            self.assertFalse(self.worker.exists())

    def test_preexisting_ca_target_refuses_without_partial_write(self):
        ca_target = self.worker / "scripts/certs/supabase-root-2021-ca.crt"
        ca_target.parent.mkdir(parents=True)
        ca_target.write_bytes(b"stale")
        with self.assertRaisesRegex(ValueError, "M4_WORKER_STAGE_NOT_CLEAN"):
            stage.stage(self.root, self.worker)
        self.assertFalse((self.worker / "football_forecast").exists())
        self.assertFalse((self.worker / "scripts/m4_vercel_window.py").exists())
        self.assertEqual(ca_target.read_bytes(), b"stale")


    def test_preview_qualifies_bundle_and_metadata_without_database(self):
        repo = SCRIPT.parents[1]
        stage.stage(repo, self.worker)
        api = self.worker / "api/m4-window.py"
        api.parent.mkdir()
        copyfile(repo / "runtime/window-worker/api/m4-window.py", api)
        code = """
import os
import runpy
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
os.environ.clear()
os.environ.update({
    "VERCEL": "1", "VERCEL_ENV": "preview", "VERCEL_GIT_PROVIDER": "github",
    "VERCEL_GIT_REPO_ID": "1422508335", "VERCEL_GIT_COMMIT_REF": "test",
    "VERCEL_GIT_COMMIT_SHA": "a" * 40, "VERCEL_PROJECT_ID": "prj_test",
    "VERCEL_DEPLOYMENT_ID": "dpl_test",
})
runpy.run_path(str(Path(sys.argv[1]) / "api/m4-window.py"))
assert "psycopg" not in sys.modules
"""
        cmd = [sys.executable, "-I", "-c", code, str(self.worker)]
        result = subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=10)
        self.assertIn("M4_WORKER_BUNDLE_VERIFIED", result.stdout)
        self.assertIn("M4_WORKER_METADATA_SHA256", result.stdout)
        missing_cmd = [sys.executable, "-I", "-c", code.replace(
            '"VERCEL_PROJECT_ID": "prj_test"', '"VERCEL_PROJECT_ID": ""'
        ), str(self.worker)]
        missing = subprocess.run(missing_cmd, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("M4_WORKER_METADATA_MISSING VERCEL_PROJECT_ID", missing.stdout)
        (self.worker / "scripts/m4-owner-window-capture.py").unlink()
        failed = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("M4_WORKER_BUNDLE_REFUSED", failed.stderr)

    def test_preview_refuses_tampered_or_missing_staged_ca(self):
        repo = SCRIPT.parents[1]
        stage.stage(repo, self.worker)
        api = self.worker / "api/m4-window.py"
        api.parent.mkdir()
        copyfile(repo / "runtime/window-worker/api/m4-window.py", api)
        code = """
import os
import runpy
import sys
sys.path.insert(0, sys.argv[2])
os.environ.clear()
os.environ.update({
    "VERCEL": "1", "VERCEL_ENV": "preview", "VERCEL_GIT_PROVIDER": "github",
    "VERCEL_GIT_REPO_ID": "1422508335", "VERCEL_GIT_COMMIT_REF": "test",
    "VERCEL_GIT_COMMIT_SHA": "a" * 40, "VERCEL_PROJECT_ID": "prj_test",
    "VERCEL_DEPLOYMENT_ID": "dpl_test",
})
runpy.run_path(sys.argv[1])
"""
        ca = self.worker / "scripts/certs/supabase-root-2021-ca.crt"
        saved = ca.read_bytes()
        cmd = [sys.executable, "-I", "-c", code, str(api), str(self.worker)]
        ca.write_bytes(saved + b"\n")
        tampered = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(tampered.returncode, 0)
        self.assertIn("M4_WORKER_BUNDLE_REFUSED", tampered.stderr)
        ca.unlink()
        missing = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("M4_WORKER_BUNDLE_REFUSED", missing.stderr)

    def test_exact_staged_entrypoint_imports_and_refuses_without_credentials(self):
        repo = SCRIPT.parents[1]
        stage.stage(repo, self.worker)
        api = self.worker / "api/m4-window.py"
        api.parent.mkdir()
        copyfile(repo / "runtime/window-worker/api/m4-window.py", api)
        code = """
import io
import os
import runpy
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
os.environ.clear()
app = runpy.run_path(str(Path(sys.argv[1]) / "api/m4-window.py"))["app"]
calls = []
body = b"".join(app({
    "PATH_INFO": "/api/m4-window",
    "REQUEST_METHOD": "POST",
    "CONTENT_TYPE": "application/json",
    "CONTENT_LENGTH": "1",
    "HTTP_X_M4_SIGNATURE": "a" * 64,
    "wsgi.input": io.BytesIO(b"x"),
}, lambda status, headers: calls.append((status, dict(headers)))))
assert calls[0][0] == "403 Forbidden"
assert calls[0][1]["Cache-Control"] == "no-store"
assert body == b"M4_DISPATCH_REFUSED"
assert "psycopg" not in sys.modules
"""
        subprocess.run(
            [sys.executable, "-I", "-c", code, str(self.worker)],
            check=True, timeout=10,
        )

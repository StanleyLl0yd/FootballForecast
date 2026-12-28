"""Private WSGI function. Signed admission and database gate remain mandatory."""
import hashlib
import json
import os
from pathlib import Path

from scripts.m4_vercel_window import app  # noqa: F401

_METADATA = (
    "VERCEL", "VERCEL_ENV", "VERCEL_GIT_PROVIDER", "VERCEL_GIT_REPO_ID",
    "VERCEL_GIT_COMMIT_REF", "VERCEL_GIT_COMMIT_SHA", "VERCEL_PROJECT_ID",
    "VERCEL_DEPLOYMENT_ID",
)


def _qualify_preview() -> None:
    """Emit source-only integrity evidence to private runtime logs."""
    root = Path(__file__).resolve().parents[1]
    encoded = (root / "scripts/m4-worker-manifest.json").read_bytes()
    expected = json.loads(encoded)
    actual = {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for directory in ("football_forecast", "scripts")
        for path in (root / directory).rglob("*.py")
    }
    try:
        ca_bytes = (root / "scripts/certs/supabase-root-2021-ca.crt").read_bytes()
    except OSError:
        raise RuntimeError("M4_WORKER_BUNDLE_REFUSED") from None
    actual["scripts/certs/supabase-root-2021-ca.crt"] = hashlib.sha256(
        ca_bytes
    ).hexdigest()
    if expected != actual:
        raise RuntimeError("M4_WORKER_BUNDLE_REFUSED")
    print(f"M4_WORKER_BUNDLE_VERIFIED {len(actual)} {hashlib.sha256(encoded).hexdigest()}")
    missing = [key for key in _METADATA if not os.environ.get(key)]
    if missing:
        print("M4_WORKER_METADATA_MISSING " + ",".join(missing))
        raise RuntimeError("M4_WORKER_METADATA_REFUSED")
    # Hash only the fixed non-secret platform identity fields. No raw metadata,
    # credentials, browser headers or request payloads are logged or returned.
    identity = json.dumps([os.environ[key] for key in _METADATA], separators=(",", ":"))
    print(f"M4_WORKER_METADATA_SHA256 {hashlib.sha256(identity.encode()).hexdigest()}")


if os.environ.get("VERCEL_ENV") == "preview":
    _qualify_preview()

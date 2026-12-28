#!/usr/bin/env python3
"""Stage only reviewed Python source for the disabled Vercel worker build.

Always run on the Git checkout, never against a database or data archive.
No secrets, fixture data, model artifacts or evaluation samples are staged.
"""
import hashlib
import hmac
import json
import ssl
from pathlib import Path
from shutil import copyfile

CA_DER_SHA256 = "807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa"


def stage(root: Path, worker: Path) -> None:
    package = root / "ml/src/football_forecast"
    if not (package / "__init__.py").is_file() or package.is_symlink():
        raise ValueError("M4_WORKER_PACKAGE_REFUSED")
    targets = []
    for path in sorted(package.rglob("*.py")):
        relative = path.relative_to(package)
        if path.is_symlink() or any(
            parent.is_symlink() for parent in path.parents if parent != package.parent
        ):
            raise ValueError("M4_WORKER_SOURCE_REFUSED")
        targets.append((path, worker / "football_forecast" / relative))
    for source, target in (
        ("m4-owner-window-capture.py", "m4-owner-window-capture.py"),
        ("m4-vercel-window.py", "m4_vercel_window.py"),
    ):
        path = root / "scripts" / source
        if not path.is_file() or path.is_symlink():
            raise ValueError("M4_WORKER_SOURCE_REFUSED")
        targets.append((path, worker / "scripts" / target))
    ca_source = root / "security/certs/supabase-root-2021-ca.crt"
    if (not ca_source.is_file() or ca_source.is_symlink()
            or (root / "security").is_symlink()
            or (root / "security/certs").is_symlink()):
        raise ValueError("M4_WORKER_SOURCE_REFUSED")
    try:
        ca_der = ssl.PEM_cert_to_DER_cert(ca_source.read_text(encoding="ascii"))
        ca_digest = hashlib.sha256(ca_der).hexdigest()
    except (OSError, UnicodeError, ssl.SSLError, ValueError):
        raise ValueError("M4_WORKER_STAGE_CA_REFUSED") from None
    if not hmac.compare_digest(ca_digest, CA_DER_SHA256):
        raise ValueError("M4_WORKER_STAGE_CA_REFUSED")
    targets.append((
        ca_source, worker / "scripts/certs/supabase-root-2021-ca.crt",
    ))
    if any((worker / name).exists() or (worker / name).is_symlink()
           for name in (
               "football_forecast", "scripts", "scripts/certs",
               "scripts/certs/supabase-root-2021-ca.crt",
           )):
        raise ValueError("M4_WORKER_STAGE_NOT_CLEAN")
    for source, target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, target)
    init = worker / "scripts/__init__.py"
    init.write_bytes(b"")
    manifest = {
        path.relative_to(worker).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in [target for _, target in targets] + [init]
    }
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("ascii")
    (worker / "scripts/m4-worker-manifest.json").write_bytes(encoded)
    print(f"M4_WORKER_STAGED_SHA256 {hashlib.sha256(encoded).hexdigest()}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    stage(root, root / "runtime/window-worker")
    print("M4_WORKER_SOURCE_STAGED")

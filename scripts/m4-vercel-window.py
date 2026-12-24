"""Vercel WSGI entrypoint candidate; not routed or enabled by default.

Deployment packaging must preserve the reviewed shared runner at scripts/
and the ML package. No GitHub identity is synthesized for Vercel executions.
"""
import importlib.util
import os
from pathlib import Path

from football_forecast.research.m4_window_wsgi import window_application


def execute(dispatch, identity):
    # Only reached after trusted deployment metadata and scoped HMAC admission.
    # Import the same runner rather than maintaining a divergent forecast path.
    runner_path = Path(__file__).resolve().parents[1] / "scripts/m4-owner-window-capture.py"
    spec = importlib.util.spec_from_file_location("m4_vercel_shared_runner", runner_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("M4_WINDOW_CYCLE_REFUSED")
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    with runner.connect() as conn:
        return runner.execute_serialized_cycle(conn, dispatch=dispatch, identity=identity)


app = window_application(execute, os.environ)

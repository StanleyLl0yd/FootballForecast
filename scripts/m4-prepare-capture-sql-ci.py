#!/usr/bin/env python3
"""Compile the actual D2/D3a runner's literal SQL without executing statements.

Use the disposable migrated PostgreSQL 17 instance in CI. Do not import the
credentialed runner, execute its statements, or read production data.
"""
import ast
from pathlib import Path

runner = Path(__file__).with_name("m4-owner-window-capture.py")
module = ast.parse(runner.read_text(encoding="utf-8"))
functions = {
    node.name: node for node in module.body if isinstance(node, ast.FunctionDef)
}
print("begin;")
count = 0
for name in ("capture_current_form", "store_rpl_rest_context"):
    for node in ast.walk(functions[name]):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "execute"
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            continue
        sql = node.args[0].value.strip()
        if not sql.lower().startswith(("select ", "insert ")):
            continue
        parts = sql.split("%s")
        query = parts[0] + "".join(
            f"${index}{part}" for index, part in enumerate(parts[1:], start=1)
        )
        count += 1
        print(f"prepare capture_sql_{count} as {query};")
        print(f"deallocate capture_sql_{count};")
if count < 6:
    raise RuntimeError("Expected current-form and rest-context SQL missing")
print("rollback;")

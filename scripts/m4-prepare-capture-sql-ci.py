#!/usr/bin/env python3
"""Compile the actual D2/D3a and dual-lineage runner SQL without executing it.

Use the disposable migrated PostgreSQL 17 instance in CI. Do not import the
credentialed runner, execute its statements, or read production data.
"""
import ast
from pathlib import Path

from football_forecast.research.m4_window_execution import (
    execution_claim_sql,
    execution_insert_sql,
)

runner = Path(__file__).with_name("m4-owner-window-capture.py")
module = ast.parse(runner.read_text(encoding="utf-8"))
functions = {
    node.name: node for node in module.body if isinstance(node, ast.FunctionDef)
}
print("begin;")
count = 0


def prepare(sql):
    global count
    parts = sql.split("%s")
    query = parts[0] + "".join(
        f"${index}{part}" for index, part in enumerate(parts[1:], start=1)
    )
    count += 1
    print(f"prepare capture_sql_{count} as {query};")
    print(f"deallocate capture_sql_{count};")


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
        if sql.lower().startswith(("select ", "insert ")):
            prepare(sql)
if count < 6:
    raise RuntimeError("Expected current-form and rest-context SQL missing")

# Include both real provenance variants for each of the seven write paths.
templates = [
    node.value.strip() for node in ast.walk(module)
    if isinstance(node, ast.Constant) and isinstance(node.value, str)
    and node.value.strip().lower().startswith("insert ")
    and "@lineage_columns@" in node.value
]
if len(templates) != 7:
    raise RuntimeError("Expected seven window lineage templates")
for template in templates:
    for claimed in (False, True):
        prepare(execution_insert_sql(template, claimed=claimed))

# Include both legacy and Vercel-claim variants of the D2/D3a write paths.
claim_templates = [
    node.value.strip() for node in ast.walk(module)
    if isinstance(node, ast.Constant) and isinstance(node.value, str)
    and node.value.strip().lower().startswith("insert ")
    and "@execution_claim_column@" in node.value
]
if len(claim_templates) != 2:
    raise RuntimeError("Expected two D2/D3a claim lineage templates")
for template in claim_templates:
    for claimed in (False, True):
        prepare(execution_claim_sql(template, claimed=claimed))
print("rollback;")

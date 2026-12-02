#!/usr/bin/env python3
"""Offline private manual review template and structural validation.

Read actual review data only from stdin. Never upload, fetch, store or echo it.
"""
import sys
from datetime import UTC, datetime
from json import dumps

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_manual_result_review import (
    MAX_INPUT_BYTES,
    make_manual_review_template,
    parse_manual_review_batch,
)


def main():
    if sys.argv[1:] == ["template"]:
        print(dumps(make_manual_review_template(), indent=2, ensure_ascii=True))
        return 0
    if sys.argv[1:] == ["validate"]:
        try:
            rows = parse_manual_review_batch(sys.stdin.read(MAX_INPUT_BYTES + 1), datetime.now(UTC))
        except (DataError, UnicodeError):
            print("Manual review input refused; no facts echoed.", file=sys.stderr)
            return 2
        print(f"Manual review input shape accepted: {len(rows)}/8 submitted; not verified truth.")
        return 0
    print("Usage: m4-manual-review.py template | validate", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

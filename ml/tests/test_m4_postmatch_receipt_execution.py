"""Execute the actual protected read-only receipt validator on synthetic inputs."""
import io
import json
import sys
from contextlib import redirect_stdout
from itertools import product
from pathlib import Path
from textwrap import dedent

import pytest

WORKFLOW = (Path(__file__).resolve().parents[2]
            / '.github/workflows/m4-owner-postmatch-observe.yml')
READONLY = 'M4_RESULT_READONLY'
MANUAL = 'M4_RESULT_MANUAL_REVIEW_READONLY'
DENIED = (
    'publisherAuthenticityAttested', 'playedFinalAttested', 'databaseWrite',
    'settlementAuthorized', 'scoringAuthorized', 'publicationAuthorized',
    'holdout2025_26Read',
)


def _receipt(manual=False):
    return {
        'kind': 'M4_PRIVATE_POSTMATCH_UNATTESTED_READONLY',
        'runId': '123456789', 'codeSha': 'a' * 40,
        'fixtures': 8, 'forecasts': 6, 'abstentions': 2, 'candidates': 8,
        'manualReviewMode': manual, 'manualReviewedFixtures': int(manual),
        'manualCandidateFixtures': 0, 'manualForecastCandidates': 0,
        'manualExcludedForecasts': 6, 'batchTokenDigestSha256': 'b' * 64,
        'openfootExplicitPlayedFieldCount': 0, 'openfootUnknownPlayedFieldCount': 8,
        'matchtvUnknownPlayedFieldCount': 8, 'sourceStatusSchemaOnly': True,
        'githubDigestTimeVerified': True, **dict.fromkeys(DENIED, False),
    }


@pytest.fixture
def execute_receipt(tmp_path, monkeypatch):
    # Test the workflow body, not a second implementation of its rules.
    source = WORKFLOW.read_text(encoding='utf-8')
    start = '          python - "$work/readonly-receipt.json" <<\'PY\'\n'
    assert source.count(start) == 1
    block = source.split(start, 1)[1].split('\n          PY\n', 1)[0]
    code = compile(dedent(block), str(WORKFLOW), 'exec')
    receipt, summary = tmp_path / 'receipt.json', tmp_path / 'summary.md'
    monkeypatch.setattr(sys, 'argv', ['-', str(receipt)])
    monkeypatch.setenv('GITHUB_RUN_ID', '123456789')
    monkeypatch.setenv('GITHUB_SHA', 'a' * 40)
    monkeypatch.setenv('GITHUB_STEP_SUMMARY', str(summary))

    def run(row, mode=READONLY, *, raw=None):
        monkeypatch.setenv('M4_RESULT_READONLY_MODE', mode)
        receipt.write_bytes(json.dumps(row).encode() if raw is None else raw)
        summary.unlink(missing_ok=True)
        out = io.StringIO()
        accepted = True
        with redirect_stdout(out):
            try:
                exec(code, {'__name__': '__main__'})
            except SystemExit:
                accepted = False
        text = out.getvalue()
        report = summary.read_text() if summary.exists() else ''
        if not accepted:
            assert text == report == '', 'refused receipt emitted a report'
        return accepted, text, report

    return run


def test_manual_receipt_counts_match_possible_cohort_partitions(execute_receipt):
    # Independently enumerate feasible reviewed/candidate counts from six
    # FORECAST and two ABSTAIN slots. Include empty/negative/overflow cases.
    feasible = {
        (rf + ra, cf + ca, cf, 6 - cf)
        for rf, ra in product(range(7), range(3))
        for cf, ca in product(range(rf + 1), range(ra + 1))
        if rf + ra > 0
    }
    for manual in (False, True):
        mode = MANUAL if manual else READONLY
        allowed = feasible if manual else {(0, 0, 0, 6)}
        for reviewed, candidate, forecast in product(range(-1, 10), range(-1, 10),
                                                    range(-1, 8)):
            for excluded in (5 - forecast, 6 - forecast, 7 - forecast):
                counts = (reviewed, candidate, forecast, excluded)
                row = _receipt(manual) | dict(zip((
                    'manualReviewedFixtures', 'manualCandidateFixtures',
                    'manualForecastCandidates', 'manualExcludedForecasts',
                ), counts, strict=True))
                accepted, _, _ = execute_receipt(row, mode)
                assert accepted == (counts in allowed), (mode, counts)


@pytest.mark.parametrize('manual', [False, True])
def test_receipt_refuses_tampered_identity_shape_and_authority(execute_receipt, manual):
    row = _receipt(manual)
    mode = MANUAL if manual else READONLY
    accepted, output, report = execute_receipt(row, mode)
    assert accepted
    assert 'M4_PRIVATE_POSTMATCH_UNATTESTED_READONLY' in output
    assert 'No verified played-final truth' in report
    assert ('M4_A6_MANUAL_REVIEWED_FIXTURES=' in output) is manual
    assert ('Manual structured review:' in report) is manual
    assert row['codeSha'] not in output + report
    assert row['runId'] not in output + report
    for key in row:
        missing = dict(row)
        del missing[key]
        assert not execute_receipt(missing, mode)[0], key
    for key in DENIED:
        for value in (True, 0, None, 'false'):
            assert not execute_receipt(row | {key: value}, mode)[0], key
    for key in ('sourceStatusSchemaOnly', 'githubDigestTimeVerified'):
        for value in (False, 1, None, 'true'):
            assert not execute_receipt(row | {key: value}, mode)[0], key
    for key, value in row.items():
        if type(value) is int:
            for invalid in (True, str(value), float(value), None):
                assert not execute_receipt(row | {key: invalid}, mode)[0], key
    for change in (
        {'kind': 'other'}, {'runId': '987654321'}, {'codeSha': 'c' * 40},
        {'manualReviewMode': not manual}, {'manualReviewMode': int(manual)},
        {'batchTokenDigestSha256': 'g' * 64}, {'batchTokenDigestSha256': 1},
        {'fixtures': 9}, {'forecasts': 7}, {'abstentions': 3}, {'candidates': 7},
        {'openfootExplicitPlayedFieldCount': 1}, {'matchtvUnknownPlayedFieldCount': 7},
        {'unexpectedPrivateField': 'synthetic'},
    ):
        assert not execute_receipt(row | change, mode)[0], change
    for raw in (b'', b'{' + b' ' * 500, b' ' * 1501):
        assert not execute_receipt(None, mode, raw=raw)[0]


def test_receipt_refuses_duplicate_keys_non_objects_and_unknown_mode(execute_receipt):
    row = _receipt()
    raw = json.dumps(row).encode()
    # The last occurrence would otherwise hide the earlier forbidden claim.
    duplicate = b'{"databaseWrite":true,' + raw[1:]
    duplicate_same = b'{"fixtures":8,' + raw[1:]
    for invalid in (
        duplicate, duplicate_same, b'[' + raw + b']', b'null' + b' ' * 500,
        b'"' + b'x' * 500 + b'"', b'[' * 1200, json.dumps(row).encode('utf-16'),
    ):
        assert not execute_receipt(None, raw=invalid)[0]
    assert not execute_receipt(row, 'UNKNOWN_SYNTHETIC_MODE')[0]
    assert not execute_receipt(row, '')[0]

def test_delegated_receipt_rejects_cross_mode_and_private_fields(execute_receipt):
    mode = 'M4_RESULT_DELEGATED_REVIEW_READONLY'
    human = _receipt(True)
    row = {
        (key.replace('manual', 'delegated', 1) if key.startswith('manual') else key): value
        for key, value in human.items()
    }
    row['kind'] = 'M4_PRIVATE_DELEGATED_POSTMATCH_UNATTESTED_READONLY'
    accepted, output, report = execute_receipt(row, mode)
    assert accepted
    assert 'M4_A6_DELEGATED_REVIEWED_FIXTURES=1' in output
    assert 'Delegated structured reference comparison:' in report
    assert 'M4_A6_MANUAL_' not in output and 'Manual structured review:' not in report
    assert not execute_receipt(row, MANUAL)[0]
    assert not execute_receipt(row, READONLY)[0]
    assert not execute_receipt(human, mode)[0]
    for key in row:
        missing = dict(row)
        del missing[key]
        assert not execute_receipt(missing, mode)[0], key
    for change in (
        {'delegatedReviewMode': False}, {'delegatedReviewMode': 1},
        {'delegatedReviewedFixtures': 0}, {'delegatedReviewedFixtures': 9},
        {'delegatedCandidateFixtures': 2}, {'delegatedForecastCandidates': 1},
        {'delegatedExcludedForecasts': 5}, {'manualReviewMode': True},
        {'reviewer': {'kind': 'PROJECT_ASSISTANT'}}, {'manifestBytes': 'private'},
        {'kind': human['kind']}, *({key: True} for key in DENIED),
    ):
        assert not execute_receipt(row | change, mode)[0], change

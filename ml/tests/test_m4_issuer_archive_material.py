"""Synthetic, offline structural issuer archive material tests."""
from base64 import urlsafe_b64encode
from datetime import UTC, datetime, timedelta, timezone
from hashlib import sha256
from json import dumps

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_issuer_archive_material import (
    prepare_untrusted_issuer_archive,
)
from football_forecast.research.m4_github_time_attestation import ISSUER, JWKS

NOW = datetime(2026, 11, 29, tzinfo=UTC)
DISCOVERY = {
    "issuer": ISSUER, "jwks_uri": JWKS,
    "id_token_signing_alg_values_supported": ["RS256"],
}


@pytest.fixture(scope="module")
def key():
    public = rsa.generate_private_key(public_exponent=65537, key_size=2048).public_key()
    return RSAAlgorithm.to_jwk(public, as_dict=True) | {
        "kid": "synthetic-key", "alg": "RS256", "use": "sig",
    }


def _raw(value):
    return dumps(value).encode("utf-8")


def _prepare(keys, discovery=DISCOVERY, kid="synthetic-key", at=NOW):
    return prepare_untrusted_issuer_archive(_raw(discovery), _raw({"keys": keys}), kid, at)


def test_exact_bytes_and_fingerprint_are_not_trust(key):
    raw_discovery = _raw(DISCOVERY) + b"\n"
    raw_jwks = _raw({"keys": [key]}) + b" "
    result = prepare_untrusted_issuer_archive(raw_discovery, raw_jwks, key["kid"], NOW)
    assert result.discovery_bytes == raw_discovery
    assert result.jwks_bytes == raw_jwks
    assert result.discovery_sha256 == sha256(raw_discovery).hexdigest()
    assert result.jwks_sha256 == sha256(raw_jwks).hexdigest()
    canonical = dumps({k: key[k] for k in ("e", "kty", "n")},
                      sort_keys=True, separators=(",", ":")).encode("ascii")
    assert result.selected_key_sha256 == sha256(canonical).hexdigest()
    assert result.claimed_retrieved_at == NOW
    for flag in ("issuer_authenticated", "archive_anchored", "historical_receipt_verified",
                 "settlement_authorized", "scoring_authorized", "model_approved",
                 "publication_authorized", "holdout_2025_26_read"):
        assert getattr(result, flag) is False
    assert "synthetic-key" not in repr(result)
    assert key["n"] not in repr(result)


def test_rotation_and_serialization_remain_distinct(key):
    other = RSAAlgorithm.to_jwk(
        rsa.generate_private_key(public_exponent=65537, key_size=2048).public_key(),
        as_dict=True,
    ) | {"kid": "rotated"}
    before = _prepare([key])
    after = _prepare([other, key])
    rotated = _prepare([other, key], kid="rotated")
    assert before.selected_key_sha256 == after.selected_key_sha256
    assert before.jwks_sha256 != after.jwks_sha256
    assert rotated.selected_key_sha256 != before.selected_key_sha256
    assert rotated.jwks_sha256 == after.jwks_sha256


@pytest.mark.parametrize("change", [
    {"issuer": "https://invalid.example"},
    {"jwks_uri": "https://invalid.example"},
    {"id_token_signing_alg_values_supported": "RS256"},
    {"id_token_signing_alg_values_supported": ["ES256"]},
    {"id_token_signing_alg_values_supported": ["RS256", 1]},
])
def test_discovery_mismatch(key, change):
    with pytest.raises(DataError):
        _prepare([key], discovery=DISCOVERY | change)


@pytest.mark.parametrize("change", [
    {"kty": "EC"}, {"alg": "HS256"}, {"use": "enc"},
    {"key_ops": ["sign"]}, {"d": "private"}, {"n": "AAE"},
    {"n": "a==="}, {"e": "Ag"}, {"e": "Aw=="}, {"e": "ABED"},
    {"n": urlsafe_b64encode(b"\x01" * 128).decode().rstrip("=")},
])
def test_bad_selected_key(key, change):
    with pytest.raises(DataError):
        _prepare([key | change])


def test_duplicate_kids_and_missing_key(key):
    for keys, kid in (([key, key], key["kid"]), ([key, key | {"kty": "EC"}], key["kid"]),
                      ([key], "missing"), ([], key["kid"]), ([key] * 41, key["kid"]),
                      ([key, {"kid": "other", "k": "secret"}], key["kid"])):
        with pytest.raises(DataError):
            _prepare(keys, kid=kid)


@pytest.mark.parametrize("raw", [
    b'{"issuer":"a","issuer":"b"}', b'{"extra":NaN}', b"[]", b"\xff",
    b" " * 16001, b"[" * 2000 + b"]" * 2000,
])
def test_invalid_json_is_refused(key, raw):
    with pytest.raises(DataError):
        prepare_untrusted_issuer_archive(raw, _raw({"keys": [key]}), key["kid"], NOW)


def test_nested_duplicate_key_and_naive_or_non_utc_clock(key):
    raw = b'{"keys":[{"kid":"x","kid":"y"}]}'
    with pytest.raises(DataError):
        prepare_untrusted_issuer_archive(_raw(DISCOVERY), raw, key["kid"], NOW)
    for clock in (NOW.replace(tzinfo=None), NOW.astimezone(timezone(timedelta(hours=1)))):
        with pytest.raises(DataError):
            _prepare([key], at=clock)

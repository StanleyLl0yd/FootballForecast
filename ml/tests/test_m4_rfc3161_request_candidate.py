"""Synthetic request encoding only; no TSA response or network."""
from hashlib import sha256

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_historical_receipt_candidate import (
    proposed_archiver_statement,
)
from football_forecast.evaluation.m4_rfc3161_request_candidate import (
    prepare_untrusted_timestamp_request,
)

NONCE = bytes.fromhex("80" + "12" * 15)


def _inputs(record="a" * 64):
    key = Ed25519PrivateKey.from_private_bytes(b"\x31" * 32)
    public = key.public_key().public_bytes_raw()
    statement = proposed_archiver_statement(record, "synthetic-archiver", public)
    return record, "synthetic-archiver", public, key.sign(statement)


def _request(inputs=None, **changes):
    return prepare_untrusted_timestamp_request(
        *(_inputs() if inputs is None else inputs),
        **({"policy_oid": "1.2.3.4", "nonce": NONCE} | changes),
    )


def test_request_exact_der_and_complete_signed_assertion_imprint():
    record, identity, public, signature = _inputs()
    statement = proposed_archiver_statement(record, identity, public)
    expected = sha256(
        b"ff-m4-a6-rfc3161-archive-imprint-v1\x00"
        + len(statement).to_bytes(4, "big") + statement + signature
    ).digest()
    request = _request()
    expected_der = (
        bytes.fromhex("304f020101302f300b06096086480165030402010420")
        + expected + bytes.fromhex("06032a0304021100") + NONCE
        + bytes.fromhex("0101ff")
    )
    assert request.request_der == expected_der
    assert request.message_imprint_sha256 == expected.hex()
    assert request.request_sha256 == sha256(expected_der).hexdigest()
    assert request == _request()
    assert signature.hex() not in request.request_der.hex()
    assert statement not in request.request_der
    assert repr(NONCE) not in repr(request)
    assert repr(expected_der) not in repr(request)
    for flag in (
        "tsa_approved", "timestamp_requested", "timestamp_verified",
        "archive_anchored", "historical_receipt_verified", "issuer_authenticated",
        "original_verification_attested", "kdk_clearance_attested",
        "settlement_authorized", "scoring_authorized", "model_approved",
        "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(request, flag) is False


def test_nonce_and_policy_change_request_not_imprint():
    original = _request()
    changed = _request(nonce=b"\x00" * 15 + b"\x01", policy_oid="2.999.3")
    assert original.request_sha256 != changed.request_sha256
    assert original.message_imprint_sha256 == changed.message_imprint_sha256
    assert changed.request_der.endswith(bytes.fromhex("06038837030201010101ff"))
    other = _request(_inputs("b" * 64))
    assert other.message_imprint_sha256 != original.message_imprint_sha256


def test_long_form_der_length_is_minimal():
    request = _request(policy_oid="2." + ".".join(["4294967295"] * 11))
    assert request.request_der[:2] == b"\x30\x81"
    assert request.request_der[2] == len(request.request_der) - 3


@pytest.mark.parametrize("policy", [
    None, "", "1", "3.1", "1.40", "2.01", "2.-1", "2.1\n", "２.1",
    "2.4294967296", "2." + "1." * 16 + "1",
])
def test_refuse_noncanonical_or_out_of_profile_policy(policy):
    with pytest.raises(DataError):
        _request(policy_oid=policy)


@pytest.mark.parametrize("nonce", [None, b"", b"\x00" * 16, b"x" * 15, b"x" * 17, 1])
def test_refuse_invalid_nonce(nonce):
    with pytest.raises(DataError):
        _request(nonce=nonce)


def test_refuse_substituted_archive_assertion_or_signature():
    record, identity, public, signature = _inputs()
    for inputs in (
        ("b" * 64, identity, public, signature),
        (record, "other-archiver", public, signature),
        (record, identity, public, bytes([signature[0] ^ 1]) + signature[1:]),
        (record, identity, public, b""),
        (record, identity, b"\x01" + b"\x00" * 31, signature),
    ):
        with pytest.raises(DataError):
            _request(inputs)

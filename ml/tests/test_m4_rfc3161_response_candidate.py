"""Synthetic framing and claim tests; fake CMS is intentionally NOT verified."""
from base64 import b64decode
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from football_forecast.data.contracts import DataError
from football_forecast.evaluation.m4_historical_receipt_candidate import (
    proposed_archiver_statement,
)
from football_forecast.evaluation.m4_rfc3161_request_candidate import (
    prepare_untrusted_timestamp_request,
)
from football_forecast.evaluation.m4_rfc3161_response_candidate import (
    inspect_untrusted_timestamp_response,
)

NONCE = bytes.fromhex("80" + "12" * 15)
POLICY = bytes.fromhex("06032a0304")
ALGORITHM = bytes.fromhex("300b0609608648016503040201")
SIGNED_DATA = bytes.fromhex("06092a864886f70d010702")
TST_INFO = bytes.fromhex("060b2a864886f70d0109100104")


def _tlv(tag, body):
    size = len(body)
    raw = size.to_bytes(max(1, (size.bit_length() + 7) // 8), "big")
    length = bytes([size]) if size < 128 else bytes([128 | len(raw)]) + raw
    return bytes([tag]) + length + body


def _seq(*values):
    return _tlv(0x30, b"".join(values))


def _int(value, tag=2):
    raw = value.to_bytes(max(1, (value.bit_length() + 7) // 8), "big")
    return _tlv(tag, (b"\x00" if raw[0] & 128 else b"") + raw)


def _inputs():
    record = "a" * 64
    key = Ed25519PrivateKey.from_private_bytes(b"\x31" * 32)
    public = key.public_key().public_bytes_raw()
    identity = "synthetic-archiver"
    signature = key.sign(proposed_archiver_statement(record, identity, public))
    args = (record, identity, public, signature)
    request = prepare_untrusted_timestamp_request(*args, policy_oid="1.2.3.4", nonce=NONCE)
    return args, request


def _info(request, **changes):
    fields = {
        "version": _int(1),
        "policy": POLICY,
        "imprint": _seq(ALGORITHM, _tlv(4, bytes.fromhex(request.message_imprint_sha256))),
        "serial": _int(123),
        "time": _tlv(0x18, b"20261130123456.123456Z"),
        "accuracy": _seq(_int(1), _int(250, 0x80), _int(10, 0x81)),
        "ordering": b"",
        "nonce": _int(int.from_bytes(NONCE, "big")),
        "extra": b"",
    } | changes
    return _seq(*fields.values())


def _response(info, **changes):
    fields = {
        "status": _seq(_int(0)),
        "type": SIGNED_DATA,
        "version": _int(3),
        "digests": _tlv(0x31, ALGORITHM),
        "encap": _seq(TST_INFO, _tlv(0xa0, _tlv(4, info))),
        "certs": _tlv(0xa0, _seq(_int(1))),  # Not an X.509 certificate.
        "signers": _tlv(0x31, _seq(_int(1))),  # Not a real signer.
        "signed_extra": b"",
        "token_extra": b"",
        "response_extra": b"",
    } | changes
    signed = _seq(*(fields[k] for k in (
        "version", "digests", "encap", "certs", "signers", "signed_extra",
    )))
    token = _seq(fields["type"], _tlv(0xa0, signed), fields["token_extra"])
    return _seq(fields["status"], token, fields["response_extra"])


def _inspect(response=None, request_der=None, **changes):
    args, request = _inputs()
    return inspect_untrusted_timestamp_response(
        _response(_info(request)) if response is None else response,
        request.request_der if request_der is None else request_der,
        *args, **({"policy_oid": "1.2.3.4", "nonce": NONCE} | changes),
    )


def test_matching_claims_are_still_not_trusted():
    _, request = _inputs()
    info = _info(request)
    response = _response(info)
    result = _inspect(response)
    assert result.response_der == response
    assert result.response_sha256 == sha256(response).hexdigest()
    assert result.tst_info_sha256 == sha256(info).hexdigest()
    assert result.request_sha256 == request.request_sha256
    assert result.claimed_policy_oid == "1.2.3.4"
    assert result.claimed_serial == 123
    assert result.claimed_gen_time == datetime(2026, 11, 30, 12, 34, 56, 123456, tzinfo=UTC)
    assert result.claimed_accuracy == timedelta(seconds=1, milliseconds=250, microseconds=10)
    assert result.claimed_earliest == result.claimed_gen_time - result.claimed_accuracy
    assert result.claimed_latest == result.claimed_gen_time + result.claimed_accuracy
    assert repr(response) not in repr(result)
    for flag in (
        "tsa_approved", "timestamp_requested", "timestamp_verified",
        "archive_anchored", "historical_receipt_verified", "issuer_authenticated",
        "original_verification_attested", "kdk_clearance_attested",
        "settlement_authorized", "scoring_authorized", "model_approved",
        "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(result, flag) is False


def test_reject_trailing_truncated_indefinite_or_nonminimal_outer_frame():
    _, request = _inputs()
    response = _response(_info(request))
    assert response[1] == 0x81
    for bad in (
        response + b"\x00", response[:-1], response[:1] + b"\x80" + response[3:] + b"\x00\x00",
        response[:1] + b"\x82\x00" + response[2:], b"", b"x" * (128 * 1024 + 1),
        bytearray(response),
    ):
        with pytest.raises(DataError):
            _inspect(bad)


@pytest.mark.parametrize("changes", [
    {"status": _seq(_int(1))},
    {"status": _seq(_int(2))},
    {"status": _seq(_int(0), _seq(_tlv(12, b"extra")))},
    {"type": TST_INFO},
    {"version": _int(1)},
    {"digests": _tlv(0x31, ALGORITHM + ALGORITHM)},
    {"encap": _seq(TST_INFO)},
    {"certs": _tlv(0xa0, b"")},
    {"signers": _tlv(0x31, b"")},
    {"signers": _tlv(0x31, _seq(_int(1)) * 2)},
    {"signed_extra": b"\x05\x00"},
    {"token_extra": b"\x05\x00"},
    {"response_extra": b"\x05\x00"},
])
def test_reject_out_of_profile_envelope(changes):
    _, request = _inputs()
    with pytest.raises(DataError):
        _inspect(_response(_info(request), **changes))


@pytest.mark.parametrize("changes", [
    {"version": _int(2)},
    {"policy": bytes.fromhex("06032a0305")},
    {"imprint": _seq(ALGORITHM, _tlv(4, b"x" * 32))},
    {"imprint": _seq(ALGORITHM, _tlv(4, b"x" * 31))},
    {"serial": _int(0)},
    {"serial": _int(1 << 160)},
    {"serial": bytes.fromhex("02020001")},
    {"serial": bytes.fromhex("0201ff")},
    {"time": _tlv(0x18, b"20261130123456.123450Z")},
    {"time": _tlv(0x18, b"20261130123456.1234567Z")},
    {"time": _tlv(0x18, b"20260230123456Z")},
    {"time": _tlv(0x18, b"20261130123456+0000")},
    {"time": _tlv(0x18, b"00010101000000Z")},
    {"accuracy": b""},
    {"accuracy": _seq()},
    {"accuracy": _seq(_int(86401))},
    {"accuracy": _seq(_int(0, 0x80))},
    {"accuracy": _seq(_int(1000, 0x81))},
    {"accuracy": _seq(_int(1, 0x81), _int(1, 0x80))},
    {"ordering": b"\x01\x01\x00"},
    {"nonce": b""},
    {"nonce": _int(1)},
    {"extra": b"\x05\x00"},
])
def test_reject_out_of_profile_or_mismatched_tst_info(changes):
    _, request = _inputs()
    with pytest.raises(DataError):
        _inspect(_response(_info(request, **changes)))


def test_reject_tst_info_trailing_and_substituted_request():
    _, request = _inputs()
    response = _response(_info(request))
    with pytest.raises(DataError):
        _inspect(_response(_info(request) + b"\x00"))
    with pytest.raises(DataError):
        _inspect(response, request.request_der + b"\x00")
    with pytest.raises(DataError):
        _inspect(response, nonce=b"\x01" * 16)
    with pytest.raises(DataError):
        _inspect(response, policy_oid="1.2.3.5")


def test_whole_seconds_and_maximum_positive_serial():
    _, request = _inputs()
    result = _inspect(_response(_info(
        request, time=_tlv(0x18, b"20261130123456Z"),
        serial=_int((1 << 160) - 1), accuracy=_seq(_int(1, 0x81)),
        ordering=b"\x01\x01\xff",
    )))
    assert result.claimed_serial == (1 << 160) - 1
    assert result.claimed_gen_time.microsecond == 0
    assert result.claimed_accuracy == timedelta(microseconds=1)


def test_independent_openssl_synthetic_response_vector():
    # OpenSSL 3.5.5, throwaway self-signed synthetic TSA, certReq TRUE,
    # explicit accuracy, tsa_name=no. Not a real service or approved trust root.
    _, request = _inputs()
    response = b64decode(b"".join(
        (Path(__file__).parent / "fixtures" / "m4_rfc3161_synthetic_response.b64")
        .read_bytes().split()
    ), validate=True)
    assert request.request_sha256 == (
        "7c721f66f3591725aa35f0742a9d7fcdca65bf80dd7ce5716ebd1690e11bcfaf"
    )
    result = _inspect(response)
    assert result.response_sha256 == (
        "631bec0645e7c4ebef98dcd0087ae54b45238be2be9cf6f5a8b9c7f570306d6b"
    )
    assert result.claimed_serial == 3
    assert result.claimed_gen_time == datetime(2026, 11, 30, 14, 13, 12, 247234, tzinfo=UTC)
    assert result.claimed_accuracy == timedelta(seconds=1, milliseconds=250, microseconds=10)
    assert result.timestamp_verified is False
    # OpenSSL ts -verify accepted the trailing byte; our framing refuses it.
    with pytest.raises(DataError):
        _inspect(response + b"\x00")
    # OpenSSL rejected the changed signature. This claim-only parser still
    # cannot verify the opaque signature: demonstrate that boundary explicitly.
    changed = _inspect(response[:-1] + bytes([response[-1] ^ 1]))
    assert changed.response_sha256 != result.response_sha256
    assert changed.tst_info_sha256 == result.tst_info_sha256
    assert changed.timestamp_verified is False
    assert changed.archive_anchored is False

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


# CMS candidate: independently generated OpenSSL fixture plus freshly signed
# malformed/valid synthetic variants. All signing keys are test-only in memory.
def _inspect_cms(response, request_der=None, **changes):
    from football_forecast.evaluation.m4_rfc3161_cms_candidate import (
        inspect_untrusted_timestamp_cms,
    )
    args, request = _inputs()
    return inspect_untrusted_timestamp_cms(
        response, request.request_der if request_der is None else request_der,
        *args, **({"policy_oid": "1.2.3.4", "nonce": NONCE} | changes),
    )


def test_cms_independent_openssl_vector_and_authority_denial():
    response = b64decode(b"".join(
        (Path(__file__).parent / "fixtures" / "m4_rfc3161_synthetic_response.b64")
        .read_bytes().split()
    ), validate=True)
    candidate = _inspect_cms(response)
    assert candidate.cms_signature_matches_embedded_certificate is True
    assert candidate.signer_certificate_sha256 == sha256(
        candidate.signer_certificate_der,
    ).hexdigest()
    assert candidate.tst_info_sha256 == _inspect(response).tst_info_sha256
    for name in (
        "tsa_approved", "timestamp_requested", "timestamp_verified",
        "archive_anchored", "historical_receipt_verified", "issuer_authenticated",
        "original_verification_attested", "kdk_clearance_attested",
        "settlement_authorized", "scoring_authorized", "model_approved",
        "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(candidate, name) is False
    assert repr(candidate.signer_certificate_der) not in repr(candidate)
    for bad in (response + b"\x00", response[:-1] + bytes([response[-1] ^ 1])):
        with pytest.raises(DataError):
            _inspect_cms(bad)


@pytest.fixture(scope="module")
def cms_key_cert():
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Synthetic CMS candidate")])
    cert = (
        x509.CertificateBuilder().subject_name(name).issuer_name(name)
        .public_key(key.public_key()).serial_number(42)
        .not_valid_before(datetime(2026, 11, 1, tzinfo=UTC))
        .not_valid_after(datetime(2026, 12, 1, tzinfo=UTC))
        .sign(key, hashes.SHA256())
    )
    return key, cert.public_bytes(serialization.Encoding.DER), name.public_bytes()


def _signed_cms_response(cms_key_cert, change=None):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding

    key, cert, issuer = cms_key_cert
    _, request = _inputs()
    info = _info(request)
    content_oid = bytes.fromhex("06092a864886f70d010903")
    digest_oid = bytes.fromhex("06092a864886f70d010904")
    signing_time_oid = bytes.fromhex("06092a864886f70d010905")
    ess_oid = bytes.fromhex("060b2a864886f70d010910022f")
    cert_hash = sha256(cert).digest()
    cert_serial = _int(42)
    ess_serial = _int(43 if change == "ess_serial" else 42)
    ess_issuer = _seq(_tlv(0xa4, issuer))
    ess_identity = _seq(ess_issuer, ess_serial)
    if change == "ess_multiple_names":
        ess_identity = _seq(_seq(_tlv(0xa4, issuer), _tlv(0xa4, issuer)), ess_serial)
    if change == "ess_omitted_issuer":
        ess_identity = b""
    if change == "ess_hash":
        cert_hash = b"x" * 32
    ess = _seq(_tlv(4, cert_hash), ess_identity)
    if change == "ess_explicit_default":
        ess = _seq(ALGORITHM, _tlv(4, cert_hash), ess_identity)
    ess_value = _seq(_seq(ess, ess if change == "ess_multiple" else b""))

    def attr(oid, value):
        return _seq(oid, _tlv(0x31, value))

    digest_value = _tlv(4, b"x" * 32 if change == "digest" else sha256(info).digest())
    attrs = [
        attr(content_oid, SIGNED_DATA if change == "content_type" else TST_INFO),
        attr(digest_oid, digest_value + (digest_value if change == "multi_value" else b"")),
        attr(ess_oid, ess_value),
    ]
    if change == "duplicate":
        attrs.append(attr(digest_oid, digest_value))
    if change == "missing":
        attrs.pop()
    if change == "unknown":
        attrs.append(attr(bytes.fromhex("06032a0304"), _tlv(4, b"x")))
    if change == "signing_time":
        attrs.append(attr(signing_time_oid, _tlv(0x17, b"261130123456Z")))
    if change == "bad_signing_time":
        attrs.append(attr(signing_time_oid, _tlv(0x17, b"261131123456Z")))
    attrs.sort(reverse=change == "order")
    body = b"".join(attrs)
    signature = key.sign(
        _tlv(0xa0 if change == "implicit_signature" else 0x31, body),
        padding.PKCS1v15(), hashes.SHA256(),
    )
    if change == "signature":
        signature = signature[:-1] + bytes([signature[-1] ^ 1])
    alg = bytes.fromhex("300d06092a864886f70d0101010500")
    if change == "signature_algorithm":
        alg = bytes.fromhex("300d06092a864886f70d0101050500")
    if change == "sid_serial":
        cert_serial = _int(43)
    if change == "sid_issuer":
        issuer = _seq()
    signer = _seq(
        _int(2 if change == "version" else 1), _seq(issuer, cert_serial),
        ALGORITHM, _tlv(0xa0, body), alg, _tlv(4, signature),
        _tlv(0xa1, b"") if change == "unsigned" else b"",
    )
    certs = cert * 2 if change == "duplicate_certificate" else cert
    if change == "fake_certificate":
        certs = _seq(_int(1))
    return _response(info, certs=_tlv(0xa0, certs), signers=_tlv(0x31, signer))


@pytest.mark.parametrize("change", [None, "ess_omitted_issuer", "signing_time"])
def test_cms_synthetic_signature_with_optional_issuer_and_time(cms_key_cert, change):
    result = _inspect_cms(_signed_cms_response(cms_key_cert, change))
    assert result.cms_signature_matches_embedded_certificate is True
    assert result.signer_certificate_der == cms_key_cert[1]
    # The self-signed certificate has no timestamping EKU; still no trust.
    assert result.timestamp_verified is False
    assert result.tsa_approved is False
    assert result.issuer_authenticated is False


@pytest.mark.parametrize("change", [
    "digest", "content_type", "multi_value", "duplicate", "missing", "unknown",
    "order", "ess_hash", "ess_serial", "ess_multiple_names",
    "ess_explicit_default", "ess_multiple", "bad_signing_time", "implicit_signature",
    "signature", "signature_algorithm", "sid_serial", "sid_issuer", "version",
    "unsigned", "duplicate_certificate", "fake_certificate",
])
def test_cms_rejects_signed_or_structural_mismatches(cms_key_cert, change):
    with pytest.raises(DataError):
        _inspect_cms(_signed_cms_response(cms_key_cert, change))


def test_cms_rechecks_original_request_and_refuses_opaque_bodies(cms_key_cert):
    _, request = _inputs()
    response = _signed_cms_response(cms_key_cert)
    for bad_request in (request.request_der + b"\x00", b""):
        with pytest.raises(DataError):
            _inspect_cms(response, bad_request)
    with pytest.raises(DataError):
        _inspect_cms(response, nonce=b"\x01" * 16)
    with pytest.raises(DataError):
        _inspect_cms(_response(_info(request)))


# The direct-issuer candidate remains untrusted even with valid synthetic PKI.
def _direct_issuer_material_with_key(change=None):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    root_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    leaf_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    root_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Synthetic direct CA")])
    leaf_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Synthetic TSA")])
    start = datetime(2026, 11, 1, tzinfo=UTC)
    end = datetime(2026, 12, 1, tzinfo=UTC)

    def usage(*, root):
        return x509.KeyUsage(
            digital_signature=not root, content_commitment=False,
            key_encipherment=False, data_encipherment=False, key_agreement=False,
            key_cert_sign=root and change != "ca_usage",
            crl_sign=root and change != "ca_crl_usage",
            encipher_only=False, decipher_only=False,
        )

    root = (
        x509.CertificateBuilder().subject_name(root_name).issuer_name(root_name)
        .public_key(root_key.public_key()).serial_number(41)
        .not_valid_before(start).not_valid_after(end)
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(usage(root=True), critical=True)
        .sign(root_key, hashes.SHA256())
    )
    leaf = (
        x509.CertificateBuilder().subject_name(leaf_name).issuer_name(root_name)
        .public_key(leaf_key.public_key()).serial_number(42)
        .not_valid_before(start)
        .not_valid_after(
            datetime(2026, 11, 30, 12, 34, 57, tzinfo=UTC)
            if change == "partial_interval" else end
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(usage(root=False), critical=True)
    )
    if change != "missing_eku":
        purposes = [ExtendedKeyUsageOID.TIME_STAMPING]
        if change == "extra_eku":
            purposes.append(ExtendedKeyUsageOID.SERVER_AUTH)
        leaf = leaf.add_extension(
            x509.ExtendedKeyUsage(purposes), critical=change != "noncritical_eku",
        )
    if change == "unknown_extension":
        leaf = leaf.add_extension(
            x509.UnrecognizedExtension(x509.ObjectIdentifier("1.2.3.5"), b"\x05\x00"),
            critical=False,
        )
    leaf = leaf.sign(leaf_key if change == "bad_issuer_signature" else root_key, hashes.SHA256())
    response = _signed_cms_response((
        leaf_key, leaf.public_bytes(serialization.Encoding.DER), root_name.public_bytes(),
    ))
    return response, root.public_bytes(serialization.Encoding.DER), root_key


def _direct_issuer_material(change=None):
    response, root, _ = _direct_issuer_material_with_key(change)
    return response, root


def _inspect_direct_issuer(material, **changes):
    from football_forecast.evaluation.m4_rfc3161_direct_issuer_candidate import (
        inspect_untrusted_timestamp_direct_issuer,
    )
    response, root = material
    args, request = _inputs()
    options = {
        "policy_oid": "1.2.3.4", "nonce": NONCE,
        "supplied_root_der": root, "supplied_root_sha256": sha256(root).hexdigest(),
        "claimed_pin_start": datetime(2026, 11, 1, tzinfo=UTC),
        "claimed_pin_end": datetime(2026, 12, 1, tzinfo=UTC),
    } | changes
    return inspect_untrusted_timestamp_direct_issuer(
        response, request.request_der, *args, **options,
    )


@pytest.fixture(scope="module")
def direct_issuer_material():
    return _direct_issuer_material()


def test_direct_issuer_candidate_preserves_all_authority_denials(direct_issuer_material):
    result = _inspect_direct_issuer(direct_issuer_material)
    assert result.direct_issuer_profile_matches is True
    assert result.cms_signature_matches_embedded_certificate is True
    assert result.supplied_root_sha256 == sha256(direct_issuer_material[1]).hexdigest()
    for flag in (
        "historical_trust_verified", "revocation_verified",
        "tsa_approved", "timestamp_requested", "timestamp_verified",
        "archive_anchored", "historical_receipt_verified", "issuer_authenticated",
        "original_verification_attested", "kdk_clearance_attested",
        "settlement_authorized", "scoring_authorized", "model_approved",
        "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(result, flag) is False


@pytest.mark.parametrize("change", [
    "ca_usage", "missing_eku", "extra_eku", "noncritical_eku",
    "unknown_extension", "partial_interval", "bad_issuer_signature",
])
def test_direct_issuer_rejects_signed_profile_mismatches(change):
    with pytest.raises(DataError):
        _inspect_direct_issuer(_direct_issuer_material(change))


def test_direct_issuer_rejects_wrong_pins_and_partial_windows(direct_issuer_material):
    for changes in (
        {"supplied_root_sha256": "0" * 64},
        {"supplied_root_der": direct_issuer_material[1] + b"\x00"},
        {"claimed_pin_start": datetime(2026, 11, 30, 12, 34, 56, tzinfo=UTC)},
        {"claimed_pin_end": datetime(2026, 11, 30, 12, 34, 57, tzinfo=UTC)},
        {"claimed_pin_start": datetime(2026, 11, 1)},
    ):
        with pytest.raises(DataError):
            _inspect_direct_issuer(direct_issuer_material, **changes)
    _, other_root = _direct_issuer_material()
    with pytest.raises(DataError):
        _inspect_direct_issuer(
            direct_issuer_material, supplied_root_der=other_root,
            supplied_root_sha256=sha256(other_root).hexdigest(),
        )


# All direct CRL inputs are synthetic and use in-memory keys only.
@pytest.fixture(scope="module")
def direct_crl_material():
    return _direct_issuer_material_with_key()


def _signed_crl(material, change=None):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    _, root_der, root_key = material
    root = x509.load_der_x509_certificate(root_der)
    start = datetime(2026, 11, 30, tzinfo=UTC)
    end = datetime(2026, 12, 1, tzinfo=UTC)
    if change == "partial_end":
        end = datetime(2026, 11, 30, 12, 34, 57, tzinfo=UTC)
    if change == "future_start":
        start = datetime(2026, 11, 30, 12, 34, 56, tzinfo=UTC)
    if change == "stale":
        end = datetime(2026, 11, 30, 1, tzinfo=UTC)
    if change == "wide":
        start = datetime(2026, 11, 1, tzinfo=UTC)
    if change == "outside_pin":
        start = datetime(2026, 10, 31, tzinfo=UTC)
    issuer = root.subject
    if change == "issuer":
        issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Wrong CA")])
    builder = (
        x509.CertificateRevocationListBuilder().issuer_name(issuer)
        .last_update(start).next_update(end)
    )
    if change != "missing_aki":
        aki = (
            x509.AuthorityKeyIdentifier(b"x" * 20, None, None)
            if change == "wrong_aki"
            else x509.AuthorityKeyIdentifier.from_issuer_public_key(root_key.public_key())
        )
        builder = builder.add_extension(aki, critical=change == "critical_aki")
    if change != "missing_number":
        builder = builder.add_extension(
            x509.CRLNumber(0 if change == "zero_number" else 2), critical=False,
        )
    if change == "delta":
        builder = builder.add_extension(x509.DeltaCRLIndicator(1), critical=True)
    if change == "unknown_extension":
        builder = builder.add_extension(
            x509.UnrecognizedExtension(x509.ObjectIdentifier("1.2.3.5"), b"\x05\x00"),
            critical=False,
        )
    if change in (
        "unrelated", "revoked_leaf", "revoked_root", "entry_extension",
        "duplicate_serial", "future_entry",
    ):
        serial = {"revoked_leaf": 42, "revoked_root": 41}.get(change, 99)
        entry = (
            x509.RevokedCertificateBuilder().serial_number(serial)
            .revocation_date(
                start + timedelta(seconds=1) if change == "future_entry" else start
            )
        )
        if change == "entry_extension":
            entry = entry.add_extension(
                x509.CRLReason(x509.ReasonFlags.certificate_hold), critical=False,
            )
        revoked = entry.build()
        builder = builder.add_revoked_certificate(revoked)
        if change == "duplicate_serial":
            builder = builder.add_revoked_certificate(revoked)
    key = (
        rsa.generate_private_key(public_exponent=65537, key_size=2048)
        if change == "wrong_signature" else root_key
    )
    algorithm = hashes.SHA384() if change == "wrong_algorithm" else hashes.SHA256()
    return builder.sign(key, algorithm).public_bytes(serialization.Encoding.DER)


def _inspect_crl(material, crl, **changes):
    from football_forecast.evaluation.m4_rfc3161_crl_candidate import (
        inspect_untrusted_timestamp_crl,
    )

    response, root, _ = material
    args, request = _inputs()
    options = {
        "policy_oid": "1.2.3.4", "nonce": NONCE,
        "supplied_root_der": root, "supplied_root_sha256": sha256(root).hexdigest(),
        "claimed_pin_start": datetime(2026, 11, 1, tzinfo=UTC),
        "claimed_pin_end": datetime(2026, 12, 1, tzinfo=UTC),
        "supplied_crl_der": crl, "supplied_crl_sha256": sha256(crl).hexdigest(),
    } | changes
    return inspect_untrusted_timestamp_crl(response, request.request_der, *args, **options)


@pytest.mark.parametrize("change", [None, "unrelated"])
def test_crl_candidate_only_no_historical_trust(direct_crl_material, change):
    crl = _signed_crl(direct_crl_material, change)
    result = _inspect_crl(direct_crl_material, crl)
    assert result.leaf_serial_absent_from_supplied_crl is True
    assert result.direct_issuer_profile_matches is True
    assert result.supplied_crl_sha256 == sha256(crl).hexdigest()
    assert result.claimed_crl_number == 2
    assert result.claimed_crl_this_update == datetime(2026, 11, 30, tzinfo=UTC)
    assert result.claimed_crl_next_update == datetime(2026, 12, 1, tzinfo=UTC)
    for flag in (
        "historical_trust_verified", "revocation_verified",
        "tsa_approved", "timestamp_requested", "timestamp_verified",
        "archive_anchored", "historical_receipt_verified", "issuer_authenticated",
        "original_verification_attested", "kdk_clearance_attested",
        "settlement_authorized", "scoring_authorized", "model_approved",
        "publication_authorized", "holdout_2025_26_read",
    ):
        assert getattr(result, flag) is False


@pytest.mark.parametrize("change", [
    "partial_end", "future_start", "stale", "wide", "outside_pin", "issuer",
    "missing_aki", "wrong_aki", "critical_aki", "missing_number", "zero_number",
    "delta", "unknown_extension", "revoked_leaf", "revoked_root",
    "entry_extension", "duplicate_serial", "future_entry",
    "wrong_signature", "wrong_algorithm",
])
def test_crl_candidate_refuses_unsupported_signed_evidence(direct_crl_material, change):
    with pytest.raises(DataError):
        _inspect_crl(direct_crl_material, _signed_crl(direct_crl_material, change))


def test_crl_candidate_requires_issuer_crl_sign_usage():
    material = _direct_issuer_material_with_key("ca_crl_usage")
    with pytest.raises(DataError):
        _inspect_crl(material, _signed_crl(material))


def test_crl_candidate_rejects_digest_and_framing(direct_crl_material):
    crl = _signed_crl(direct_crl_material)
    with pytest.raises(DataError):
        _inspect_crl(direct_crl_material, crl, supplied_crl_sha256="0" * 64)
    for bad in (crl + b"\x00", crl[:-1], b"", b"x" * (128 * 1024 + 1)):
        with pytest.raises(DataError):
            _inspect_crl(direct_crl_material, bad)

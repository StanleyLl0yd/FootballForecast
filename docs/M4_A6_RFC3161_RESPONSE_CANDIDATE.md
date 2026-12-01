# M4-A6 RFC 3161 response claims candidate (offline only)

References: [RFC 3161](https://www.rfc-editor.org/rfc/rfc3161.html),
[RFC 5652](https://www.rfc-editor.org/rfc/rfc5652.html),
[RFC 5754](https://www.rfc-editor.org/rfc/rfc5754.html),
[RFC 5816](https://www.rfc-editor.org/rfc/rfc5816.html).

A restricted offline inspection step rebuilds the exact signed archive
request from its original inputs, checks its retained bytes, and then
compares policy, SHA-256 imprint and nonce with the embedded TSTInfo.
The entire response, traversed CMS containers and TSTInfo must consume
their exact boundaries using minimal definite lengths. Trailing bytes,
indefinite or nonminimal lengths, mismatched claims and unknown fields
in the traversed profile are refused. The exact response is retained in
the returned in-memory candidate alongside request/response/TSTInfo hashes.

This deliberately narrow profile accepts granted status (0) without
optional status fields, SignedData v3, one SHA-256 digest algorithm,
encapsulated TSTInfo, one to eight ordinary certificate containers and
one signer container. SHA-256 parameters may be absent or NULL. CRLs,
other CMS variants, TSA names and TSTInfo extensions are out of scope.
The certificate and SignerInfo bodies are **opaque**: their internal DER,
semantics and signatures are NOT validated by this code. This is not a
general DER validator and cannot be used to approve a timestamp.

A positive serial up to 160 bits, canonical UTC GeneralizedTime with at
most six fractional digits, explicit positive accuracy and exact nonce
are required. The parser bounds seconds of accuracy to 86400 as a resource
and profile restriction, not an accepted accuracy policy. Milliseconds
and microseconds are restricted to 1–999 when present. The claimed
inclusive interval is genTime minus/plus claimed accuracy; overflow and
nonrepresentable dates are refused. No wall clock or JWT validity decision
is made. All returned times are **untrusted claims**.

Synthetic tests intentionally use fake certificate and signer bodies to
demonstrate that structural matches are not cryptographic proof. No TSA
endpoint, network, dependency, trust root or operational authority is
introduced. A separately reviewed verifier must enforce CMS signature,
signed attributes and ESSCertIDv2, isolated historical trust, critical
exclusive timestamping EKU, revocation, approved policy/accuracy and
full interval validity before any receipt verification. No OpenSSL
dependency is selected here. All authority flags remain false; no KDK v1
clearance, live migration/write, settlement, scoring, publication or
holdout access. A6–A8 remain OPEN.

## Independent synthetic interoperability vector

The test-only base64 fixture is a real DER response generated locally by
OpenSSL 3.5.5 from the deterministic synthetic archive assertion used in
the tests. It includes a throwaway self-signed certificate with critical
timestamping EKU, SHA-256 ESSCertIDv2, explicit accuracy, and no TSA name.
No private key or production evidence is retained. OpenSSL verified the
original response using only that test certificate, rejected a changed
signature byte, but accepted an appended byte. Our candidate must reject
the appended byte while never claiming cryptographic verification even
for the original or the signature-modified response. The fixed fixture
requires no OpenSSL binary at runtime or test time.

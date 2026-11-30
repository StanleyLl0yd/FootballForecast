# M4-A6 RFC 3161 request candidate (offline only)

References: [RFC 3161](https://www.rfc-editor.org/rfc/rfc3161.html),
[RFC 5816](https://www.rfc-editor.org/rfc/rfc5816.html), and
[RFC 5754](https://www.rfc-editor.org/rfc/rfc5754.html).

The proposed narrow request encoder prepares a DER TimeStampReq v1 with
SHA-256 (absent parameters), an explicitly supplied policy OID, a supplied
16-byte nonzero nonce and certReq TRUE. It first rebuilds the exact proposed
archive assertion and checks the Ed25519 signature against the supplied
unapproved public key. The imprint is SHA-256 of the fixed domain label
`ff-m4-a6-rfc3161-archive-imprint-v1` plus a zero byte, four-byte big-endian
statement length, exact statement bytes and exact 64-byte signature. This is
a new candidate imprint format, not a change to the existing dual-authority
profile or the frozen v1 JWT policy. The DER contains only the imprint,
policy, nonce and request fields; no JWT, body, manifest or archive signature.
Retain exact request bytes and nonce for any future verification.

The limited encoder refuses out-of-profile OIDs, invalid signature lengths,
invalid keys/signatures and invalid nonce representations. Caller-provided
policy syntax does not constitute policy approval. A future protected caller
must generate a fresh CSPRNG nonce for each request and enforce unique
request/response linkage. No endpoint, actual request, response parsing,
clock, trusted root, provider selection, dependency addition or persistence
is introduced.

Before an operational profile, independently review TSA service terms,
privacy, policy OID, trust roots, revocation and accuracy. Verify exact
response status, imprint and nonce, policy, CMS/ESSCertID(v2), certificate
chain and exclusive critical timestamping EKU. Retain the exact response
and historical trust material. Bound the full timestamp accuracy interval
against all JWT validity and observation/anchor freshness constraints.
Do not trust response-supplied roots or merely parse CMS as verification.
No authority flags may become true in this candidate type. No KDK v1
clearance, live migration/write, scoring, publication or holdout access.
A6–A8 remain OPEN.

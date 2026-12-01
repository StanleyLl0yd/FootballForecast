# M4-A6 restricted offline direct-issuer candidate

The previous CMS/ESSCertIDv2 candidate binds the exact embedded TSA certificate
and verifies the token signature. This increment rechecks those inputs and
tests one intentionally limited, offline direct leaf-to-root profile against
a caller-supplied exact root DER SHA-256 pin and asserted pin interval.

- Only v3 RSA 2048–4096-bit certificates, RSA/SHA-256 PKCS#1 v1.5 signatures,
  distinct keys and exact DER issuer/subject identities. The supplied root
  must be self-issued and self-signed; the TSA leaf signature must match it.
  The token may contain the leaf and optionally an exact copy of that root.
  No intermediates, automatic path building, system store or network lookup.
- Root: critical CA basic constraints and certificate-signing key usage.
  Leaf: critical non-CA basic constraints, signing key usage and critical
  sole timestamping EKU. Only these explicitly checked extensions are
  supported; other extensions (including noncritical) are refused.
- The full signed genTime +/- claimed accuracy must fit the root and leaf
  validity periods and the supplied pin interval. This is a consistency
  check, not independent evidence that the asserted time/window is correct.

The supplied pin is **not** an approved historical trust anchor. No provenance
for the root or pin window, certificate policy approval, independent TSA
identity, historical revocation status, general RFC 5280 path validation or
actual timestamp trust is established. All inherited authority flags and
historical_trust_verified / revocation_verified remain false. Synthetic
direct-issuer tests use ephemeral keys; no real root registry or certificates
are added. No source requests, live writes/migrations, clearance, settlement,
scoring, publication, or holdout access.

Next: independently controlled historical anchor/policy evidence and bounded
offline revocation material, with full-interval fail-closed checks. Extend
the certificate profile only for explicitly reviewed extensions and chain
semantics. A6–A8 remain OPEN. References: RFC 3161 and RFC 5280.

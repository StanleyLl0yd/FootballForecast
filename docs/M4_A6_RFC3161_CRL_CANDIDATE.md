# M4-A6 restricted offline direct CRL candidate

This increment rechecks the exact request, timestamp CMS and direct
leaf-to-supplied-root profile, then inspects one separately supplied CRL.
It does not establish historical revocation or trust.

- Bounded exact CRL DER (128 KiB, at most 1024 entries), caller-supplied
  SHA-256 pin, v2 with matching inner/outer RSA/SHA-256 AlgorithmIdentifiers,
  direct root signature, exact issuer name, and root cRLSign permission.
- Require a noncritical matching authority key identifier and positive CRL
  number; no delta, indirect, partitioned, scoped, or other CRL extensions.
  The AKI is a consistency check, not an authenticated key registry.
- Require thisUpdate <= claimed earliest <= claimed latest < nextUpdate.
  The update window is limited to seven days and must also fit the root
  validity period and claimed root pin interval. These are intentionally
  conservative candidate limits, not general RFC 5280 requirements.
- Reject any occurrence of the TSA leaf or root serial, duplicate serials,
  unsupported entry extensions, invalid serials and future entry dates.
  No revocation date or reason is used to override a listed serial.

The only positive revocation-related observation is that the leaf serial
is absent from this supplied, signed, restricted CRL. An old CRL may have
been superseded, its issuer may be unapproved, or later revocation evidence
may change the historical assessment. The pin and update window are not
independently authenticated, no complete archival sequence or revocation
status is established, and every authority flag remains false (including
revocation_verified and historical_trust_verified). No general path
validation, OCSP, trust-list lookup, network, real CA registry, live
migration/write, KDK clearance, settlement, scoring, publication or holdout
access. Synthetic keys are generated in memory only.

References: RFC 5280 sections 5 and 6.3; RFC 3161.
Next: independently controlled historical anchor/policy and revocation
archive evidence; do not promote a caller-controlled assertion. A6–A8 OPEN.

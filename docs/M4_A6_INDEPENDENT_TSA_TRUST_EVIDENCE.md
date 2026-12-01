# M4-A6 independent TSA trust evidence — source review (2026-12-01)

Status: proposal, not a trust registry or an authority decision. Public
documentation was inspected; no timestamp request, certificate retrieval,
registry import, source-body request, worker dispatch or private data transfer.
No authority is selected or approved. M4 remains 5/8; A6–A8 OPEN.

## Distinguish the three independent questions

The restricted RFC 3161 candidate verifies consistency with supplied DER,
a supplied root pin/window and one supplied CRL. Neither the pin nor CRL
absence is proof of trust. Before an operational historical profile, establish
(1) authentic authority/key and effective service status from independently
controlled material, (2) permitted service use, exact token policy and
clock/accuracy obligations from versioned policy documents, and (3) bounded
historical revocation/compromise evidence. None is inferred from another.
The trusted time must cover the exact archive assertion and its signature,
not only the source bytes or unsigned record. See RFC 3161 sections 2.1,
2.4 and 4 and RFC 3628 section 7.1.2.

## Public evidence routes reviewed

| Route | Independently distributed material | Outstanding limitations |
| --- | --- | --- |
| EU/EEA qualified timestamp services | European Commission signed List of Trusted Lists (LOTL), national signed Trusted Lists, historical service statuses, signing certificate rotation through pivot LOTLs and Official Journal bootstrap. | Trust-list service identity/status is not an approval of every certificate or TSA policy OID. Need an exact timestamp service, authenticated chain and effective interval, versioned applicable policy, permitted automation/private digest use, costs, and revocation material. |
| Sigstore public timestamp authority | Public timestamp documentation, a separate TSA and TUF-distributed verification material; TUF root ceremony and threshold trust/rotation model. | The published TSA policy identifies OID 1.3.6.1.4.1.57264.2 and a binary-transparency purpose. Applicability to private sports evidence, actual deployed certificate profile, accuracy, terms, independent historical key status and complete revocation/compromise coverage remain unverified. No public log submissions. |
| Commercial TSA policy archive example | DigiCert Europe's legal repository lists Time-Stamp Policy/Practice Statement v3.1 effective 14 October 2026 and previous versions. | The existence of policy versions is not independent historical trust, proof of access rights, or a match to a particular RFC 3161 endpoint. Do not equate general code-signing timestamp service with a qualified service or assume it is free for this use. |

The EU/EEA route is the preferred *research* route for independently published
service status. Sigstore is an alternative to investigate for a low-cost
deployment. Neither is approved; no endpoint is allowlisted. Qualification
is not itself a project requirement or a substitute for the three checks.

The Trusted List Browser is useful for discovery, but its API describes
itself as statistical browsing. Do not consume a dashboard, browser API,
screenshots, an unsigned extracted JSON assertion, or a TLS connection alone
as trust proof. The Commission's DSS documentation describes authenticated
LOTL and pivot processing. The EU trust-list format was updated by Decision
(EU) 2025/2164 (current consolidated rules effective 29 April 2026).
A future implementation must support the actually applicable list format,
not assume v5. Prefer a separately reviewed, maintained, pinned validation
library/tool with tested XML signature/security controls rather than a new
handwritten XMLDSig verifier. No dependency or service is added by this review.

## Required retained evidence for a concrete profile

Before approving one authority, obtain and review:

- Fixed service identity and endpoint, independent trust bootstrap, exact
  versioned trust-list/TUF evidence bytes and hashes, signer chain or root
  metadata, relevant effective status transitions, independently authenticated
  acquisition time, and evidence of rotation, expiry and compromise handling.
  Historical metadata cannot be substituted with arbitrary current roots.
  Rollback, freeze, missing history or ambiguous status must block.
- Actual TSA signing certificate/chain, exact supported cryptographic profile
  and exclusive timestamping EKU; identify the correct service identity and
  policy OID independently of the token. Preserve applicable policy and
  practice-statement versions, bytes, hashes, effective intervals, permitted
  request volume/use, privacy and retention terms, and accuracy obligations.
  A syntactically valid OID or self-declared policy is not approval.
- Original exact request, nonce, response, record and archiver signature;
  verifiable linkage of all digests. Both ends of the claimed accuracy
  interval must meet key/service/policy status, JWT validity, original
  verification and freshness constraints.
- Authenticated applicable CRL/OCSP material and status/compromise history
  for the entire accepted chain and relevant times. A single CRL with an
  absent serial is insufficient; capture later evidence where required by
  the reviewed policy, handle supersession and retroactive compromise, and
  preserve all versions and acquisition times. Unknown completeness blocks.
- Separate project-controlled approval of the provider, evidence acquisition
  and verifier version. Keep provisioned trust outside caller-controlled
  archive/request fields. Verify all archived evidence on read against the
  approved policy; do not make a supplied manifest authoritative merely
  because it contains hashes or is signed by a supplied key.

The current candidate is deliberately limited to direct RSA/SHA-256 issuer
and restricted CRL profiles. Neither external route has been demonstrated
compatible. Review actual chain, extensions, CMS and revocation semantics
before extending any supported profile; do not relax existing checks to
fit a service. A request made now cannot prove that the original November
receipt was verified inside its original validity window.

## Fail-closed acceptance before integration

Use separately approved public documentation/metadata and synthetic negative
fixtures; only after scope approval use non-private test digests for a real
service probe. Require independent bootstrap substitution, rollback/freeze,
wrong service and policy, status transition inside the accuracy interval,
unsupported chain/algorithm, stale or incomplete revocation history,
compromise and altered archive linkage tests. Also test parser ambiguity,
XML signature wrapping, external references/entities, network isolation and
resource bounds if trust-list processing is introduced. No live verifier
expiry override; historical and live admission types stay disjoint.

Do not add another positive trust flag to synthetic evidence. Next actionable
step is to review one concrete service and its independent registry and
documented usage, then separately approve the trust profile and bounded
acquisition scope. Official result parser development remains limited to
permitted, retained bytes and pinned current-season source identities.
Protected worker, original archive retention and KDK dispositions remain
separate. No KDK v1 clearance, live writes/migration, settlement, scoring,
publication or 2025/26 holdout access.

## Public references (documentation only, reviewed 2026-12-01)

- RFC 3161: https://www.rfc-editor.org/rfc/rfc3161.html
- RFC 3628: https://www.rfc-editor.org/rfc/rfc3628.html
- EU trusted lists: https://digital-strategy.ec.europa.eu/en/policies/eu-trusted-lists
- Commission eSignature FAQ: https://ec.europa.eu/digital-building-blocks/sites/spaces/DIGITAL/pages/880312429/eSignature%2BFAQ
- LOTL pivot mechanism: https://ec.europa.eu/tools/lotl/pivot-lotl-explanation.html
- EU Trusted List Browser API description: https://eidas.ec.europa.eu/efda/swagger-ui/index.html
- Commission DSS documentation: https://ec.europa.eu/digital-building-blocks/DSS/webapp-demo/doc/dss-documentation.html
- Decision (EU) 2025/2164: https://eur-lex.europa.eu/eli/dec_impl/2025/2164/oj/eng
- Sigstore timestamps: https://docs.sigstore.dev/cosign/verifying/timestamps/
- Sigstore threat model: https://docs.sigstore.dev/about/threat-model/
- Sigstore TSA policy (mutable upstream reference, not an archived policy): https://github.com/sigstore/timestamp-authority/blob/main/docs/tsa-policy.md
- DigiCert Europe policy archive: https://www.digicert.com/legal-repository/europe

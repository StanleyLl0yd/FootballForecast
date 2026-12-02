# M4-A6 Sigstore TSA and TUF — screening (2026-12-02)

Status: **research candidate, BLOCKED for operational use**. Follow-up to
[independent TSA trust evidence](M4_A6_INDEPENDENT_TSA_TRUST_EVIDENCE.md) and
[D-Trust screening](M4_A6_DTRUST_SERVICE_SCREENING.md). Documentation and
upstream source review only. No signed trust-registry acquisition/import,
certificate retrieval, timestamp request, public-log submission, private
data transfer or worker dispatch. No provider, OID, key or endpoint approved.

## Concrete findings

| Dimension | Evidence / limitation |
| --- | --- |
| Service discovery | Sigstore documents a standalone RFC 3161 TSA [1]; its public trusted-root repository identifies the timestamp service URI [2]. The candidate locator is not a trusted endpoint. Do not query it or infer deployment identity from a documentation URL. |
| Policy scope | At upstream commit `526e9de76cded7d2fd7b3d9b21061305ea7c85b2`, policy sections 5.2–5.4 describe binary transparency and two policy identifiers: classical `1.3.6.1.4.1.57264.2`, and experimental ML-DSA `1.3.6.1.4.1.57264.2.1` [3]. Earlier indexed documentation lacked the latter. Neither identifier is approved or evidence of the actually deployed signer. The policy requires disclosure and conformance evidence. |
| Clock and historical status | The policy specifies baseline one-second-or-better accuracy and discusses UTC monitoring. Sections 7.4.8, 8 and Annex A address compromise, invalidation and long-term verification [3]. It does not by itself establish the actual endpoint's calibrated accuracy, complete revocation history or long-term status availability. |
| Independent distribution | The pinned root-signing README describes threshold-based community keyholder governance, offline signing events, online metadata renewal and promotion from preproduction to production [4]. Production TUF is a promising distribution route distinct from the TSA response, not an external regulatory attestation or proof of historical non-compromise. |
| Historical trust semantics | The pinned upstream schema [5] distinguishes certificate-chain validity from an authority's `valid_for` interval and retains previous instances; overlaps support rotation. Presence of an old entry is not proof of no later compromise. The complete historical metadata and status history have not been independently acquired or verified. |
| Terms and privacy | LF Projects Hosted Project Tools terms v1.0 (2023-02-21), sections 2 and 4, permit bounded use subject to additional requirements and disclaim confidentiality of submitted content, with broad usage rights [6]. OpenSSF distinguishes hosted-service terms from the open-source software license [7]. No TSA-specific terms superseding those conditions or expressly permitting confidential sports-evidence submissions were verified. A digest or nonce may still be sensitive. No private digest may be submitted. |
| Compatibility | The current project candidate is restricted to direct RSA/SHA-256 issuer and CRL profiles. No actual TSA chain, extensions, signing algorithm, CMS encoding, CRL/OCSP evidence or request limits were inspected. Experimental ML-DSA is unsupported; never accept either OID by prefix or automatic fallback. |
| Cost and availability | Public-good operation is documented [1, 8], but the service-specific entitlement, request-volume limits, retention, privacy and contractual availability for this use remain unconfirmed. Free software is not an unlimited hosted-service contract. Staging is not production trust. |

## Separate TUF acquisition from historical verification

If a bounded **public metadata acquisition** is separately approved, use a
reviewed, version-pinned TUF client and an independently provisioned bootstrap
root, not a root downloaded alongside an untrusted target or provided by the
archive caller. Validate the applicable TUF specification [9], including:

- Advance root versions sequentially, enforcing old and new root signature
  thresholds with unique eligible keys, expected versions, supported
  algorithms and bounded resource use. A key rotation is not a new
  unconditional bootstrap. No staging, mirror or alternative root fallback.
- Authenticate the fresh timestamp, snapshot, targets and relevant delegated
  metadata; check signatures, versions, expiry, applicable hashes/lengths and
  target selection. Persist monotonic trusted metadata state; distinguish a
  benign unchanged version from rollback/freeze, and stop on missing
  history, ambiguous provenance or failed updates. TUF metadata
  `timestamp.json` is not an RFC 3161 timestamp for an archive.
- Retain exact authenticated metadata/target bytes, verified root evolution,
  target identity and digest, verified acquisition time and approved
  client/configuration versions. Do not treat Git history, HTTP dates, a
  GitHub signature, a downloaded JSON file or a same-server hash as a
  substitute for the TUF verification chain.
- Use the exact supported TrustedRoot media type and one explicitly approved
  TSA identity/chain/profile. Check both ends of the token accuracy interval
  against authority status, chain validity and project archive constraints.
  Planned overlapping rotations may be legitimate; the actual signer must
  be bound to the approved chain, and unresolved ambiguity blocks.
- Keep two different clocks and paths: live refresh must use trusted current
  time and enforce metadata freshness; historical read verification must
  require previously authenticated and independently time-bound retained
  evidence plus applicable later status/compromise evidence. Do not run live
  TUF at an attacker-selected past time or disable expiry to accept an old
  target. A fresh acquisition cannot prove what was trusted at the original
  November receipt time.

TUF distribution alone does not establish a complete revocation/status
timeline. Require the exact certificate path, status of each applicable
certificate, authenticated revocation/compromise history and documented
semantics of retrospective invalidation, including the TSA policy's
post-expiry limits. Unknown completeness, a compromise affecting the
interval, or a gap in status evidence must block. The Sigstore threat model
describes recovery via TUF [10], not proof that every historical certificate
has a complete revocation record.

## Negative acceptance criteria (proposal only)

Before considering implementation, separately review the approved trust
bootstrap, client version and public evidence acquisition scope. Synthetic
fixtures must reject substituted bootstrap, skipped root version, repeated
signature key, wrong role or target, metadata mix-and-match, rollback/freeze,
wrong environment, unsupported schema, unsupported OID/algorithm pair,
missing authority window, mismatched signer, transition within the accuracy
interval, missing later status, compromise and altered archive linkage.
Distinguish expired metadata for **live** use from an archived authenticated
snapshot; do not make a historical snapshot a live trust source. Validate
network isolation, duplicate/ambiguous JSON handling, size limits and
atomic trusted-state persistence. No handwritten TUF verifier or dependency
addition in this screening PR.

No Cosign/Rekor/Fulcio workflow or transparency-log submission is approved.
Only a standalone digest-only RFC 3161 request could be considered later,
after legal/privacy review and separate approval of a bounded non-private
synthetic probe. Do not expose archive digests, signatures, OIDC tokens or
football source bodies; do not send private evidence to a public service
under generic non-confidential submission terms. Do not add a positive
trust flag, relax the existing candidate, or backdate original verification.

## Decision and sequencing

Keep Sigstore unapproved. Its TUF distribution improves the research
case, but the currently identified hosted terms, binary-transparency purpose,
actual signer profile and historical status gaps prevent an operational
decision. The new ML-DSA policy is an additional unsupported profile,
not a reason to expand the verifier. D-Trust remains an unapproved reserve
route with unresolved service evidence and costs. Do not silently downgrade
privacy, time or revocation requirements to obtain a free service.

Proceed independently with official current-season parsing preparation on
permitted retained bytes and protected worker prerequisites. If no such
bytes/explicit status semantics exist, keep parser acceptance blocked rather
than fabricate evidence. No new source-body capture, KDK v1 clearance,
live migration/write, settlement, scoring, publication, multi-season fetch
or 2025/26 holdout access. M4 remains 5/8; #304 and #333 OPEN.

## Documentation locators (not operational trust evidence)

1. https://docs.sigstore.dev/cosign/verifying/timestamps/
2. https://github.com/sigstore/root-signing/blob/main/targets/trusted_root.json
   (mutable discovery reference; no trust-registry bytes imported)
3. https://github.com/sigstore/timestamp-authority/blob/526e9de76cded7d2fd7b3d9b21061305ea7c85b2/docs/tsa-policy.md
4. https://github.com/sigstore/root-signing/blob/cf465630ae4e74dcf5d11f52ccc8581e30b64ec5/README.md
5. https://github.com/sigstore/protobuf-specs/blob/7eccec11d5be5040d8680698d3e5f3bdf57e7cf9/protos/sigstore_trustroot.proto
6. https://lfprojects.org/policies/hosted-project-tools-terms-of-use/
7. https://openssf.org/blog/2023/03/30/clarifying-sigstore-terms-of-use/
8. https://docs.sigstore.dev/cosign/system_config/public_deployment/
9. https://theupdateframework.github.io/specification/latest/
   (specification reference; implementation must pin a reviewed version)
10. https://docs.sigstore.dev/about/threat-model/

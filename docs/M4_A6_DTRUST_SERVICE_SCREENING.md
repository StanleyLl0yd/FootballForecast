# M4-A6 D-Trust timestamp service — screening (2026-12-01)

Status: **research candidate, BLOCKED for operational use**. Follow-up to
[M4-A6 independent trust evidence](M4_A6_INDEPENDENT_TSA_TRUST_EVIDENCE.md).
No provider, endpoint, certificate, policy OID or trust anchor approved.
Documentation discovery only; no signed registry import, DER retrieval,
timestamp request, purchase, worker dispatch or private data transfer.

## Concrete service and observed evidence

| Question | Public documentation observation | Disposition |
| --- | --- | --- |
| Provider/service | German regulator lists D-Trust GmbH among qualified timestamp providers [1]. The Commission dashboard search index also shows QTimestamp services for this provider [2]. | Discovery only; exact TSU identity, service digital identity, status interval and authenticated list history remain unverified. |
| Independent registry | Bundesnetzagentur provides the German TL as XML and a separate SHA-256 digest [3]. EU LOTL/pivots provide the bootstrap research route. | No exact authenticated XML/LOTL bytes, sequence, signing keys, pivot chain or historical trust imported. A digest served beside XML is not independent authentication. |
| Protocol/access | D-Trust product sheet dated 15 February 2022, p.2, describes RFC 3161 access using an individual access certificate, standalone use and hash submission [4]. | No current endpoint, access contract or permitted automated volume established. An access certificate is distinct from a TSU signing certificate. |
| Policy | Repository [5] lists CP, TSPS and TSA Disclosure Statement; archive [6] lists earlier versions. The fetched repository view indicated 13 May 2026 for CP/TSPS; a more recent indexed trailing-slash view indicated TSPS effective 5 November 2026, but could not be opened. Direct TSPS and Disclosure PDF links failed during retrieval. | **Version ambiguity**; do not assume May is current or approve an OID, accuracy, retention or use conditions from snippets. |
| TSU material | Provider's repository index identifies a Timestamp (TSU) section, including D-TRUST_TSU_15_2023 [5]. | Discovery label, not a certificate pin; cannot select a signer from this label. No exact DER inspected. |
| Commercial scope | Provider describes credentialed access. Partner Secrypt advertises paid points for timestamps in combination with its software [7]. | No direct API tariff or free tier established. Partner offer is not evidence of direct API terms. No purchase authorized. |

The general BTSP label is not sufficient to determine the token policy for
an exact service. No OID from another provider, third-party report or
unverified token may substitute for the applicable D-Trust policy.

## Approval checklist for any proposed D-Trust profile

All rows must be resolved independently; no partial success grants access.

- Obtain the current and applicable historical CP/TSPS and TSA disclosure
  documents with exact version, bytes, SHA-256, effective interval and
  explicit rules for private digest-only automated use, retention, time
  accuracy, costs and credential provisioning. Reconcile the version
  discrepancy using the authoritative policy archive.
- Identify exactly one service, service endpoint, TSU signing identity
  and policy. Independently validate the applicable EU LOTL signing
  bootstrap/pivots and German TL signature, format, freshness, sequence,
  service type, digital identity and history. Require service status
  covering the full claimed accuracy interval. No dashboard-derived
  trust assertions or generic provider-wide qualification.
- Match actual TSU certificate and issuer path to that service; review
  EKU, signature/key algorithms, policy, extensions, validity, certificate
  rotation and historical revocation/compromise evidence. Establish
  completeness of CRL/OCSP history and applicable policy cutoffs.
- Check compatibility against the current deliberately restricted offline
  CMS/direct issuer/direct CRL candidates. A multilevel path, alternative
  algorithm, nonexclusive EKU or unsupported critical extension must not
  be coerced into the existing profile. Any expansion requires a separate
  reviewed implementation and negative tests.
- Only after a separate bounded acquisition approval: retain authenticated
  public registry/policy material, then consider a non-private synthetic
  digest probe. No credentials in repository, CI logs or artifacts. No
  private archive digest, signed assertion, original OIDC token or football
  source body sent to a service. No automatic endpoint discovery or
  fallback. No purchases or signups.
- Before an operational decision, demonstrate authenticated bootstrap
  substitution rejection, status changes inside the accuracy interval,
  expiry/rollback/freeze, key mismatch, policy mismatch, stale/partial
  revocation, compromise and archive linkage rejection. A new timestamp
  cannot establish that the November receipt was verified in its
  original validity window.

## Decision and next step

D-Trust offers a concrete independently supervised research route, but
is not presently an actionable zero-cost approved provider. Keep it
unapproved. Obtain missing public policy/terms and independently review
the TSU registry/profile before requesting scoped acquisition approval;
compare a documented low-cost alternative (including Sigstore/TUF)
without conflating binary-transparency policy with sports evidence.
Do not start a provider integration or add a new trust flag.

A6 official-source parsing and protected worker preparation remain
separate. Only permitted retained 2026/27 bytes may be parsed; unknown
played/technical status blocks. No new source-body capture, KDK v1
clearance, live migration/write, settlement, scoring, publication or
2025/26 holdout access. M4 remains 5/8; #304 and #333 OPEN.

## Public documentation locators (not retained evidence)

1. German regulator provider list:
   https://www.bundesnetzagentur.de/EVD/DE/Uebersicht_eVD/Dienste/5_Zeitstempel.html?nn=1052602&view=renderAnbieterliste
2. Commission dashboard discovery (indexed result, direct view unavailable):
   https://eidas.ec.europa.eu/efda/trust-services/browse/eidas/tls/tl/DE/tsp/31
3. German Trusted List distribution:
   https://tl.bundesnetzagentur.de/TL-Links/tsl_e.html
4. D-Trust product sheet:
   https://www.d-trust.net/files/dokumente/pdf/produktblatt_qualifizierte_zeitstempel.pdf
5. D-Trust repository (mutable views):
   https://www.d-trust.net/en/support/repository
   and https://www.d-trust.net/en/support/repository/
6. D-Trust policy archive:
   https://www.d-trust.net/en/support/repository-archiv/
7. Partner offer (not an approved purchase):
   https://shop.secrypt.de/shop/

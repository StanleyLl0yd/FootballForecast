# M4-A6: private context receipt retention proposal

Source-controlled, unapplied 0017 only. No production migration, fetch, source
rights approval, raw-body retention, new role, live worker or settlement.


> **Current policy (2026-12-02):** [Owner-approved minimal retention](M4_A6_PRACTICAL_RETENTION_POLICY.md) supersedes permanent raw-body and independent archival TSA requirements for the ordinary A6 route. Contemporaneous protected receipt verification, source rights, factual checks and KDK remain mandatory. Earlier archival designs are optional research, not acceptance prerequisites. No operational authority is granted.

The private observations table retains optional exact manifest bytes
(bytea, at most 32 KiB) and SHA-256 beside the existing raw-body digest,
runner JWT, JWT digest, signing JWK, issued time and run identity.
Both manifest fields must be present together. JSONB reserialization is
NOT the receipt's byte encoding. The protected caller must use canonical
bytes from prepare_official_witness_bindings, independently parse permitted
source bytes, recompute and verify the exact audience. No raw HTML/PDF in
this table; no new access paths.

SQL performs structural linkage checks for A5 identity, route, publisher,
locator, body digest, claimed score, full-time events and counted goals.
Protocol publisher label in the manifest is rpl_protocol:<source_fixture_ref>;
the row publisher remains rpl. For a context-bound candidate both selected
club witnesses must share the same JSON context except receiptPublisher.
Mixed raw/context pairs and mismatching selected provider metadata fail.
Once any context is retained for a capture, a positive raw-only candidate
is refused even through a different publisher/route. Raw-only structural
candidates for captures with no retained context remain explicitly
UNATTESTED, never an operational fallback. The future worker must require contextual receipts.
SQL does not verify cryptography, canonical encoding, trusted key provenance,
source authenticity, parsing, editorial independence or rights. The v1
manifest commits provider claims/digests, not their exact JWTs or IDs.
The worker must independently verify actual selected provider receipts.

## Remaining storage and revalidation gates

Review rights for bounded requests and factual analysis. Do not retain raw
bodies by default. Retain only minimal canonical facts and provenance,
with an explicit limitation: missing bytes preclude exact historical
re-parsing. Optional raw retention would require separate permission and
restricted storage; no such store is required or authorized here.
Independent fact consistency review is not the same as re-parsing.

The live verifier checks current JWT expiry. See the [historical receipt trust boundary](M4_A6_HISTORICAL_RECEIPT_VERIFICATION.md). Historical verification needs
a separate reviewed path anchored to immutable original verification time
and trusted archived GitHub key provenance, not an option disabling expiry
for fresh evidence. A stored JWK or caller clock is not independently trusted.
Long-term archival verification is optional research, not an ordinary A6
admission prerequisite; contemporaneous verification remains mandatory.
KDK scope manifests, issued decisions, source-specific parsing, protected
worker isolation and separate owner approval for live migration/write remain
mandatory. Disposable PG17 tests use fake JWTs and synthetic JSON, testing
structural consistency only. A6–A8 OPEN.

## Separate detached context receipt storage (unapplied)

The observation may retain a second, optional all-or-none receipt tuple:
expected audience, exact JWT, JWT SHA-256, public signing JWK and issuance
time. The original raw-body receipt remains mandatory and unchanged.
The expected audience must be the official-context or KDK-scope v1 prefix
plus the corresponding exact manifest digest. The detached token must be
distinct from the raw token in that row and its digest unique among
detached receipts. SQL does not decode, authenticate or compare signed
claims; cross-role replay is refused by the cryptographic audience check
in the future protected caller. The caller must verify both receipts
under the same protected run/attempt and commit lineage, retaining raw
receipt issuance first, then context issuance within five minutes, not
before any committed observations or after DB server time. The official
receipt must also be issued within five minutes of every official witness
observation; KDK scope issuance must be within five minutes of inspection.
SQL checks
the structural time relationships, not the trusted original verification
instant. Source rights and contemporaneous signature verification remain gates;
historical anchoring is optional for the ordinary minimal-retention route.

Rows without the detached tuple remain structural UNATTESTED candidates,
never an operational fallback. No additional authorization or access
path is introduced. A future worker must require the detached tuple and
independently verify both signatures; a stored JWK is not a trust root.

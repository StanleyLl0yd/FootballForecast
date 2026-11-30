# M4-A6: historical receipt trust boundary (proposal)

No live archive, approved archive authority, historical verifier, worker,
migration, write or source fetch is introduced here. A6–A8 remain OPEN.

## Distinct clocks and evidence

* The live verifier must retain PyJWT's real wall-clock expiry, issued-at
  and not-before validation. The supplied verification time must also fall
  inside the signed validity window (existing five-second skew policy).
  Neither a caller-selected old clock nor a stored JWT revives an expired
  token on the live path.
* The original verification instant is when trusted protected code actually
  performed successful live signature and identity validation. It is not
  JWT iat, an observation time, or SQL recorded_at. The current insert guard
  allows issuance up to 20 minutes before recording; that timestamp alone
  cannot establish validation before expiry.
* Historical verification is retrospective signature/identity/time
  validation against the originally authenticated archive. It is not new
  live evidence or an assertion that publisher claims are true today.

## Required archival contract before implementation

A protected archiver must independently authenticate issuer discovery and
JWKS through the existing fixed HTTPS issuer, and retain their exact bounded
bytes and SHA-256, retrieval time, issuer, selected public key fingerprint
and key identifier. Do not trust JWKs taken from a receipt, arbitrary URLs,
current JWKS for a retired key, or a historical key supplied by a reviewer.
The archive must preserve key rotation history and reject ambiguous key IDs,
wrong issuer, unexpected algorithms or missing provenance.

For each successful live verification the archive must bind, in one
versioned canonical record:

* exact token digest, expected audience, manifest/body digests and receipt
  type; actual original observed and verified UTC instants;
* immutable capture/observation identity, repository/workflow/ref,
  environment, run/attempt and reviewed code SHA; selected key fingerprint,
  authenticated discovery/JWKS digest and immutable archive record identity;
* verifier policy/version, protected archiver identity and independently
  trusted time/integrity anchor covering the entire record.

An anchor must be committed contemporaneously, with its own trusted UTC
time and a bounded delay consistent with original token validity. Use a
separately approved integrity-protected append-only archive or equivalent
signed timestamp service. Its trust roots, writer isolation, clock policy,
revocation/compromise handling, read verification and retention policy must
be independently provisioned and reviewed. Neither self-signed arbitrary
keys nor an ordinary row containing a claimed verification time count as
an anchor. Existing ledger rows cannot be retroactively promoted by
inserting a claimed timestamp. SQL immutability alone does not prove a
writer actually verified a signature. No archive trust root is selected or
authorized by this proposal.

## Future separate historical path

Only after authentication of the archive anchor and exact record linkage,
verify the retained JWT signature with the selected archived key, recompute
expected audience from exact retained bytes and validate all pinned claims
using the archived original time and the original reviewed policy. Do not
trust timestamps parsed from the token as the verification clock. Verify
the anchor's time and the record's time relationships, reject unsupported
policy versions and missing or ambiguous historical provenance. If raw
publisher bytes are unavailable, independent parsing is unavailable; do not
claim it succeeded. Check the complete batch, provider receipts, capture
lineage, latest revisions and separate KDK evidence independently.

Do not add a historical flag, caller clock override or disabled expiry to
the live verifier. No historical validation result may enter the live
append or admission path or authorize settlement, scoring, model approval,
publication or holdout access. Missing or untrusted archival evidence
requires a blocked/unknown outcome, not fallback to raw-only receipts.
Historical signature validity does not supersede current corrections or
prove final administrative result.

## Acceptance tests required before operational use

Use synthetic keys and records only until a separately approved archive is
available. Cover expired-now but valid-at-anchored-time historical receipt;
live rejection of the same JWT even with a historical caller clock; expired
at original verification; untrusted, altered, missing or late anchor;
substituted JWT, manifest, identity, policy, key or JWKS; duplicate key IDs,
rotated/retired keys, compromised trust roots and cross-run/fixture replay.
Test historical/live type and admission separation, rollback and
append-only enforcement, and absence of token/body/JWK logs. An archived
result must not change any existing authority flag. Run all repository CI
gates. No live migration or real write without separate owner approval.

## Offline issuer archive material preparation

`prepare_untrusted_issuer_archive` accepts supplied exact discovery and JWKS
bytes, a selected key ID and a claimed UTC retrieval time. It bounds and
parses both documents, refuses duplicate JSON fields/key IDs, non-public key
material and unsuitable selected RSA keys, checks fixed issuer metadata, and
retains original bytes/digests plus the hex SHA-256 of RFC 7638 canonical RSA
thumbprint input. Rotation and serialization changes remain distinguishable.
This is not authenticated retrieval, verification of a JWT or an archival
anchor; the timestamp and issuer bytes remain caller claims. No network,
persistence, trust root, historical verifier or admission path is added.
All authority flags remain false. Synthetic tests only.

## Untrusted canonical per-receipt record

`prepare_untrusted_receipt_archive_record` prepares a deterministic versioned
record of exact token/body/optional manifest digests, derived expected
audience, claimed capture/observation/archive UUIDs and revision, protected
workflow/run/attempt/code identity, issuer document hashes, selected key
fingerprint and claimed UTC clocks. Only existing OpenFoot, MatchTV and
club raw-body, official-context and KDK-scope audiences are represented.
It re-derives issuer document/key digests and checks the unverified JWT
header's selected key ID, not its signature or claims. The raw token, body
and manifest are not embedded in the canonical record; their separate
permitted retention would still be required for revalidation.

The version identifies this **untrusted preparation format**, not a trusted
archiver identity or approved verifier policy. In particular, the fields
named `claimedVerifiedAt` and `claimedIssuerRetrievedAt` are not trusted
clocks. No independent anchor, verified record type, source parser, live
verification changes, new workflow, persistence or authority are provided.
A future separately reviewed archive must include its actual authenticated
identity and policy, anchor the complete record contemporaneously, and
verify all linkage against the original trusted execution. KDK v1 never
provides clearance. All tests are synthetic.

## Structural opposing-club archive batch

`prepare_untrusted_official_archive_batch` rebuilds both raw/context records
for each of the two pinned opposing-club witnesses from the supplied exact
bodies and recomputed canonical official manifests. The pairs must share
their claimed observation identity/revision, and the complete batch must
share its claimed capture and run/attempt/code/event identity. Observation
IDs, archive IDs and receipt tokens cannot be reused across roles. Claimed
issuance and verification clocks must satisfy the raw-before-context and
bounded witness-age relationships. Output order corresponds to witnesses;
reordering all corresponding inputs does not alter the individual records.

This is only structural preparation. It does not decode signed claims,
verify audiences, signatures or historical clocks, authenticate source bytes
or verify the separate provider receipts. Distinct swapped JWTs may still
pass this layer and MUST be rejected by actual cryptographic verification.
Protocol and KDK raw receipt formats are outside this helper; do not assign
them an unreviewed raw audience. There is no fetch, new source permission,
persistence, worker, trust anchor or operational authority. Synthetic tests
only; all A6–A8 gates remain OPEN.

## Current-time consistency preflight (untrusted)

`check_untrusted_receipt_live_consistency` rebuilds the entire proposed record,
requires exact byte and digest agreement, and uses the existing live JWT
verifier with the real current UTC time and the structurally checked but
unauthenticated supplied issuer documents. It also requires the signed
issuance time to equal the record's claimed issuance time. Expired or
stale tokens are refused even if their claimed original verification time
was within the signed validity window. No historical clock override,
disabled expiry, new JWT policy, issuer fetch or persistence is introduced.

Even a correctly signed synthetic token can pass with a synthetic issuer
key bearing the expected metadata. This establishes only internal
consistency with those supplied inputs, not GitHub issuer authenticity,
original verification time, independently parsed publisher semantics, or
archival provenance. The returned object is still the untrusted record
type, with all authority flags false. Do not feed it into live admission
or use it as historical verification. The separately approved trust
anchor, authenticated issuer archive, source-specific parser and protected
worker remain required. KDK v1 cannot grant clearance. Synthetic tests only.


## Proposed independent cryptographic anchor profile (synthetic only)

The candidate implementation introduces two separately configured Ed25519
public keys with distinct IDs and bytes: a protected archiver assertion
covering the exact canonical record digest, authenticated issuer retrieval
and successful original live verification; and a separate timestamp
assertion covering the archiver statement and its signature. Both statements
are domain-separated and commit the proposed verifier profile and the exact
public key SHA-256 of their respective authority. The proposed
30-second maximum delay is conservative, not an approved service SLA.
The timestamp must fall inside the signed JWT validity window without skew
and within the existing proof freshness limit. Both authorities must have
valid configured key lifetimes; a compromised key is refused even for old
evidence. Separate keys alone do not prove operator or clock independence.

`check_untrusted_historical_receipt_candidate` rebuilds exact records,
checks both signatures, then verifies the retained RS256 JWS and applies
the frozen v1 identity/time claim policy at the claimed original time.
Any future claim policy must receive a new version; do not change v1.
The live path still invokes normal PyJWT wall-clock validation; no expiry
override or historical option is added to it. Synthetic expired-now
receipts can pass the proposed historical profile but must fail live.
The returned type is distinct from live or archival records; all trust,
clearance, settlement, scoring, publication and holdout flags remain false.

No real archiver or timestamp service, root key, policy approval, trusted
clock, revocation source, independent issuer retrieval, archive, retention
or writer is provisioned. Passing under caller-supplied synthetic keys is
only a cryptographic profile test; never use it as historical evidence.
A production profile needs independent trust provisioning, protection and
review of actual service/clock/authentication behavior, actual archival
record linkage, source rights and independently parsed publisher semantics.
No fetching, live migration/write or admission changes. A6–A8 remain OPEN.

The proposed profile additionally refuses non-canonical Ed25519 public-key
encodings and all small-order points (including sign-bit variants) before
signature verification. This is a narrow input guard, not proof of correct
key generation, prime-subgroup membership or operational authority. Actual
trust provisioning must independently establish key provenance and validity.


## Complete six-receipt candidate consistency

`check_untrusted_historical_bundle_candidate` checks both provider raw receipts
(OpenFoot and MatchTV) plus the two opposing clubs' raw and detached context
receipts against their exact bodies and rebuilt manifests. The six records
must be supplied, not silently regenerated in place of retained records.
Every record must pass the candidate signature/profile check under the same
unapproved authority pair. Provider bodies must match their declared hashes,
the provider pair must share its execution, the club pair must share its own
execution, and all six must share the claimed capture while preserving distinct
archive IDs, observation IDs by role and token bytes. Reanchored swapped
signed audiences and reused cross-role identities are refused. Witness order
may change only if all corresponding inputs move together.

This is still a synthetic consistency check, not original publisher parsing,
a trusted A5 database lookup, authenticated issuer retrieval, a real TSA,
durable replay protection or clearance. It intentionally does not handle
protocol or KDK receipts. All trust, settlement, scoring, publication, model
and holdout flags remain false. No live reads, writes, migration or workflow
changes. A6–A8 remain OPEN.

## Retained provider body semantic consistency

The complete six-receipt candidate now requires the caller-supplied
`A5PostmatchAnchor` to equal the fixture and supply the original provider club
IDs. Both retained raw bodies must be parsed again through the existing
source-specific postmatch parsers at their original declared observation
instants. The full rebuilt claims (including digest, issuer, directed fixture,
score, time and status/result kind) must exactly equal the supplied claims.
OpenFoot's missing played metadata and MatchTV's calendar score retain UNKNOWN;
a correctly signed digest cannot upgrade their semantics or substitute a
wrong score, technical result or provider ID. Synthetic tests cover internally
signed contradictory raw bytes and matching unknown/explicit-played cases.
The A5 anchor is still caller-supplied, not an authenticated ledger read.
Official witness parsing, actual archive/TSA trust, lineage, KDK and protected
worker are separately required. No operational authority, live writes or
holdout access; A6–A8 remain OPEN.

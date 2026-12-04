# M4-A6 protected worker preparation (2026-11-25)

Candidate-only, no workflow dispatch, new fetch authority or live write. See
[M4 practical standard](M4_A6_PRACTICAL_RESULT_EVIDENCE.md) and
[private ledger](M4_A6_PRIVATE_EVIDENCE_LEDGER.md).


> **Current policy (2026-12-02):** [Owner-approved minimal retention](M4_A6_PRACTICAL_RETENTION_POLICY.md) supersedes permanent raw-body and independent archival TSA requirements for the ordinary A6 route. Contemporaneous protected receipt verification, source rights, factual checks and KDK remain mandatory. Earlier archival designs are optional research, not acceptance prerequisites. No operational authority is granted.

## Context-bound official witness receipt

The existing owner club digest probe signs only raw body SHA-256 and discards
the body and per-source JWT. Its aggregate is not a reusable evidence bundle.
Do not reinterpret those receipts as authenticated parsed semantics.

The pure `prepare_official_witness_bindings` function first calls the existing
practical structural gate, then checks exact bounded bytes against each
claimed digest. It prepares one distinct, deterministic audience per witness:
`ff-m4-2026-27-official-witness-context-v1-sha256-` plus the SHA-256 of its
canonical ASCII JSON manifest. The manifest commits the A5 fixture identity,
both provider claims, complete official witness set, pinned locators,
observed UTC times, directed scores, full-time events and counted goals,
and the receipt publisher. Witness order is canonical. The function
does not issue or verify a JWT; its output explicitly denies all attestation
and authority. The pure `verify_official_witness_receipts` verifier now recomputes all
manifests and verifies exact audiences and protected repository/workflow/
environment/SHA/run/attempt with caller-supplied trusted GitHub JWKS. It
requires a complete distinct receipt batch, each official body observed
within five minutes, and issuance no earlier than the latest claim. It
pins the existing owner club workflow identity, whose actual raw-digest
receipts deliberately do not match these audiences. No workflow change or
live issuance is introduced. A future reviewed worker must independently
parse permitted in-memory bodies and fetch trusted GitHub JWKS; provider signatures,
source rights and provenance remain separate gates. In-process verification
is not durable replay protection. A signature still proves only the protected runner's commitment, not a
publisher signature or original first-serving time.

## Prerequisites for an actual worker

| Gate | Required evidence / refusal |
| --- | --- |
| Source permission | Exact provider/club/protocol/KDK endpoints, terms or documented permission for bounded automation and factual analysis; raw retention is optional and separately reviewed; unclear scope denies the source. No new requests under this PR. |
| Provenance | Original publisher and independent editorial authorship or actual league-issued protocol; no inference from distinct domains or hashes alone. |
| Parser | Source-specific, reviewed extraction of current fixture identity, actual play/full time and directed running goal scores from permitted in-memory bytes; reject missing or contradictory fields, redirects and mixed-season content. No arbitrary URL input. |
| KDK | Separate dated manifest of reviewed archive pages and issued decisions with exact hashes, scope, identity and disposition. Known agenda fixtures remain pending until issued decisions; a generic search or the passing of 26 November is insufficient. |
| Isolation | Dedicated reviewed owner-only workflow and restricted credential scope; no public API, artifact or raw source/JWT/score logging. No holdout access. |
| Retention | Private approved storage of minimal canonical facts/manifest, body digest, verified receipt and provenance; verify contemporaneously. Raw bodies are discarded by default; exact historical re-parsing is unavailable. No archival TSA prerequisite. |
| Ledger | Verify exact A5 capture and latest eligible FORECAST, lock capture, append observations and blocked/unattested candidate revisions, verify returned cutoff and lineage. All flags false; separate approval for migration and any live write. |

The canonical manifest format is a proposal, not a live receipt format.
The [private context retention proposal](M4_A6_CONTEXT_RECEIPT_RETENTION.md)
extends unapplied SQL 0017 with exact canonical manifest bytes, digest and
structural linkage. Permitted in-memory parsing and contemporaneous receipt verification are
required; reviewed raw-body storage and independent historical verification
are optional, not part of the ordinary route. Prior aggregate digests cannot reconstruct the original bytes or
per-source tokens. The separate [KDK scope receipt verifier](M4_A6_KDK_SCOPE_MANIFEST.md)
recomputes the incomplete manifest and checks its live detached runner
signature without any clearance authority. No changes to OIDC workflow allowlist or production
database, no new fetching code, no actual settlement/scoring. A6–A8 OPEN.

The [detached context receipt storage proposal](M4_A6_CONTEXT_RECEIPT_RETENTION.md)
keeps raw and context JWTs distinct under the same claimed run/attempt,
with exact manifest audience, hash and structural time linkage. It remains
unapplied and does not establish original verification time or source truth.
The worker must independently verify both actual signatures and all source
and contemporaneous verification gates before any separately authorized live operation.


## Hybrid manual read-only path (2026-12-02)

Owner-approved [hybrid policy](M4_A6_PRACTICAL_RETENTION_POLICY.md#owner-approved-hybrid-route-2026-12-02).
The existing exact-owner postmatch workflow may be explicitly dispatched with
`M4_RESULT_MANUAL_REVIEW_READONLY` or the exact owner #304 comment
`/m4-result-manual-review-readonly`. No new workflow or source endpoint.
The original legacy club worker remains disabled. The manual mode reads an
owner-provided **environment secret** `M4_MANUAL_REVIEW_JSON` in the protected
`m1-source-import` environment; input is validated and removed from the
process environment before DB/network use. Never put actual facts in public
GitHub comments, PRs, dispatch inputs, artifacts or logs. Ordinary mode does
not consume the secret. No automatic dispatch and no new DB permissions.

> **2026-12-04 delegated review:** [Current owner decision](M4_A6_PRACTICAL_RETENTION_POLICY.md#owner-approved-delegated-review-2026-12-04). The assistant may do the factual review and private preparation; the owner need not personally research or transcribe results. Existing v1 is unchanged. Review truthful reviewer provenance and secure submission before accepting delegated positive records; owner authentication is not evidence of personal reading. No new source-use or live-write authority.

The input schema is `ff-m4-manual-review-v1` with `method=MANUAL_DIRECT_REVIEW`,
`reviewerConfirmed=true`, and 1–8 reviewed fixture records. Exact field and
type contract is in `m4_manual_result_review.py`; test records are synthetic,
not real match data. Review only permitted direct official pages, both dated
KDK and appeal archives, and relevant decisions. Record factual claims only.
The reviewer must actually confirm source provenance and scope, not infer
them from scores or search snippets. Unknowns/exclusions are normal; omit
unreviewed fixtures or leave unresolved evidence explicitly. A positive
candidate requires matching directed goals and full-time, independent
witnesses or league protocol, no unresolved/adverse KDK/appeal claims, and
scope no more than 24h old. The four known cases require the pinned agenda
and issued decision. Do not copy synthetic test scores.

The worker still reads the immutable A5 cohort via READ ONLY transaction,
uses the same bounded provider endpoints, parses and contemporaneously verifies
their existing GitHub raw-body digest receipts. Only then it compares manual
facts and computes a canonical structured-record hash in memory. It never
fetches official club/RFS pages, fabricates body hashes, signs manual records
as publisher evidence, writes to DB or saves source/manifest artifacts. The
private input secret is not a permanent evidence ledger; a separate reviewed
schema and owner approval will be needed. The public-safe output is aggregate
review count, candidate count and forecast candidate/exclusion counts, never
individual scores, record hashes, keys or tokens. Manual candidates are not
settled or scored, including the two original ABSTAIN entries. No live run is
authorized by code preparation alone.


### Local review checklist and private submission

The existing human-operated submission instructions below remain a fallback, not a requirement for the owner to perform factual research. A delegated reviewer must use actual permitted direct review; a private transfer mechanism must retain the protected submitter gate.

Use a local trusted checkout of the released code, not a feature branch.
Generate a deliberately incomplete checklist outside the public repository.
In a Bash-compatible terminal:

```bash
python -m pip install -e ./ml
umask 077
python scripts/m4-manual-review.py template > "$HOME/ff-manual-review.json"
# Review the pinned references manually and edit the private local file.
python scripts/m4-manual-review.py validate < "$HOME/ff-manual-review.json"
gh secret set M4_MANUAL_REVIEW_JSON --env m1-source-import \
  --repo StanleyLl0yd/FootballForecast < "$HOME/ff-manual-review.json"
```

The blank checklist has all eight frozen fixture slots and known reference
locators, but no real scores, review times or affirmative dispositions. A
reviewer must fill actual facts from lawful direct review, including UTC
timestamps in YYYY-MM-DDTHH:MM:SSZ, exact directed scores and counted running
goals. Delete unreviewed fixture rows; never fill blank scores/times by guessing.
Incomplete evidence can be represented by an empty witnesses list or null
discipline; it remains excluded. Mark reviewerConfirmed only after actual
review. Check both archive windows and any later decisions. Local validate
checks only schema/identity, not match truth, completeness or eligibility.
It does not print private rows. The CLI has no network or upload functionality.

After the protected release, the owner can explicitly dispatch the above
manual read-only mode. Review its aggregate exclusions, and delete the
temporary environment secret when no longer needed. Keep the local file
private; no public commit, comment or artifact. This is not a permanent
immutable ledger or scoring authorization.


### Pure ledger record preparation (not an operational writer)

`m4_manual_ledger_prepare.prepare_manual_ledger_record` is a disconnected,
in-memory preparation layer. It consumes a strict private manual batch and
the two actual provider bodies, reparses both bodies against the frozen A5
identity, verifies both existing protected READONLY workflow receipts against
caller-supplied trusted GitHub issuer keys, checks numeric owner/run/attempt
identity and recomputes the canonical manual record. It retains only the
typed claims, actual provider receipt material and manual structured bytes;
raw provider bodies are not retained, and private record repr is disabled.
It does not accept a preconstructed "verified" receipt as authority.

This helper is not called by a deployed workflow. It does not allocate DB
identifiers, check the current DB cutoff or FORECAST lineage, grant access,
authenticate publishers, or write a row. Its return value is not a capability.
Before an operational writer, verify the entire original cohort and model
again inside the write transaction, lock the exact capture, verify the
current ledger revision and provider uniqueness, append provider then manual
records atomically, and derive any BLOCKED/UNATTESTED candidate from current
DB state. ABSTAIN remains ineligible for candidates. No separate workflow
identity, credential, grants, production migration or live run is approved
here. Existing source permissions and the protected owner gate remain
mandatory.

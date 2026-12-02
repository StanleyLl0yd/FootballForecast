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

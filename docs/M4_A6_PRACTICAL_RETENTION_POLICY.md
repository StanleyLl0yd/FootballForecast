# M4-A6 practical evidence retention policy (owner decision, 2026-12-02)

The owner explicitly agreed to the simplified approach: FootballForecast is
a football analytics system, not a forensic document archive. Preserve
reasonable, independently checkable result accuracy rather than requiring
legally incontestable archival proof. This policy supersedes earlier A6
preconditions that require permanent original documents, an independently
timestamped archival receipt, or approved long-term TSA/CRL/TUF trust for
ordinary private analytical result verification. It does not supersede
release, source-use, result-quality, KDK or authorization gates.

## Minimal evidence and verification

- Work only on the fixed 2026/27 A5 cohort; use exact reviewed official
  URLs and independently authored witnesses or a genuine league protocol.
  Review permitted access and extraction of facts per source before any
  automated request; no bypass, crawl, mixed-season pages, or collection
  beyond the bounded scope. Public availability alone is not permission.
- Prefer in-memory processing of permitted original responses, with bounded
  size/type/time, no redirects and fail-closed source-specific parsing.
  Compute SHA-256 from the exact bytes before discarding them. Extract only
  the required structured sports facts; no article prose, screenshots or
  raw HTML/PDF retention by default. Where automation is not permitted,
  bounded lawful manual review of factual references may support discovery
  and parser design, but is not a protected runner observation or a
  replacement for authenticated ingestion.
- Retain privately, when separately authorized: exact fixture/source
  identity and URL, observed UTC, raw-body SHA-256, canonical extracted
  facts and their manifest digest, parser version/commit, verification
  outcome, protected workflow/run/attempt and verified GitHub OIDC
  receipt metadata under the existing contextual receipt design.
  Verify signatures, audience, issuer, key provenance, expiry and time
  bounds contemporaneously using the existing protected GitHub mechanism.
  Preserve existing immutable lineage and server-assigned timestamps.
  Do not disable live expiry, weaken receipt checks, or claim a publisher
  signature. No new cryptographic service or public transparency log is
  required; existing archive-verification candidates remain optional
  research, not a dependency for this route.
- The resulting evidence is reproducible at the level of retained
  structured facts, identity checks and consistency logic. If the
  original bytes are not retained, exact historical re-parsing is
  unavailable; later retrieval may yield different bytes. Record that
  limitation explicitly. A digest alone neither proves original source
  content nor allows later byte-level verification. Never claim
  independently verified historical trust or original publication time.
  Changed content, contradiction or unavailable material must not be
  silently accepted; preserve revisions or abstain as appropriate.
- Preserve the existing practical played/full-time, directed score,
  goal-progression, provider agreement, source independence and exact
  identity gates. Retain the dated, scoped KDK archive/decision review
  including issued dispositions and unresolved matters, with locators,
  observation times and hashes. The v1 KDK manifest remains incomplete
  and cannot authorize clearance. Absence from a generic search is not
  clearance. Later adverse decisions invalidate stale candidates.
- No settlement for unknown, contradictory, technical/awarded or
  unresolved results; no scoring of ABSTAIN. Report evidence coverage
  and exclusions rather than forcing all eight fixtures into metrics.

## Delivery sequence

1. Review exact source permissions for limited retrieval and factual
   analysis, not a permanent archive. Record explicit source-specific
   decisions and refuse unapproved routes. Use permitted manual references
   for discovery without creating a live observation.
2. Build source-specific pure parsers and negative synthetic tests; bind
   extracted facts to actual bounded bytes and the existing contextual
   receipt contract in the same execution. No generalized crawler.
3. Implement scoped KDK issued-decision review beyond v1, with explicit
   unknown/pending/refusal states and immutable revision lineage.
4. Review the protected worker and unapplied 0017 schema against this
   minimal-retention profile. Verify on disposable PG17 and synthetic
   inputs; run exact-head/main release gates. Do not remove any already
   implemented cryptographic verification merely because archival TSA is
   optional.
5. Seek separate owner approval for any required live migration/write and
   actual settlement/scoring. A6 is not accepted by this policy alone.

No new source fetch, live migration/write, model approval, settlement,
scoring, publication, multi-season collection or sealed 2025/26 access
is authorized by this decision. M4 remains 5/8; #304 and #333 OPEN.

## Owner-approved hybrid route (2026-12-02)

The owner explicitly approved lawful manual direct review of official match
protocols or independently authored opposing-club reports and KDK/appeal
scope, supplementing existing bounded provider comparison. Automated access,
raw HTML/PDF and publisher/raw-body OIDC receipts are not prerequisites for
**manual** official evidence. The automated provider receipt contract and
actual access restrictions remain unchanged; the old club worker stays paused.

Use a separate MANUAL_DIRECT_REVIEW record: fixed A5 fixture identity, exact
reviewed official locators, reviewer-declared UTC review time, full-time and
directed counted goals, reviewer-confirmed independent provenance, and dated
[KDK](https://www.rfs.ru/archive?tags=16) and [appeal](https://www.rfs.ru/archive?tags=22)
review with relevant documents and dispositions. Never pretend that the
canonical structured-record SHA is a source-body hash or publisher signature.
Owner authentication at protected import identifies the submitter, not proof
that the reviewer read the original. Record actual protected import UTC
separately. Review both archive windows; a generic search is insufficient.
Known agenda fixtures require the identified agenda and issued decision; any
adverse, ambiguous, unresolved or stale review excludes the affected fixture.
The initial dry-run limits positive review age to 24 hours; this is a
conservative operational freshness bound, not a publisher guarantee.

Partial coverage is allowed: keep 8 original fixtures, 6 FORECAST / 2 ABSTAIN,
record exclusions, never score ABSTAIN, never retune or access the holdout.
No public issue, workflow input, real committed data or logs of private facts.
The pure preflight and optional protected read-only import compare submitted
manual facts against fresh existing provider receipts. They do not persist
actual evidence. The append-only schema extension requires further review.
Separate owner approval for live migration/write and settlement/scoring remains.
No publication, paid sources, TSA/CRL/TUF reopening or source-use bypass.

## Owner-approved delegated review (2026-12-04)

The owner explicitly authorized delegation of ordinary A6 source review and
structured evidence preparation to the project assistant. The owner is not
required to personally read match reports, inspect disciplinary archives or
manually transcribe JSON. This supersedes that operational expectation in
prior checklists and issue comments; it does not lower factual acceptance
requirements or authorize prohibited automated extraction.

- The delegated reviewer may examine lawfully accessible original official
  materials through supported ordinary reference access, check provenance,
  compare directed fixture facts and review the bounded KDK/appeal scope.
  Record actual reviewer/method and observation time truthfully. The owner
  authorizes delegation, not an assertion that the owner personally reviewed
  a document. Indexed text and snippets are discovery only; inaccessible,
  incomplete, stale or contradictory material remains excluded. Do not
  retry blocked routes through mirrors, proxies or disabled workers.
- Prepare private structured evidence and run offline validation only for
  actually reviewed facts. Preserve the frozen eight-fixture cohort, provider
  receipt checks, scope and freshness rules, and all adverse/pending vetoes.
  The existing v1 `reviewerConfirmed` field means actual direct review, not
  owner delegation alone. Do not set it solely because this policy exists.
- Keep reviewer provenance distinct from authenticated submitter identity.
  Before accepting assistant-prepared positive records through a protected
  workflow, review an explicit provenance contract and an authorized private
  transfer mechanism. Preserve existing v1 semantics and immutable historical
  records; do not silently relabel assistant input as human review or relax
  the owner-only workflow identity. No private payload in public comments,
  PRs, dispatch inputs, artifacts or logs. If a secure submission capability
  is unavailable, report that technical blocker instead of requesting the
  owner to repeat the factual research or inventing an alternative channel.
- The owner retains separate approval of live migrations, live DB writes,
  settlement/scoring, model approval and publication. A6-A8 remain open;
  the sealed 2025/26 holdout and source-use restrictions remain unchanged.

Reference-access checkpoint (2026-12-04): direct access to the pinned RFS
KDK and appeal archives, agenda/issued notice, and protocol 114 was unavailable
through the review interface. Indexed material points to an additional KDK
meeting on 2 December (RFS archive), but does not establish its complete scope
or a result disposition for any A5 fixture. No new direct-review confirmation,
provider receipt, eligible candidate, or complete archive clearance is claimed.

## Latest owner-approved preliminary evaluation (2026-12-04)

See [the separate preliminary evaluation policy](M4_A6_PRELIMINARY_EVALUATION.md). Matching permitted provider scores may support private preliminary metrics without official played-final/KDK clearance; known adverse results remain excluded. All earlier strict settlement, final verification and authorization requirements remain for the final tier. The official archive, private manual JSON and writer are no longer preliminary prerequisites.

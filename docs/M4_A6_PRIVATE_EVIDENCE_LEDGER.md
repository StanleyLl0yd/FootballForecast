# M4-A6 private result evidence ledger (candidate-only, 2026-11-25)

This proposed rewrite of the **unapplied** migration 0017 follows the
[owner-approved practical standard](M4_A6_PRACTICAL_RESULT_EVIDENCE.md)
and blocker [#333](https://github.com/StanleyLl0yd/FootballForecast/issues/333).
It is source-controlled schema preparation, **not permission to migrate,
write results, settle forecasts, calculate metrics, approve a model, publish
forecasts, or access the sealed 2025/26 holdout**.


> **Current policy (2026-12-02):** [Owner-approved minimal retention](M4_A6_PRACTICAL_RETENTION_POLICY.md) supersedes permanent raw-body and independent archival TSA requirements for the ordinary A6 route. Contemporaneous protected receipt verification, source rights, factual checks and KDK remain mandatory. Earlier archival designs are optional research, not acceptance prerequisites. No operational authority is granted.

## Evidence and trust boundaries

- Preserve OpenFoot explicit played *claims* or UNKNOWN, and MatchTV UNKNOWN.
  Do not turn two agreeing score displays into evidence of actual play.
- The existing private observations table also retains candidate official
  club or league-protocol claims and scoped RFS/KDK reviews. An official
  claim needs a complete counted-goal sequence (including explicit empty
  sequence for 0:0); contradictory/incomplete official claims can remain
  UNKNOWN. Source direction and original A5 capture/proof remain checked.
- A structural result candidate needs both provider observations plus either
  a league-protocol claim or two opposing-club claims, with separate
  publisher identities and distinct raw-body digests. The latest claims
  from every retained official publisher must not contradict the selected
  score or counted-goal sequence. A protocol cannot hide a newer conflict.
- KDK review is dated and scoped. The scope digest commits a separately
  retained review manifest; exact v1 manifest bytes can be retained in the
  unapplied schema (see [KDK retention](M4_A6_KDK_SCOPE_RETENTION.md)).
  V1 manifests are incomplete and cannot clear KDK; source digest and OIDC receipt remain
  independent raw-body observation evidence. The candidate requires the
  latest KDK no-adverse *claim*, covering all earlier recorded evidence.
  The four known round-15 agenda fixtures and previously unresolved cases
  require a claimed issued decision. The agenda itself is not a decision;
  an adverse decision cannot clear itself, even after intervening reviews.
  This does not establish the completeness, accuracy or legal effect of
  the manifest and never proves permanent clearance.
- A protected worker must separately prove permitted source use, pinned
  publisher URLs/MatchTV crosswalk, editorial independence, actual full-time
  and running-score semantics, all relevant issued KDK decisions/resolutions,
  in-memory body hashing and parsing, and contemporaneous cryptographic
  OIDC audience/signature verification. Permanent raw retention and archival
  TSA are optional under the current policy. SQL cannot
  establish those facts from caller-supplied metadata. No new network fetch
  authority, privileges, security-definer functions or live worker.

## Immutable revisions

The two existing private tables keep FORCE RLS, revoked public/anon/
authenticated/service-role privileges and UPDATE/DELETE/TRUNCATE denial.
Every observation has a server-assigned capture-local ordinal and clock.
A fresh token and a different run may retain the same source bytes again;
a reused token or duplicate capture/issuer/publisher/run/attempt is refused.
A delayed non-advancing publisher receipt is refused as well.
The existing 20-minute freshness requirement applies only to the **insertion
of an observation**, not to the age of earlier retained independent
observations. They may originate in distinct protected runs.

Observation and candidate appenders serialize on the capture row under
READ COMMITTED. The candidate's server-assigned evidence cutoff ordinal
must be compared with the latest observation ordinal; any later evidence
makes the old candidate stale. A subsequent review appends a new revision
pointing to the preceding revision of the same original FORECAST; it
cannot fork, skip or overwrite. A positive candidate cannot reuse an
unchanged cutoff. A single BLOCKED revision can revoke an existing candidate
at the same cutoff (for example, later discovery of invalid provenance);
reinstatement or another block requires new evidence. A BLOCKED revision
has no score and no authority, and may retain references to incomplete or
conflicting evidence. ABSTAIN never enters the candidate ledger,
and a superseded FORECAST cannot receive a result candidate.

All played-final, KDK clearance, settlement, scoring, model approval,
publication and holdout flags remain false. No read model or scoring
consumer is authorized. A future reviewed consumer must also check latest
revision/cutoff and current evidence/forecast validity, and invalidate stale
evaluations when authorized; there are currently no such evaluations.

## Verification / remaining gates

Disposable PostgreSQL 17 only: test UNKNOWN, false played, missing and
duplicate official witnesses, counted-goal contradictions, scoped pending
KDK/adverse decisions, repeated body vs replay, append-only revisions,
ABSTAIN, privilege denial and immutability. The dedicated disposable CI concurrency script checks two overlapping
observation writers, a candidate racing newly committed evidence, and
competing first-candidate revisions. These tests and the complete repository
CI/audits must pass before accepting the schema proposal. Source/legal review and a protected worker remain
outstanding. A separate owner approval is required before applying 0017 to
live Supabase, and separate authorization before any private settlement.

M4 remains 5/8 ACCEPTED; A6–A8 OPEN.

## Hybrid evidence boundary (owner approved 2026-12-02)

See the [hybrid policy](M4_A6_PRACTICAL_RETENTION_POLICY.md#owner-approved-hybrid-route-2026-12-02).
Do not populate existing raw-body/OIDC columns with a manual structured-record
hash or fabricated receipt time. The unapplied 0017 schema proposal now includes
`ff_private.ff_m4_manual_result_reviews` as a separate append-only trust domain.
It retains exact structured manifest bytes and SHA-256, a database-normalized
manual-facts replay fingerprint, reviewer-declared review/scope times and
server-controlled import time, claimed owner/run/attempt/code identity, and
two FK links to fresh, exact current automatic provider observations. These
are structural checks, not owner authentication, canonical JSON verification,
publisher content or cryptographic proof of a manual review. The future
protected writer must independently enforce the original strict Python
parser, exact source locators, verified provider receipts, and actual owner
identity. No new writer or grants are added.

Both observation appenders and candidate insertion acquire the same A5
capture lock at READ COMMITTED; a volatile private cutoff helper allocates
one capture-local evidence sequence across both tables. Any new manual or
automatic record invalidates an earlier candidate cutoff. The same candidate
revision chain accepts a manual reference instead of automatic official/KDK
references, never both for a positive hybrid candidate. Any manual record
precludes using the automatic-only route to bypass it.

The structural hybrid candidate requires the latest manual revision, exact
current provider pair, fresh import/provider times (20 minutes), dated scope
(24 hours), claimed independent full-time witnesses or the pinned protocol
reference, matching directed score and counted goals, and complete claimed
KDK/appeal review. Known agenda fixtures need both the fixed agenda and issued
sanctions-only decision. SQL rechecks structure, not the truth of source
facts. Conservatively, prior adverse/contradictory claims and explicit
unresolved disciplinary documents block positive hybrid admission until a
separately reviewed resolution mechanism; an earlier incomplete review with
no adverse facts is not itself a permanent bar. A later positive declaration
does not erase prior adverse facts. BLOCKED revisions can record exclusions
and have no score. ABSTAIN remains ineligible.

The third table also uses FORCE RLS, revoked client grants and mutation
triggers. Existing automatic tests remain mandatory. The disposable PG17
regression now includes shared cutoff, manual replay and role/immutability
checks, cross-route writer ordering, stale automatic and hybrid candidates,
structural hybrid admission and later adverse exclusion. A successful CI
result is required before accepting any of these changes. No actual manual
input, source fetch, live migration/write or settlement authorized.

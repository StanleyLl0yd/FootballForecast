# M4-A6 delegated reference contract (candidate-only)

The [owner's 2026-12-04 delegation](M4_A6_PRACTICAL_RETENTION_POLICY.md#owner-approved-delegated-review-2026-12-04)
removes personal owner research and transcription, not factual checks.

The pure `m4_delegated_result_review` module defines
`ff-m4-delegated-review-v1`, method `DELEGATED_DIRECT_REFERENCE`, and
an explicit reviewer object (`PROJECT_ASSISTANT`, `DIRECT_OFFICIAL_REFERENCE`,
confirmed only after actual direct review). The existing bounded row schema,
exact directed fixture identities, witness routes, chronology and disciplinary
checks are reused unchanged. The blank template has no actual facts.
Indexed-only or inaccessible evidence must not be presented as confirmed.

Comparison uses the same factual rules as the existing manual v1 gate,
but emits a distinct canonical manifest with declared reviewer provenance,
a comparison-only state and the underlying structural comparison classification.
This is not a v1 import payload, a source-body hash, a signed assertion of
owner authorization or authenticated reviewer identity. All authority flags
remain false. No actual provider bytes, protected receipt verification,
DB connection, secret read, workflow, scoring or publication is introduced.

Do not convert this input to the deployed human v1 format. The proposed
separate protected READONLY mode uses the existing environment secret
`M4_MANUAL_REVIEW_JSON`, existing owner/repository/ref/event gates and
provider receipt verification. It refuses cross-format input before I/O
and reports distinct delegated aggregate counts. No private payload in
public inputs, comments, PRs, logs or artifacts. The owner-only exact
command after a reviewed release is `/m4-result-delegated-review-readonly`
in #304 (or confirmation `M4_RESULT_DELEGATED_REVIEW_READONLY`). This
proposal is not authorization to dispatch, access new sources or write.
The current connector cannot write that protected secret. The ledger
preparation and unapplied SQL contract remain unchanged. A future writer
must bind this distinct provenance and canonical hash to actual verified
provider receipts, retain authenticated submitter separately, and preserve
append-only revision lineage. A lawful direct reference review and complete
current disciplinary scope are still needed before positive factual claims.

No live authorization or acceptance: M4 5/8; A6–A8 OPEN.

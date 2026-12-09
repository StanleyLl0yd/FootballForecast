# M4-A6 preliminary private evaluation (owner decision, 2026-12-04)

The owner agreed to split preliminary closed evaluation from strict final
result acceptance. This supersedes older blanket prohibitions on
preliminary metric calculation only. It does not certify played-final
truth, satisfy strict A6 settlement or approve the model.

- First priority: evaluate the frozen 2026/27 round-15 A5 cohort using
  the existing permitted OpenFoot and MatchTV current-season calendar
  routes. Two matching directed score claims suffice for preliminary
  analysis, even with UNKNOWN played status. Never relabel UNKNOWN as played.
  Preserve exact fixture identity, immutable pre-kickoff forecast/model
  lineage, fresh bounded source parsing and contemporaneous protected
  provider digest checks. No new sources or prior-season detail pages.
- Exclude known technical/awarded, abandoned, cancelled, revised, disputed,
  pending or contradictory results; exclude missing/disagreeing evidence.
  Record known exclusions before calculating metrics. Missing official
  archive coverage is uncertainty, not clearance and not a blanket veto
  for this preliminary tier. Recompute from fresh evidence after a known
  correction; do not silently treat prior estimates as final.
- Only original six FORECAST slots are potentially scored; two ABSTAIN
  slots never are. Show the denominator, excluded/unavailable forecasts,
  coverage, mean Log Loss, Brier and RPS and the prelocked uniform 1X2
  baseline on exactly the same included forecasts. Six forecasts cannot
  establish calibration or stable model skill. No tuning on this cohort.
- Keep results and probabilities in the protected private computation
  boundary. No private payload or metrics in public issues, workflow
  inputs, logs, summaries or artifacts. A pure synthetic reducer does
  not authenticate inputs. A reviewed owner-only read-only execution
  and a genuinely private result channel must precede actual evaluation.
  Do not add a credential, public output or database write just to
  transport preliminary metrics.
- Strict final A6 acceptance, durable settlement, model approval and
  publication retain the original independent official played/full-time
  and disciplinary review requirements. Delegated review #393/#394
  remains available for that route, not a preliminary dependency.
  Migration 0017 and the transactional writer are deferred from the
  preliminary path, not approved for live execution.

No live operation, new source permission, migration, write, final
settlement, model approval, public forecast or 2025/26 holdout use is
authorized by code preparation. M4 remains 5/8; strict A6–A8 OPEN.

## Protected computation candidate (2026-12-04)

The existing protected post-match worker has a separate candidate
`M4_PRELIMINARY_METRICS_READONLY` mode (not exposed by the workflow yet).
Only this mode reads original forecast probabilities from the same immutable
A5 snapshot. It uses the frozen uniform baseline, preserves the existing
provider verification path and excludes the four already recorded unresolved
KDK agenda fixtures and all ABSTAIN slots before network access. The indexed
sanctions-only notice does not independently resolve those cases. An invalid
or disagreeing pair is unavailable for preliminary metrics; unexpected I/O
or receipt/signature failure refuses the run. No new source or DB write.

Before the owner authorized aggregate storage, the actual calculations remained in process memory; a successful rehearsal
would emit only a fixed non-sensitive computation marker bound to run/SHA,
not numeric metrics, a cohort inclusion count or a reversible result digest.
The public GitHub workflow was intentionally unchanged at that candidate checkpoint. Vercel has no private
A5 database/OpenFoot credentials and the existing owner console uses the
public Supabase key. Do not widen these privileges or place private results
in public workflow output. That delivery blocker was resolved in implementation by the later authorized aggregate-only store below, subject to live verification.

## Owner-authorized private aggregate persistence (2026-12-04)

The owner explicitly approved a dedicated private table and aggregate-only
writes. This narrow decision supersedes the earlier prohibition on storing
metrics for private delivery. It does not authorize 0017, settlement, any
individual result/forecast persistence, new credentials or public release.
Migration 0018 is independent of 0017. It creates one FORCE-RLS append-only
table with no client grants, server timestamp, fixed cohort/model and one row
per protected run/attempt. No per-fixture data is stored. The existing
TLS-pinned worker verifies source pairs first; only the distinct owner-only
`M4_PRELIMINARY_METRICS_STORE` mode opens a separate aggregate transaction.
Readback must match before commit. No metric values in logs/artifacts or
public summaries; retrieve privately through the authorized DB connection.
Known four unresolved KDK slots remain excluded, so at most four of six
forecasts can contribute; zero eligible forecasts refuses without writing.
After reviewed release and migration, the exact owner command in #304 is
`/m4-preliminary-metrics-store`. No routine manual JSON required.

## First live attempt and provider recovery (2026-12-04)

The protected #397 release was verified on exact main; independent release
integrity run 47333434431 succeeded. Only migration
`20261204122128_m4_private_preliminary_metrics` was applied to live PG17.
Verified FORCE RLS, three active protection triggers, zero client grants,
no strict 0017 tables. First authorized aggregate run 47333563807 refused
before storage at preliminary computation; ordinary read-only diagnostic
47333743498 refused at the first primary provider stage. No aggregates
were stored. Do not claim a result or provider outage: exact reason was not
observable from the previous coarse stage. The new preliminary path uses
the documented date-scoped current-season OpenFoot match filter (same
endpoint and fixed dates) with exact immutable source ID selection, strict
scope, distinct provider raw-body receipt verification and fixed safe
failure categories. Strict/manual modes keep the one-row source contract.
No alternate access credentials, increased privilege or source expansion.

The #399 protected retry 47338165591 refused at the fixed
`PRELIMINARY_NO_ELIGIBLE_OPENFOOT_COUNT` stage; live SELECT-only verification
confirmed no aggregate was stored. That category could mean a valid empty
response, an inconsistent count or a response beyond the bound; it does not
establish provider outage or missing results. The next recovery distinguishes
an authenticated, structurally valid empty exact-date response from invalid
counts. Only the valid empty case can make one same-day explicit
`date_from`/`date_to` request, as documented by the provider's
[date-window guide](https://openfootapi.com/blog/unfiltered-fixtures-week-window).
The same season/competition, byte and row caps, exact immutable ID, directed
teams and kickoff validations apply to the actual returned body; no retry on
malformed counts or other refusals, no expanded date range or new provider.
Strict/manual queries retain their exact prior one-fixture semantics. This is
a candidate recovery, not proof that the provider serves past fixtures.

## Current recovery after repeated date-filter refusal (2026-12-04)

Protected run [47355744832](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/47355744832) after #401 release again refused at PRELIMINARY_NO_ELIGIBLE_OPENFOOT_COUNT; SELECT-only verified no aggregates. Stop unchanged date/range queries. The previously successful [free Starter team-filter study 41632612945](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41632612945) retrieved 240 unique current-season fixtures across 16 club pages. Use this documented route for preliminary evaluation only: one explicit RPL 2026/27 home-club filter per eligible frozen A5 slot, max 30 rows, no paid pagination, explicit Starter tier, reject restricted scope/unavailable flags, mixed seasons, invalid club membership and duplicate IDs. Select the exact immutable original source ID; require the unchanged target UTC, directed team IDs, status, score and independent MatchTV agreement and protected receipt. Non-target outcomes are ignored. Strict/manual routes retain the original one-match date-and-team query. This is a new bounded recovery based on prior observed coverage, not proof of current data availability or final clearance. No new access, storage schema, publication or holdout use.

## Live club-route refusal and targeted recovery (2026-12-07)

#403 passed all exact-head and exact-main checks, was promoted without rebuild,
and release integrity [47772665307](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/47772665307) succeeded. The authorized club-filter run
[47772741257](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/47772741257) refused at `PRELIMINARY_NO_ELIGIBLE_OPENFOOT_IDENTITY`, not COUNT. Independent SELECT-only verification: original eight captures, eight proofs and eight shadows unchanged; zero preliminary rows. Five private M4 tables retain FORCE RLS and no client grants. This does not identify which identity field failed or prove a provider ID migration.

The next recovery separates absent original ID, one or multiple same-slot
ID candidates (exact UTC and directed provider team IDs), changed kickoff,
and team-ID/name failures. These are fixed aggregate refusal categories;
no row, match identifier, score, included count or candidate ID is exported.
A same-slot candidate is **not** a verified replacement and remains refused.
Strict/manual route behavior and all eligible score, MatchTV, signed digest,
private storage and holdout checks stay unchanged. No repeated date/range
queries or speculative provider-ID replacement. Use the actual diagnostic
before deciding on a separately reviewed recovery or an eligible alternative
source pair.

## First real computation and storage failure (2026-12-07)

#404 protected release integrity [47795591985](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/47795591985)
succeeded. The single authorized run [47795693148](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/47795693148)
reached `PRELIMINARY_AGGREGATE_STORE` after nonempty eligible provider-agreement
computation, then refused. SELECT-only verification: original A5 ledger unchanged,
no preliminary aggregate row, all five private M4 tables FORCE RLS and no client
grants. No metric values or inclusion counts were exported.

Live PostgreSQL reports `extra_float_digits=0`: text-mode float8 output may
round a stored value, so the former exact Python tuple readback comparison is
not reliable in this configuration. This is a concrete storage defect and a
candidate explanation, not a proven exception trace from the refused run.
Use Psycopg binary result format for exact readback (no tolerance, no changes
to DB settings, schema, RLS or grants). Real disposable PG17 CI must reproduce
the text mismatch and successfully commit/read the actual writer with the
read-only default. Fixed connection/validation/transaction/insert/readback/
commit refusal phases contain no SQL text, exception payload, metrics or
private identifiers. After verified release, execute one bounded authorized
recovery and SELECT-only verification. No unchanged source retry, final
settlement, backdating, publication or holdout use.

## First successful real preliminary evaluation and persistence (2026-12-07)

#407 passed exact-head 12/12 (1,742 Python tests), including the actual
disposable PostgreSQL 17 writer commit and exact binary float8 readback.
Signed protected main `8ae5b5b37b29327528bfef2f87565c9464aee796` passed independent
exact-main 11/11 after a cancelled Safari job was retried successfully.
The staged production deployment was promoted without rebuilding;
[release integrity 47818377366](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/47818377366)
verified all three live aliases on that exact SHA.

The single authorized R15 recovery
[47818483438](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/47818483438)
completed successfully on attempt 1. Independent live SELECT-only
verification before and after the operation found eight original captures,
eight time proofs, eight shadow entries and **zero to one** private
preliminary aggregate rows. The new row matches the exact run, attempt,
code SHA, original cohort and preliminary classification; all six
authorization/holdout flags remain false. All five private M4 tables retain
ENABLE + FORCE RLS, zero client grants and ten active immutable/no-truncate
triggers. No metric values, individual outcomes, private identifiers or
actual inclusion counts are disclosed here.

The first real preliminary forecasting/evaluation/storage cycle is now
operational. The binary-readback correction works on live infrastructure;
the exact original exception was not recovered. This is not strict final
A6 settlement, proof of model skill, model approval, public release of
forecasts, or permission to tune on R15. Do not retry the successful
recovery merely to obtain another row. M4 remains 5/8; strict A6–A8 remain
open. Proceed to the next eligible prospective cohort; do not backdate R17
or admit unconfirmed R18 kickoff minutes.

The owner-only prospective status screen presents the dated verified R15
storage outcome and keeps the 2026-11-24 A5 snapshot explicitly historical.
It does not query the private database, disclose metric values or actual
inclusion counts, grant privileges, execute workflows or imply live status.
The existing private connection remains the retrieval path for numeric metrics.

## Completed-cohort replay protection (2026-12-08)

Ordinary R15 preliminary runs refuse when its private aggregate already exists,
before reading immutable forecast probabilities or making provider/OIDC calls.
The aggregate writer also serializes concurrent writers using a table lock
and a fresh READ COMMITTED existence check in its existing write transaction.
This prevents a repeated protected command or new run/attempt from appending
another ordinary R15 aggregate. Existing schema, immutable history, owner
authorization, RLS and grants remain unchanged. The guard applies to this
worker, not arbitrary privileged SQL; a genuinely corrected result requires
a separately reviewed correction/revision path. Strict/manual read-only
evidence review remains distinct. No live R15 retry is needed for testing.

## Recurring preliminary cohorts (2026-12-08, implementation under review)

The preliminary reader, bounded source parsers, signed digest verifier, reducer
and aggregate writer share an exact reviewed round identity. The R15 crosswalk,
six/two partition, adverse exclusions, four-score storage ceiling and ordinary
replay refusal remain unchanged. For later rounds the actual immutable
FORECAST/ABSTAIN counts determine coverage and paired denominators. A reviewed
MatchTV crosswalk and an explicit adverse-result exclusion list are required;
an absent list is not equivalent to a reviewed empty list. All anchors must
already be post-match. Strict/manual routes remain R15 only.

Migration 0019 is a candidate for the existing private table: one ordinary
aggregate per cohort, unchanged R15 count constraints, bounded later-round
counts, same immutable clock, RLS and client denial. It must not be applied to
production before reviewed release and an eligible future cohort. No R17
recovery or R18 admission is authorized by this change. The future crosswalk
and exclusion registries are empty; workflow dispatch still offers only R15.
No new source routes, probabilities in logs, permission grants, final A6
settlement, model change or holdout use. Synthetic shifted fixtures in CI are
not factual R18 observations. Activate a real future cohort only after
confirmed exact calendar, directed identities, immutable pre-kickoff capture
and post-match review of known exclusions.

## Private analytical retrieval

Use the existing authorized private database connection, in a read-only
transaction, to run the repository's SELECT-only reports:

- [Forecast history](../research/sql/m4_owner_forecast_history.sql): one row
  per immutable signed-proof-linked revision, ordered by UTC kickoff and
  revision. Includes directed clubs, Zenit indicator, 1X2 probabilities,
  expected goals and total, pre-kickoff lead, model version and capture-run
  provenance. Derived analytical columns reconstruct the top three scorelines
  from the frozen independent-Poisson intensities on the same 0..8 grid,
  without renormalizing; residual grid mass is explicit. Over/under 2.5 and
  both teams to score integrate the unbounded Poisson model. These are
  deterministic read-time derivations, not newly persisted forecasts or
  calibrated market estimates. Unknown model/rate or ABSTAIN returns null
  derived fields. No final-result join, model fitting, model bytes, tokens or source IDs.
  The query does not independently verify historical RS256 signatures.
- [Preliminary evaluation](../research/sql/m4_owner_preliminary_report.sql):
  one row per stored ordinary cohort, with coverage, evaluated fraction,
  excluded forecasts, paired proper scores, baseline deltas (negative
  means lower loss), and run provenance. When multiple cohorts exist, a
  separate cumulative row weights every mean by its evaluated match count.
  Missing cohorts are not zeroes; no row is returned for duplicate eligible
  cohorts. No confidence interval or model-skill claim is inferred from
  these aggregates.

These are private result sets, not public workflow outputs or web APIs.
Do not paste results into public GitHub issues, logs, artifacts or repository
files. No new grants, schema, source requests or model changes are needed.
Disposable PG17 tests exercise the queries against synthetic ledger and
aggregate rows only. Strict A6/A7 remain open.

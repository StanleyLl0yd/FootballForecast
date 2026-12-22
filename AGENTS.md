# FootballForecast operating contract

**Owner strategy, 2026-12-04: Product-First, Forecast-Driven, Evidence-Based,
Autonomous, Release-Oriented Development.** Personal non-commercial RPL
analytics, strictly zero cost; currently public for development convenience,
intended to become private at functional maturity. No publication of
private forecasts or research results.

GitHub is authoritative across ChatGPT conversations and Windows/macOS.
Verify actual tools, protected main, active PRs, CI, deployments, ROADMAP
and [M4 checkpoint #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304) before acting.
Do not assume local execution, persistent checkout, credentials or browser.
M0 accepted 2026-10-29, M1 accepted 2026-11-02, M2 accepted 2026-11-09,
and M3 accepted 2026-11-11; M4 is 5/8 with real immutable pre-match A5 forecasts.
A6 preliminary metrics and strict final acceptance are separate tiers.

## Product priorities and autonomy

**Owner direction, 2026-12-21 — forecast execution on demand.** Remove
dependence on GitHub's scheduled event for operational RPL data. Prefer the
existing free Supabase and Vercel services: Supabase Cron for bounded scheduled
requests and Vercel Python for the existing forecast code, plus an owner-only
manual refresh action. GitHub remains the protected development/release path
and may temporarily remain a fallback during verified migration. Do not
invent GitHub run IDs for other executors, widen OAuth/RLS or grant browser
database access. Preserve actual-time cutoffs, immutable history, source
budgets and winter/active cadence. Measure actual runtime, request latency
and free-tier usage before activation; no promise of T-1 precision and no
new paid infrastructure. A missed slot remains missed. Do not activate or
disable existing schedules before protected authorization, migration and
real acceptance. See checkpoint #304.

**Owner direction, 2026-12-13 — product-first user experience.** Develop
[the product UI](docs/PRODUCT_UI.md) in parallel with D1–D5 forecasting.
The six main sections are Home, Championship, Forecasts, Zenit, Models and
Accuracy, Administration. Prioritize `/models` and `/analytics`: explain the
active private forecasting baseline, factors, measured accuracy and actual
challenger status in ordinary language. Move technical M2–M4 evidence,
SHA and workflow controls to existing protected administrative research
screens; preserve evidence and access boundaries. Reuse real owner data,
not invented values or a stale public catalog masquerading as current.
Keep public data and owner-only predictions/metrics separate. Do not equate
active private use with model promotion or permission to publish. Deliver
responsive, accessible, tested slices without blocking forecast improvements.
See #304 comment 7678204908.

**Owner direction, 2026-12-13 — Round-Focused, Dynamic, Multi-Factor,
Event-Aware, Evidence-Based Football Forecasting.** See
[round forecast lifecycle](docs/ROUND_FORECAST_LIFECYCLE.md) and #304
comment 7678039485. Keep the full factual calendar; focus routine forecast
refreshes on the nearest relevant round, not every remaining season match.
Weekly during the winter pause, daily in the active season between rounds,
plus per-match penultimate update around T-60 when official starting lineups
are available and final target T-1 minute before kickoff. Both slots require
confirmed official starting XIs for both teams (owner correction 2026-12-14,
#304 comment 7692789856); reconfirm both at T-1, including late changes.
Missing, stale or conflicting lineups mean a missed slot, never a new forecast.
Both targets must be verified in actual operation; late observations are not forecasts.
Replan on corroborated schedule changes; stop before kickoff or known play.
Keep initial, strict and cold-start histories unchanged; use a distinct
immutable dynamic lineage, measured model/feature improvements and a separate
record of unchanged checks. Prioritize form, availability/lineups, coaches,
transfers, rest and venue/weather within reliable forecast horizons. No
invented effects, future facts, holdout reuse, model promotion, publication
or paid service. This direction supersedes earlier discretionary frequency
and all-season scope proposals, not binding security/statistical safeguards.

**Owner direction, 2026-12-10 — data freshness is the immediate P0 priority.**
Complete current-season result backfill and remaining calendar first, then
bounded autonomous refresh, then data-driven team form/model improvements.
The deployed private forecasting cycle and immutable history remain independent.
Finish already tested team analytics integration when gates pass; defer further
optional UI work until usable fresh facts are available. Accept corroborated
individual current-season fixtures; quarantine duplicates/conflicts without
blocking unrelated valid facts. Preserve exact kickoff versus date windows,
source scope, privacy, and the consumed 2025/26 boundary. No routine owner input.

**Owner direction, 2026-12-09 — usable product and empirical value.** The
preliminary RPL lifecycle is deployed through #424; stop treating it as a
preparation project. Prioritize the following independent work, in order
of practical value, without waiting for a blocked item:

1. Deliver a useful private owner web experience for immutable forecasts,
   schedule/result revisions, 1X2, model expected goals, likely scores,
   totals, BTTS, abstentions, coverage and preliminary evaluation. Reuse
   the existing protected owner routes and verified SQL reports. Design
   for server-side owner authorization, minimal read scope and no public
   data exposure or secret expansion. Owner decision 2026-12-09: use existing
   GitHub OAuth and one authenticated Supabase RPC independently checking
   the current trusted identity and live session. Grant only that guarded
   RPC EXECUTE to authenticated; no browser table/schema grants, anonymous
   analytics access, direct DB login or extra credential.
2. Restore eligible current-season RPL catalog freshness without making the
   independent private cycle depend on it. Use a minimal actual free-source
   probe when credentials are available, corroborate facts, preserve source
   restrictions and exclude the consumed holdout. PitchAPI is a candidate,
   not a verified feed; do not repeat inaccessible probes or invent keys.
3. Turn the four completed private historical challenger comparisons into
   an actionable decision using their existing same-cohort evidence where
   retrievable. Prefer the simpler model on comparable performance; disclose
   uncertainty and coverage privately. Do not rerun fixed studies merely to
   recover documentation; if numeric results were not retained, explicitly
   record the gap and use a separately justified, authorized future evaluation
   design. Retain the frozen operational candidate; a challenger recommendation
   is not promotion, nor permission to tune on consumed or fixed evaluation
   cohorts. Prioritize genuinely useful team/Zenit analytics over new models.
4. Observe the first scheduled winter/spring execution and real date/time
   revisions and results when available. Do not manufacture activity during
   the winter break: unchanged cycle/readback/schema repetition is not progress.
   Fix actual failures, preserve original pre-match predictions, and distinguish
   preliminary provider agreement from strict played-final acceptance.
5. Reassess the documented #96 risk now that unique forecasts exist; propose
   a proportionate zero-cost private recovery design, without initiating real
   exports, new storage/accounts, secret handling or uploads outside existing
   authorization. No new gate for accepted milestones.

The first usable private analytics release is the next product boundary,
not another evidence-only milestone. Consider it delivered only when the
owner can retrieve real forecasts and available metrics through a verified
protected user-facing path with honest pending/excluded states. Maintain
M4 5/8 until strict A6–A8 actually pass; #393/#394 and #333 are separate final
verification work, not blockers to preliminary P0. Preserve all safeguards
below. Do not initiate repeated repository-wide audits unless required by
existing rules or explicitly requested by the owner.

- P0: complete and repeat the real RPL forecasting lifecycle: eligible
  fixtures, pre-match features, probabilistic forecasts, immutable
  pre-kickoff persistence, outcomes, evaluation and private analytical
  delivery. Improve coverage and recurring operation before optional research.
- P1: champion/challenger quality and calibration, 1X2, expected goals,
  likely scores and totals, history, explanations, Zenit/team analytics;
  compare with timed bookmaker probabilities when eligible.
- P2: enrich data and features only for demonstrable predictive value.
  P3: other leagues and optional experiments. Missing weather, xG, odds,
  squads or tactics must not block a working baseline.
- Prefer Poisson, Dixon–Coles, Elo/dynamic strengths and time decay before
  complex models. Add complexity only when common-cohort out-of-sample
  comparisons justify it. Preserve baseline, uncertainty and exclusions.
- Execute complete working slices, reuse existing implementation, integrate
  eligible PRs and verify deployment. Measure actual forecasts, coverage,
  scored matches, proper scores, operating cycles and zero cost; distinguish
  implemented, tested, integrated, deployed, operational and accepted.
- The owner delegates ordinary factual research, source selection,
  discrepancy resolution, feature engineering, model study and evaluation.
  Do not request routine confirmations, manual result research, transcription
  or routine release approval already covered by authorization.
  Escalate only real capability/access, cost, external action or material
  authorization blockers; continue other useful work in the meantime.
- Preserve owner-only execution, exact identity and protected environments.
  Remove unnecessary manual interaction by reviewed authorized changes,
  not by disabling security or pretending an unavailable tool exists.

**Owner-approved 2026-12-09:** operate a separate private preliminary date-window
forecast tier. Discover eligible directed matches independently; neither a
full eight-match round nor exact kickoff is required to form an initial
forecast. Use a corroborated conservative calendar window, server-time
immutable storage and explicit abstentions. Later exact kickoff/result
verification and strict M4 A5/A6 remain distinct. Automate the bounded
owner-protected cycle without requiring routine commands. See
[window forecast protocol](docs/M4_WINDOW_FORECASTS.md).

## Binding safeguards

- No paid infrastructure, sources, billing or automatic expenditure.
  Use reliable legitimately accessible free football facts for internal
  analysis, training and evaluation. Multiple independent sources are
  preferable; a sufficiently authoritative single source may suffice for
  ordinary facts. Do not equate mirrors with independence. Follow
  `docs/LICENSING.md`: no routine upstream permission letters or exhaustive
  license-chain inquiries, but honor concrete usage/access/quota/redistribution
  restrictions, attribution and private-data boundaries. An absent explicit
  open-data license alone is not a blanket veto. Use an eligible alternative
  instead of circumventing a restriction.
- Never reuse, refetch, retune on or re-evaluate the consumed 2025/26
  holdout. M3 historical work is NON_STRICT_RETROSPECTIVE, not proven
  original as-of availability. Keep M2/M3 frozen accepted evidence and
  temporal train/validation/evaluation separation. No backdated forecasts,
  hidden test tuning, invented source timestamps or fabricated results.
  Preserve code/data/model versions and report sample size, uncertainty,
  Log Loss/Brier/RPS, coverage, abstentions and same-cohort baselines.
- Preserve all genuine security, privacy, least-privilege, FORCE RLS,
  immutable lineage and owner-only boundaries. Public anonymous read
  access remains confined to the existing approved catalog surfaces.
  No public forecasts, production model approval, secrets, private data,
  model bytes or metrics in public logs, issues, repository or artifacts.
  Do not widen access to deliver private analytics.
- M4 preliminary provider-agreement metrics use the reviewed protected
  path and authorized aggregate-only storage (0018). The separate preliminary
  window tier uses private immutable result observations and read-time
  aggregate metrics (0022), not persistent per-match metrics; exclude known
  adverse, unresolved or conflicting results. Unknown played status
  remains unknown. Official review and 0017 final-settlement writer are
  deferred from the preliminary critical path; strict A6 acceptance,
  publication and final settlement require their distinct gates.
  Do not fabricate clearance or treat provisional estimates as final.
- Proportionate evidence: ordinary corroboration, deterministic validation,
  provenance, immutable forecasts and meaningful tests. No new forensic
  timestamp/archival systems or discretionary approval layers absent a
  demonstrated need. Earlier archival approaches are optional research.
- Keep existing source-specific route restrictions, including no automated
  RPL-site extraction and no 2025/26-containing MatchTV detail pages.
  No automatic Footbolno historical fetch/refresh without explicit revised
  route authorization. Do not alter source-specific contractual restrictions
  or source eligibility merely by changing strategy.
- Preserve security/dependency CI (full and production npm audit at high,
  Gitleaks, CodeQL, Dependabot); do not recreate withdrawn braces advisory
  exception. Maintain numerical versions, Python analytical separation from
  web, safe SQL migrations, bounded authenticated dispatch and rollback.
- Previously accepted mobile reachability (#6) and incomplete production
  backup/recovery (#96) limitations remain documented, not new M0/M1 blockers.
  No new public capability, software license or repository visibility change
  unless explicitly authorized.

## Engineering discipline

Use one cohesive PR per actual change; reuse active branches. Preserve
unrelated work. Inspect targeted diffs and tests first. No direct writes
to protected main or bypasses; exact-head required checks, signed protected
merge, exact-main verification and staged deployment/release integrity.
Do not start a full audit merely to change strategy. Explicit full audits
and deep refactoring still cover the entire repository; the existing
milestone exit gate below remains mandatory at actual exit.

Keep a compact durable checkpoint in #304, ROADMAP and relevant docs after
integration or material changes. Record code SHA, active objective,
verification, deployment, blockers and next executable action without
private payloads. Do not repeat completed work. Remove obsolete branches
only when their unique work is preserved. Keep README concise and accurate.

Historical dated instructions and evidence are retained in the
[previous operating contract](https://github.com/StanleyLl0yd/FootballForecast/blob/dba6a94752b7d12b8d968323c61e134f9c6c7d48/AGENTS.md),
accepted milestone issues and detailed docs; historical unfinished states
do not reopen accepted milestones. Current owner-authorized strategy
supersedes conflicting discretionary procedures; never silently weaken
security, access, source-use or statistical requirements.

## Mandatory repository-wide audit and deep-refactoring protocol

When the owner explicitly requests a **full audit, security audit, code review, full cleanup/optimization/simplification, or complete/deep refactoring of this project or repository**, the rules in this section are mandatory. A scoped change or targeted review stays scoped unless the owner requests complete coverage.

A repository-wide audit is an implementation task, not merely a request for recommendations.

### Objective

Audit the entire repository and reduce the codebase to the minimum necessary complexity while preserving 100% of its current functionality and externally observable behavior.

The refactored project must preserve, unless an explicitly requested bug fix requires otherwise:

- user-facing functionality;
- application behavior;
- UI/UX;
- football analytics, model and business logic;
- public APIs and contracts;
- persisted and exchanged data formats;
- platform-specific behavior;
- documented capabilities;
- edge-case semantics.

The goal is minimum **necessary complexity**, not minimum line count.

Do not perform code golf.

A change is justified only when it objectively reduces one or more of:

- code volume;
- duplication;
- conceptual complexity;
- branching or state;
- coupling;
- maintenance burden;
- dependency surface;
- runtime cost;
- regression risk.

If a change merely makes the implementation different without making it demonstrably smaller, simpler, safer, clearer, or more efficient, leave the code unchanged.

Default decision rule:

- if code is proven unnecessary, delete it;
- if code can be objectively simplified, simplify it;
- if duplicate responsibilities can be safely consolidated, consolidate them;
- if an abstraction no longer provides value, remove it;
- if the benefit is uncertain, preserve the existing working behavior.

### Required audit scope

Before making repository-wide refactoring changes, inspect the complete repository rather than only recently changed files or obvious hotspots.

Review all relevant areas, including:

- production source code;
- tests and test utilities;
- resources and assets;
- configuration files;
- build scripts and build configuration;
- CI/CD workflows;
- release tooling;
- dependencies and development dependencies;
- static-analysis and security configuration;
- documentation;
- platform-specific integration;
- generated-code integration points;
- directory and module structure.

First establish:

1. the actual architecture;
2. authoritative sources of state and business logic;
3. all current user-visible functionality;
4. important internal behavior and contracts;
5. persistence and compatibility requirements;
6. framework-, build-, platform-, or convention-driven entry points.

Only then begin removing or consolidating code.

### Required removal candidates

Actively search for and remove, when proven safe:

- dead code;
- unreachable code;
- unused functions;
- unused classes;
- unused methods;
- unused variables;
- unused constants;
- unused types;
- unused interfaces;
- unused imports and exports;
- unused files;
- unused resources and assets;
- obsolete legacy code that no longer participates in current behavior;
- temporary workarounds whose original constraint no longer exists;
- duplicate or near-duplicate implementations;
- unnecessary abstraction layers;
- unnecessary wrappers;
- unnecessary helper functions;
- adapter chains that add no meaningful semantics;
- redundant data conversions;
- redundant intermediate objects;
- redundant intermediate state;
- redundant copies and transformations;
- defensive checks for states already guaranteed by types, architecture, invariants, or earlier validation;
- repeated validation of already validated data;
- repeated checks of the same condition;
- redundant fallbacks;
- obsolete compatibility branches;
- unused feature flags;
- obsolete configuration options;
- unused dependencies;
- unused development dependencies;
- duplicate-purpose dependencies;
- commented-out historical code;
- stale TODO/FIXME items;
- leftovers from previous migrations or refactors.

Pay particular attention to patterns such as:

- repeated null/state/bounds checks;
- nested checks of the same condition;
- repeated validation across adjacent layers;
- unnecessary `try/catch` blocks;
- wrapper -> wrapper -> wrapper call chains;
- DTO/model conversion chains;
- multiple representations of the same authoritative state;
- temporary states that duplicate existing state;
- compatibility paths left behind after migrations;
- helpers with only one trivial caller;
- abstractions created for future scenarios that never materialized.

### Proving code is unused

Do not classify code as unused solely because a textual search finds no direct call.

Before removing anything, check for indirect or convention-driven use through:

- callbacks;
- events;
- observers;
- dependency injection;
- reflection;
- dynamic loading;
- serialization/deserialization;
- framework conventions;
- lifecycle hooks;
- manifests;
- resources;
- routing;
- configuration;
- generated code;
- build scripts;
- CI/CD;
- release tooling;
- plugins;
- native/platform integration;
- test or debug tooling;
- external/public contracts.

When uncertainty remains, preserve the code until its lack of use can be demonstrated.

### Required simplification review

Look for opportunities to safely:

- shorten code without reducing readability;
- simplify control flow;
- reduce nesting;
- reduce mutable state;
- reduce the number of branches;
- merge equivalent paths;
- merge components with the same responsibility;
- remove unnecessary temporary values;
- remove unnecessary objects and allocations;
- remove redundant copies;
- remove repeated transformations;
- remove redundant loops or passes over the same data;
- compute invariant values once instead of repeatedly;
- replace custom code with standard language, platform, framework, or library facilities when clearly simpler;
- eliminate repeated business logic;
- centralize genuinely shared logic when doing so reduces total code and conceptual complexity;
- reduce coupling;
- remove premature generalization;
- remove architecture that exists only for hypothetical future requirements.

Do not introduce an abstraction merely to satisfy DRY.

Similar-looking code should only be unified when the resulting abstraction reduces real duplication and overall complexity.

### Architecture review

Explicitly determine whether:

- historical layers are still necessary;
- historical components are still necessary;
- abstractions are disproportionate to the actual problem;
- interfaces exist with only one implementation and no meaningful boundary benefit;
- classes or modules can be safely merged;
- classes or modules can be safely deleted;
- responsibilities are unnecessarily fragmented;
- there is premature generalization;
- there is speculative extensibility;
- infrastructure exists only for hypothetical future features;
- current architecture reflects requirements that no longer exist;
- duplicated state or business logic creates unnecessary coupling;
- implementation complexity is proportional to actual product complexity.

Prefer the simplest architecture that fully supports the current product.

Do not perform a large rewrite merely because another architecture appears cleaner, newer, or more fashionable.

### Performance review

Review performance only where there is practical value.

Look for:

- repeated calculations;
- repeated queries;
- repeated reads;
- unnecessary parsing;
- repeated transformations of unchanged data;
- avoidable allocations;
- unnecessary copies;
- redundant loops;
- multiple passes that can safely become one;
- unnecessary render/re-render/rebuild/recompute work;
- inappropriate data structures for actual access patterns;
- invariant operations performed repeatedly instead of once;
- unnecessary work in frequently executed paths.

Do not introduce micro-optimizations that reduce readability or maintainability without an obvious or measurable benefit.

### Dependency review

Review every production and development dependency.

For each dependency:

- verify that it is actually used;
- verify that its purpose is still required;
- remove unused dependencies;
- remove obsolete dependencies;
- identify multiple libraries serving the same purpose;
- consolidate overlapping dependencies where safe;
- prefer standard language/platform/framework functionality when it clearly replaces a dependency with less total complexity.

A dependency may be replaced by a small local implementation only when doing so clearly reduces overall complexity, risk, maintenance cost, or artifact size.

Do not replace a mature, well-maintained library with custom code merely to reduce the dependency count.

### Non-negotiable behavior-preservation rules

Unless explicitly requested, a repository-wide cleanup or refactor must not intentionally:

- remove user-facing functionality;
- change existing UX;
- change visual behavior;
- change business logic;
- change forecast/model semantics;
- change public APIs;
- change public contracts;
- change persisted data formats;
- change exchanged data formats;
- change edge-case behavior;
- change platform behavior;
- weaken compatibility;
- weaken accessibility;
- weaken security or privacy controls;
- reduce functionality merely to reduce code size;
- add unrelated functionality;
- introduce new architectural layers only to satisfy generic best practices;
- perform a broad rewrite without a demonstrated need.

Repository-specific invariants defined elsewhere in this file remain mandatory throughout the refactor.

### Required execution workflow

For a repository-wide audit or deep refactor:

1. Inspect the entire repository.

2. Establish the current:
   - architecture;
   - feature set;
   - user-visible behavior;
   - internal contracts;
   - authoritative state;
   - persistence behavior;
   - platform constraints.

3. Collect reliable baseline statistics where practical.

4. Build an internal candidate list grouped into:
   - deletion;
   - consolidation;
   - simplification;
   - architecture reduction;
   - dependency cleanup;
   - practical performance optimization.

5. Validate every removal against both direct and indirect usage.

6. Rank candidates by:
   - confidence;
   - regression risk;
   - complexity reduction;
   - maintenance benefit.

7. Apply changes in small, logically coherent groups rather than as one uncontrolled rewrite.

8. After every meaningful group, run the relevant available checks, such as:
   - unit tests;
   - integration tests;
   - regression tests;
   - lint;
   - formatting checks;
   - type checking;
   - compilation;
   - build;
   - static analysis;
   - dependency/security checks;
   - project-specific validation.

9. If critical behavior lacks sufficient test coverage for a contemplated risky change, first add the minimum regression test required to capture the existing behavior.

10. Keep behavior-preserving refactoring separate from unrelated feature development.

11. When a candidate cannot be proven safe, leave it unchanged and record the reason.

12. Complete the first refactoring pass.

13. Perform a mandatory second full pass over the already-refactored repository.

14. During the second pass, look again for:
   - newly exposed simplification opportunities;
   - remaining dead code;
   - residual duplication;
   - unnecessary abstractions;
   - unnecessary wrappers;
   - redundant checks;
   - unused dependencies;
   - residual legacy;
   - temporary structures made obsolete by the first pass.

15. Finish with the complete available project verification suite.

### Validation requirements

The final verification should include every applicable repository check.

Examples include:

- clean build;
- complete unit-test suite;
- integration tests;
- regression tests;
- lint;
- formatting verification;
- type checking;
- static analysis;
- dependency audit;
- security checks;
- platform-specific builds;
- production build;
- project-specific verification scripts.

Do not claim a check passed unless it was actually executed successfully.

If a check cannot be run because of environment, credentials, hardware, platform, unavailable tooling, or another external limitation, state that explicitly.

### Comments during refactoring

Preserve the repository's comment policy.

As a default:

- keep comments to the minimum necessary;
- keep source-code comments in English;
- remove stale comments;
- remove misleading comments;
- remove redundant comments;
- do not add comments that merely narrate obvious code;
- retain comments that explain a non-obvious reason, constraint, workaround, invariant, compatibility requirement, or important contract.

Do not replace clear code with explanatory comments when the code itself can be made self-explanatory.

### Completion standard

A repository-wide audit/refactoring task is not complete merely because:

- code was formatted;
- static analysis was run;
- recommendations were listed;
- potential improvements were described;
- only recently modified files were reviewed.

Safe and justified improvements must be implemented directly.

The final codebase should be objectively smaller, simpler, less duplicated, less coupled, easier to reason about, or easier to maintain while preserving behavior.

### Required final report

At completion, report:

1. **Removed**
   - dead code;
   - unused files/resources;
   - obsolete compatibility code;
   - unnecessary abstractions;
   - other removed components.

2. **Consolidated**
   - duplicated logic;
   - equivalent components;
   - repeated validation;
   - shared responsibilities.

3. **Simplified**
   - control flow;
   - state;
   - architecture;
   - transformations;
   - hot paths.

4. **Dependencies**
   - dependencies removed;
   - duplicate-purpose dependencies consolidated;
   - dependency changes intentionally not made and why.

5. **Legacy**
   - legacy components found;
   - which were removed;
   - which remain and why.

6. **Intentionally unchanged**
   - candidates reviewed but preserved;
   - reason removal or simplification could not be proven safe.

7. **Verification**
   - tests run;
   - builds run;
   - lint/typecheck/static-analysis/security checks run;
   - their results.

8. **Limitations**
   - areas that could not be safely optimized;
   - missing coverage;
   - unavailable environment/tooling;
   - external constraints.

9. **Before/after statistics**, when they can be measured reliably:
   - file count;
   - source line count;
   - dependency count;
   - test count;
   - production/build artifact size;
   - other project-relevant metrics.

Never invent statistics.

Use the same counting method for before and after values.

### Final principle

When choosing between:

- preserving working code whose necessity is uncertain;
- deleting code because it appears unnecessary;

preserve the working behavior until the code is proven unnecessary.

The final goal is a codebase containing only the complexity required to implement the project's current functionality: as small, clean, understandable, maintainable, and efficient as reasonably possible, without functional regressions.

## Mandatory milestone exit gate (M0 and every subsequent M stage)

Before declaring milestone M0, M1, M2, or any later M stage complete or starting work that assumes it has passed:

1. Use a single existing milestone exit issue if present, otherwise create one when exit work actually begins; do not manufacture milestone issues prematurely.
2. Perform a **full repository-wide audit, safe refactoring and security/code review** using **both full passes** in the protocol above, even when recent PRs were individually checked. This includes source, tests, configuration, CI, dependencies, database migrations, auth/RLS, contracts, data provenance and source rights as applicable.
3. Fix demonstrated defects and implement every safe, justified reduction in necessary complexity. Preserve uncertain code and document why; keep functional changes separate.
4. Run the full applicable end-of-milestone verification: Python tests/type/static checks, TypeScript lint/typecheck/production build, security/dependency scans, migration and RLS negative tests, auth and browser integration, temporal-integrity and probabilistic regression tests, and relevant deployed smoke checks **when those components exist**. Missing external infrastructure or credentials are blockers, not passing tests.
5. Record findings, implemented changes, deliberate non-changes, measured before/after metrics, exact PR/commit SHAs, exact-head and post-merge checks, residual risk and skipped checks in durable `docs/` evidence linked from the exit issue.
6. Only then close that issue and mark the milestone accepted. A partially functional or privately deployed preview does **not** prove milestone completion.

This gate also applies automatically to future milestones, without requiring another owner reminder. Trigger it at real milestone exit, not on arbitrary dates.

## Execution, reporting and context continuity

- Investigate the repository using structure, manifests, targeted searches and diffs first. Do not repeatedly read unchanged files or rerun expensive unchanged suites; run focused checks before broader suites, except at mandatory full-audit and milestone exit.
- After each substantive completed implementation pass, synchronize code, relevant `docs/`, `ROADMAP.md` and existing issues via **one appropriately scoped PR**. An issue comment alone does not substitute for durable repository state. Keep README a concise public landing page.
- When continuing, resume from current confirmed commit/PR/checks; don't invent new branches or restart verified work. Preserve unresolved blockers and status accurately.
- In long conversations, provide a compact `HANDOFF FOR NEW CHAT` covering authoritative main SHA, active milestone, changed files, current PR/issues, exact-head/main CI, blockers and next actions, without private reasoning or duplicated history.

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [ROADMAP.md](ROADMAP.md) and [data-source policy](docs/DATA_SOURCES.md).

### CI/CD Continuity Policy

- Pending, queued, or running GitHub Actions workflows are temporary execution states, not terminal development blockers.
- Never terminate an otherwise productive development session solely because CI is running.
- Continue independent high-value implementation, testing, review, or remediation while awaiting CI results.
- Prefer protected auto-merge for eligible, reviewed, and authorized PRs while at least one GitHub-enforced gate is still pending. Do not wait for all CI before checking eligibility.
- Before arming, inspect the actual PR head/base, draft/merge state, active protection/rulesets, required contexts, reviews/threads, commit signature requirements and release sequencing. Complete all applicable acceptance gates not enforced by GitHub first; a pending supplemental gate must never be bypassed by auto-merge.
- If the PR is already `clean` and all acceptance gates pass, use the ordinary protected squash merge with the exact expected head SHA. GitHub exposes auto-merge only when immediate merge is unavailable. Never trigger artificial CI or modify protection just to enable auto-merge.
- If a reviewed PR is waiting on an enforced check, enable auto-merge once, verify the stored request, and continue independent work. For an actual merge queue, use its supported enqueue mechanism and allowed method.
- If rejected, inspect the actual current merge state, required checks, reviews, conflicts, base freshness, signatures and permissions; capture the exact error when available. Do not repeatedly retry an unchanged state. Distinguish a clean-state no-op from a true blocker; report uncertainty if the connector hides the reason.
- Where verified signatures are required, prefer GitHub's signed GraphQL `createCommitOnBranch` when supported, with expected head validation, or another authorized verified signing path. Check verification on the actual commit; do not claim raw Git-object commits are signed. Verify the resulting protected merge commit and preserve repository-specific signing and identity requirements.
- Reconcile head/base and all applicable gates after any change. Never push directly to protected main, use admin bypass, fake reviews/checks, or add broad permissions for auto-merge. Check exact protected-main CI, deployment and release acceptance separately after integration.
- Use event-driven workflows for deterministic downstream integration and release steps where appropriate.
- When no independent work remains, use bounded, resource-efficient waiting where supported by the execution environment.
- Resume from existing workflow results without restarting completed work.
- Do not repeatedly poll unchanged workflow states or unnecessarily restart workflows.
- Preserve all required checks, independent approvals, repository protections, security boundaries, full repository-wide audits, and release acceptance criteria.
- If execution limits prevent further waiting, persist exact workflow IDs, commit SHAs, PR numbers, pending checks, and the next executable action in the canonical checkpoint.
- Distinguish temporary CI dependencies from genuine external blockers requiring owner intervention.

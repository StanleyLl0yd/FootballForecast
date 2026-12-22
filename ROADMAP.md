# FootballForecast product roadmap

**Current: 2026-12-13. M0/M1/M2/M3 ACCEPTED; M4 OPEN 5/8, private only.**
The owner approved Product-First, Forecast-Driven, Evidence-Based,
Autonomous, Release-Oriented Development. See [AGENTS.md](AGENTS.md)
and [live checkpoint #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304).

## Immediate P0 — round-focused dynamic forecasting (owner direction 2026-12-13)

Owner direction 2026-12-21: remove operational dependence on GitHub schedule.
Implement a shared serialized executor, non-GitHub execution provenance,
a protected Vercel Python path, Supabase scheduling and owner-only on-demand
refresh. Confirm actual reliability, source/runtime budgets and zero cost
before switching. Existing protected GitHub capture remains unchanged in
cadence during migration; prior operational acceptance gates remain open.
Do not treat the migration as a successful forecast cycle.

Operational evidence 2026-12-21: scheduled run [50834170399](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/50834170399) on 95fe070f completed D1 but failed the D2 write stage; D3a remains incomplete. The live PostgreSQL `extra_float_digits=0` setting demonstrably loses precision in text readback. Preserve exact D2 probability equality using binary readback and qualify on disposable PG17 with that setting. Actual recovery remains unaccepted. The separate scheduled catalog refresh [50835891025](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/50835891025) refused; investigate without replaying either run.

Implementation status 2026-12-18: D1/D2, D3a, U1–U4e and D5 released,
including 0027/0028/0029 and guarded owner RPC extensions. D3b #452 fixed
exploratory study complete without coefficient adoption. D4 #448 is pure
admission only; no actual scheduler or writer. #455/#456 recovered actual
D1 checks without changing cadence; #457 corrected result-query SQL.
The single authorized extra cycle [50248967659](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/50248967659)
on protected production main ended in M4_WINDOW_PARTIAL_FAILURE. D2/D3a
combined operational recovery is not accepted; no repeat of the command or
backfill. Prospective accuracy and real owner OAuth browser acceptance
remain open. See [checkpoint #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304).

- [x] #438 links factual calendar to original forecast/abstention. #439/#440
  released; separate cold-start study 0026 active. Actual scheduled capture,
  live owner browser retrieval and future result evidence remain pending.
- [ ] D1: separate immutable daily/weekly check history for the nearest
  relevant round, current calendar and latest corroborated schedule, unchanged
  frozen baseline verified without copying probabilities. Preserve original
  forecasts and existing result/cold-start paths. Show actual check time and
  missing/unchanged status in the private owner console.
- [ ] D2: validated dynamic strength/form challenger from eligible chronological
  development data and reliably timed current results. Retain the frozen
  comparator; append genuinely new predictions with model/input/time lineage,
  no tuning on consumed holdout or fixed prospective evaluation outcomes.
- [ ] D3: bounded zero-cost current team availability, official lineups, coaches,
  transfers, rest and verified venue/weather observations; prove incremental
  feature value before use. Unknown means unknown, not zero or healthy.
- [ ] D4: per-match official-lineup refresh around T-60 and final T-1 target.
  Confirm both official starting XIs at both slots; reconfirm at T-1 including
  late changes (owner correction 2026-12-14, #304 comment 7692789856).
  Missing/stale/conflicting lineups prohibit a new forecast. Require actual
  fresh status/kickoff corroboration and server-side pre-kickoff gate.
  Validate no-cost scheduler and eligible sources; no precision guarantee from
  GitHub cron. Missing/late slot is explicitly missed, not backfilled. Replan on
  schedule changes, never reopen after possible play.
- [ ] D5: same-fixture/horizon evaluation (initial, daily, lineup, final),
  coverage/uncertainty/proper scores, explain changes and show in owner console.
  Maintain bounded full factual calendar, not mandatory full-season forecasts.

[Protocol](docs/ROUND_FORECAST_LIFECYCLE.md). Existing winter schedule retained
until genuine operation observed. Daily scheduling during active season is
already configured; precise event-driven dispatch and dynamic model/feature
updates are not yet operational. Strict A6–A8 remain open.

## Parallel P0 — product-facing UI overhaul (owner-approved 2026-12-13)

- [ ] U1: replace `/models` and `/analytics` research-first/empty screens
  with Models and Accuracy: active private baseline, actual factors, honest
  challenger states, available private matched-cohort scores and limitations.
  Keep technical evidence on existing guarded administrative research pages.
- [ ] U2: simplify navigation to Home, Championship, Forecasts, Zenit,
  Models and Accuracy, Administration. Use existing owner authorization,
  explicit anonymous login/freshness states and stable route compatibility.
- [ ] U3: Home and Championship: nearest round, actual results and calendar,
  derived standings only when complete and appropriate (provisional if
  official settlement is unknown); filter by team/round and distinguish
  known exact kickoff from date windows, stale from unavailable data.
- [ ] U4: Forecasts and Zenit: reuse current owner forecast cards, team
  summary and coverage, integrate D1 recheck and D2–D5 revision/feature/horizon
  evidence as it becomes available, explain abstention and changes.
- [ ] U5: user-facing acceptance on mobile/desktop, real owner retrieval,
  non-owner refusal, readable empty/error states, keyboard accessibility,
  consistent layout, no private client/public payload leakage. Continue
  independent D1–D5 implementation and release usable slices as ready.

[UI product contract](docs/PRODUCT_UI.md), owner approval #304 comment
7678204908. This supersedes earlier deferral of optional UI work, not the
security, zero-cost or scientific requirements. No automatic model approval.

## Prior P0 — current-season data restoration (owner direction 2026-12-10)

Backfill real played RPL 2026/27 matches, restore remaining planned fixture
windows, then automate bounded refresh; prioritize usable fresh facts before
further optional interface/model work. Existing public exact-kickoff catalog
is stale and cannot accept invented times or restricted-source republication.
First slice: private current-only corroborated normalized observations from
RSSSF current-season copy-notice source and permitted MatchTV season calendar;
exclude all ambiguous/duplicate directed pairs, mismatching results and past
unscored fixtures independently. Retain append-only provenance; do not read
2025/26, write predictions or public rows. First protected import and independent live readback 2026-12-10: 235/240
agreed facts (135 scored, 100 calendar windows, 5 excluded). #435 delivered
these facts via the existing guarded owner console. #436 released and activated
2026-12-11: five separately corroborated gaps (one played result, four future
windows); independent live read-only owner RPC verification confirmed 240/240,
136 scored, 104 windows, all 30 rounds and 16 clubs, unchanged primary snapshot
and denied direct/non-owner access. This is coverage at observation/review time,
not exact kickoffs or official settlement. Continue existing bounded refresh
and expire elapsed unscored supplements. Keep eligible public transitions
separate. No new credential or spend.

## Next product boundary — usable private analytics (owner direction 2026-12-09)

The preliminary cycle is deployed and verified through winter state
([#419](https://github.com/StanleyLl0yd/FootballForecast/pull/419)–[#424](https://github.com/StanleyLl0yd/FootballForecast/pull/424)).
Do not reopen completed slices or invent additional preparatory work.
Priority below is execution order, not a new strict milestone or permission
to bypass safeguards; independent work may proceed when one item is blocked.

- [ ] **P0.6 — owner-facing private analytics.** Reuse the protected owner
  console and existing SQL reports to deliver actual forecast history, 1X2,
  expected goals, likely scores, O/U2.5, BTTS, lifecycle, exclusions,
  preliminary evaluation and same-cohort baseline deltas. Distinguish
  not-yet-played, unknown, disputed and preliminary results. Verify owner
  access and non-owner denial, no private client/public payload leakage and
  actual data retrieval. Owner-approved 2026-12-09: use the existing GitHub
  OAuth session and a single authenticated-only RPC checking current provider
  identity and session in PostgreSQL. Reuse scoped NOLOGIN roles and FORCE RLS;
  no direct private-table grants, broad service access, DB login or new secret.
  Direct server password/pooler activation is superseded. #430/#433/#435/#436
  are deployed; live scoped RPC retrieval and denial verified with internally
  simulated session context. Actual browser OAuth retrieval remains unobserved.
- [ ] **P0.7 — catalog freshness.** Last confirmed current-season public
  catalog read (2026-12-08): 136 fixtures, 103 finished, 33 overdue scheduled,
  zero future scheduled; latest row modification 2026-11-01. PitchAPI free
  current-only route is a candidate, blocked on an available free API key and
  real response verification. No guessed credentials, paid services,
  restricted routes or holdout refetch. Use independently corroborated
  eligible facts, bounded acquisition and existing publication safeguards.
  Keep public refresh independent of private forecasting; no stale-as-live UI.
- [ ] **P1.1 — actionable model decision.** Use existing four completed
  private challenger studies and comparable chronological cohorts to identify
  the most promising candidate. Privately summarize proper scores, coverage,
  uncertainty and tradeoffs against frozen champion; no unsupported ranking,
  repeat fixed studies, hidden tuning or automatic promotion. If earlier
  numeric outputs were not retained, document that limitation rather than
  fabricating results; justify any separate future experiment. Keep champion
  unchanged until appropriate prospective evidence and applicable approval.
- [ ] **P0.8 — observe actual operation.** First autonomous scheduled trigger,
  genuine corroborated schedule revision and actual post-match preliminary
  scoring remain unobserved. Verify them once when events occur; no redundant
  winter reruns. Continue bounded recurring operation, monitor failures and
  exclusions, preserve immutable originals and separately linked corrections.
- [ ] **P1.2 — useful team/Zenit analytics.** Present forecast factors, team
  form and league context from eligible data with honest limitations; prefer
  working owner-facing functionality to speculative feature enrichment.
  First team-oriented slice: original window forecast coverage, expected points,
  team-perspective goals and probability, and matched preliminary realized/model
  comparison for selected team/round (Zenit by default). No league-table
  extrapolation or new model/data acquisition. #433 forecast summary and
  #435/#436 current-season factual form are deployed. Connect the calendar to
  matching immutable original forecast cards and explicit coverage states.
- [ ] **Recovery risk review (#96).** Reassess the accepted absence of actual
  production backup now that immutable forecasts exist; plan a simple free
  private recovery path. No live export/upload, new secret or external
  account without applicable authorization. Not a retroactive acceptance gate.

Strict A6–A8 remain open. No model promotion, public forecasts, paid services,
holdout reuse, or changes to visibility or security boundaries are implied.
Optional feature/league expansion remains lower priority. See
[known limitations](docs/KNOWN_LIMITATIONS.md) and [checkpoint #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304).

## P0 — operational RPL forecasts and evaluation

**Owner-approved 2026-12-09:** deliver the separate preliminary date-window
cycle before further challenger studies. See [protocol](docs/M4_WINDOW_FORECASTS.md).
- [x] P0.1–3: dynamically discover individual future scheduled matches,
  accept reviewed calendar windows, reuse frozen model/verified club IDs,
  persist private immutable forecasts/abstentions with server clock and
  independent per-fixture transactions. #419 released; live 0020 installed.
  First R18 cycle 48255303998 stored eight initial rows (six forecasts/two
  abstentions), Zenit present, independent chronological/lineage checks PASS;
  repeat 48255651128 preserved all eight unchanged.
- [ ] P0.4: automatically observe updated windows and corroborate exact
  kickoff; preserve linked schedule revisions, do not overwrite early forecasts.
  Exact scheduled-time agreement from the permitted current-season MatchTV
  and bounded OpenFoot Starter day route is separate from actual kickoff.
  Frozen Poisson rates do not use kickoff: no duplicate model outputs.
  #420 released, 0021 installed, protected run 48267017537 and independent
  readback PASS; no unconfirmed exact time written. Real exact agreement
  awaits published times. #424 extends independent changed-day agreement and
  uncovered next-round admission with conservative single-day lead, no invented
  hour or duplicate predictions. Live 0023 installed; protected cycle
  [48286962247](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/48286962247)
  and independent readback PASS with original 6/2 partition unchanged. Real
  changed-day and exact-time observations remain pending; implementation and
  migration are complete, event-dependent verification is not.
- [ ] P0.5: automate post-match preliminary evaluation of original individual
  window forecasts. Compare current-season calendar score and free Starter
  result, require real server-time lead before even the reported match day,
  exclude adverse or unresolved results; keep actual-kickoff attestation and
  strict A6 distinct. #421 released, live 0022 installed and protected winter
  cycle 48274546576 PASS; actual game scoring still awaits played matches.

- [x] Real frozen private Poisson model, immutable A5 pre-match cohort:
  eight fixtures, six forecasts and two abstentions.
- [ ] Restore an eligible current-season catalog refresh when source and
  redistribution boundaries allow it. Live 2026-12-08 public SELECT confirmed
  catalog staleness (33 overdue scheduled, no future scheduled). Report the
  actual last row modification and overdue status to users; never equate
  missing catalog rows with missing football matches. Keep private M4
  acquisition and public catalog eligibility separate.
- [x] Preliminary provider-agreement evaluation and protected aggregate
  storage code integrated (#395–397). Keep known adverse/unresolved
  cases excluded; separate from formal A6 settlement.
- [x] #397 exact-main release and live 0018 applied; verified FORCE RLS,
  append-only triggers and zero client grants; 0017 absent.
- [x] Obtain actual preliminary metrics: #407 fixed exact binary float8
  readback after the first real computation refused at storage. Reviewed
  PG17 regression, exact-head 12/12 and exact-main 11/11 passed; release
  integrity 47818377366 confirmed all three live aliases. One protected
  recovery 47818483438 succeeded; independent SELECT-only verified one
  immutable private aggregate, bound to the exact run/attempt/code SHA and
  original R15 cohort. The eight captures, eight proofs and eight shadows,
  five FORCE-RLS tables and zero client grants remained unchanged. No
  metric values or actual inclusion count are public. Strict A6 remains
  open; no model approval, public forecasts or holdout use. Earlier source
  and storage refusals are retained in the
  [preliminary policy](docs/M4_A6_PRELIMINARY_EVALUATION.md).
- [ ] Extend the fixed first-cohort pipeline to new eligible future RPL
  fixtures, with bounded free source acquisition, exact directed identity,
  pre-kickoff immutable writes and honest abstentions. Reviewed round 17
  uses the same full-round validators. Dry-run 47344401614 refused at
  source/calendar acquisition; no records written. Separate source phases
  and allow one same-day range retry only on a valid authenticated empty
  OpenFoot response. #402 released; the R17 original cutoff passed with
  zero new captures. Do not retry R17 or backdate. Review the next eligible
  future cohort and secure recurring execution. R18 is scheduled for late
  February 2027, but exact independent kickoff minutes are not confirmed.
  Do not admit placeholder times. All full-round/identity/time gates remain
  mandatory for the separate strict tier, not preliminary window forecasts.
- [x] Extend the private date-window forecast report with the same likely
  scores, explicit score-grid tail, totals and BTTS derivations already used
  for strict A5 history. Verify synthetic PG17 and actual owner-only readback;
  no model refit, new storage, web grants or public forecast. #422 integrated;
  verified PostgreSQL reference and private live SELECT-only readback. Add
  latest schedule/result observation, original-only evaluation eligibility,
  explicit lifecycle and links from the protected dated status screen: #423
  released with verified private SQL report. Numeric owner web delivery remains
  open under P0.6.
- [ ] Repeat post-match preliminary evaluation; make results useful privately
  without adding unnecessary web privileges. The owner prospective screen
  shows the dated verified R15 storage outcome separately from the historical
  A5 snapshot; numeric metrics remain in the private database. Track
  corrections and exclusions. Recurring evaluation #413 released: reviewed round identities, actual
  coverage, independent aggregate cohorts and explicit adverse-result exclusions;
  disposable PG17 migration and competing writer tests passed. Live 0019 remains
  unapplied. No new round is admitted until verified.
  Owner-only SELECT reports for immutable forecast revisions (including Zenit)
  and stored preliminary metrics provide a private retrieval path without
  granting the web application access. Cumulative metrics weight by evaluated
  matches, not rounds. Both exact-head reports passed independent live SELECT-only
  verification; #416 released. Add practical private Poisson scoreline, goal
  total and both-teams-to-score derivations from the immutable forecast rates;
  keep the 0..8 tail explicit and abstentions null. No model or storage change.
  Strict A7 acceptance remains open.
- [ ] Complete remaining strict A6, A7 and A8 requirements when executable.
  #333 and #393/#394 are separate final verification work, not prerequisites
  for the preliminary or independent prospective pipeline.

## P1 — forecasting quality and useful analytics

- [x] Execute the targeted, pre-registered cold-start coverage study on
  fixtures with an unseen training club in the same five chronological
  development folds ([pre-registration #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7628884797),
  [SELECT-only query](research/sql/p1_development_cold_start_observation.sql)).
  Completed 2026-12-11; cohort and probability gates passed. Private outcomes
  remain private. Compare against league-only Poisson and uniform 1X2 on
  identical eligible fixtures, not against an abstention scored as zero.
  Research-only neutral venue priors require independently verified unseen
  identities; the strict frozen candidate still abstains. No model promotion,
  forecast write, holdout reuse or retrospective replacement of abstentions.
- [ ] Verify and integrate the isolated cold-start implementation, then
  establish a distinct prospective evaluation protocol before operational use.
  Do not repeat the fixed historical study or tune on its outcomes.

- [x] Execute the fixed two-season half-life Poisson challenger study
  privately on the accepted chronological development folds
  ([pre-registration #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7484648054);
  [reproducible SELECT-only query](research/sql/p1_development_poisson_decay2_observation.sql)).
  Completed 2026-12-07; historical reference reproduction checked, numeric
  results and actual model comparison remain private. Frozen M4 candidate,
  accepted M3 record, consumed holdout and prospective R15 unchanged.
  No challenger promotion or public performance claim.

- [x] Execute the fixed Dixon–Coles low-score correction study privately
  on the same chronological development folds
  ([pre-registration #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7485636371);
  [SELECT-only query](research/sql/p1_development_dixon_coles_observation.sql)).
  Completed 2026-12-07; exact paired-cohort and probability checks passed.
  One identical read-only retrieval retry was needed after response parsing
  failed. Numeric results remain private; no promotion or parameter tuning.
  Frozen candidate, R15 and consumed holdout unchanged.

- [x] Evaluate one fixed venue-pooled Poisson challenger with balanced exposure
  shrinkage on the identical five development folds
  ([pre-registration #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7513413026);
  [SELECT-only query](research/sql/p1_development_poisson_pooled_observation.sql)).
  Completed 2026-12-08; five-fold champion reproduction, paired coverage,
  known-team subset and probability checks passed. Private numeric results
  and model comparison are not published. One identical SELECT-only retrieval
  retry after response parsing failed. Frozen champion and holdout unchanged.

- [x] Execute the fixed outcome-only Elo–Davidson 1X2 challenger study
  ([pre-registration #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7513900109);
  [SELECT-only query](research/sql/p1_development_elo_davidson_observation.sql)).
  Completed 2026-12-08; five-fold champion reproduction, 1197 paired
  validation fixtures, known-team subset and probability checks passed.
  One initial SQL alias syntax refusal corrected without changing the model.
  Private numeric results and model comparison are not published. No
  validation-season rating updates, tuning, holdout/prospective access,
  model promotion or scoreline/xG claim.

Use a frozen champion and incremental challengers: Poisson, Dixon–Coles,
Elo/dynamic strength, time decay, then feature-based models where warranted.
Compare on common eligible chronological cohorts with Log Loss, Brier, RPS,
calibration, coverage, abstentions and uncertainty; retain the simpler model
if equally good. No hidden tuning on the consumed 2025/26 holdout or fixed
prospective evaluation cohort. Add useful 1X2, expected goals, likely scores,
goal totals, forecast explanations/history, team and Zenit analytics;
market comparison only on reliable properly timed odds.

## P2 — data and features

Improve eligible historical coverage and player/squad/coach/rest/weather/xG
or tactical features when evidence supports incremental value. Missing optional
features do not block P0/P1. Keep no-cost sources and honest temporal provenance.

## P3 — expansion and optional research

Additional leagues and advanced models only after practical RPL maturity.
Archive-level cryptographic research, extensive evidence systems and #284
tactical hypotheses are optional, not prerequisites for P0. Keep deferred
backup/recovery #96 and reachability #6 tracked with accepted limitations.

## Accepted milestones and historical evidence

M0 (2026-10-29), M1 (#124, 2026-11-02), M2 (#182, 2026-11-09), and M3
(#271, 2026-11-11) remain accepted, with their original limitations.
M3 is NON_STRICT_RETROSPECTIVE. Never reopen the consumed 2025/26 holdout.
The historical detailed checklist below is retained for traceability.
Dated statuses, preparations, and source restrictions in archived notes
must be read in their historical scope; current policy and actual GitHub
state control the next action.

## Archived 2026-11-11 status and earlier evidence

M3 [#271](https://github.com/StanleyLl0yd/FootballForecast/issues/271) CLOSED 2026-11-11, A1–A8 accepted 8/8 after two independent full repository-wide audits, exact-main 11/11 PASS, Vercel exact-main promotion and explicit owner residual-risk acceptance. Its A3–A6 evidence is NON_STRICT_RETROSPECTIVE, never strict historical as-of. M4 [#304](https://github.com/StanleyLl0yd/FootballForecast/issues/304) is OPEN for private prospective-only RPL shadow preparation; **no public forecasts or production model approval**. Consumed 2025/26 holdout is permanently off limits. Dated statuses below are archival, not reopening M3.

M3-A3 2026-11-10 gaps 2021/22+2022/23: [six hand-chosen official RFS match anchors](docs/M3_TWO_SEASON_SIX_RFS_ANCHORS_REPRODUCTION_2026-11-10.md) matched existing private anonymous seven-season club masks, direction, retrospectively published UTC-minute schedules and official scores **6/6** in SELECT-only aggregate. Krylia across 2 events and Torpedo across 3 reuse one opaque private ID each, without exporting IDs. **Pari NN–Torpedo 2023-03-19 played 1:1 but later officially awarded 0:3**, which the source mirrors: mandatory played-versus-awarded gate. This is **not 480 newly certified RPL matches** and does not clear source rights, original UTC/first-serving, club legal identity or eligible training. [Public-safe receipt](docs/M3_TWO_SEASON_SIX_RFS_ANCHORS_EVIDENCE.json). A3 OPEN, M3 2/8.

M3-A3 2026-11-10 score-free public-to-private fixture graph: five pinned public CC0 development seasons give **1,063 reciprocal date/direction/seven-year-mask singleton seeds**, then **137 ambiguous fixtures resolved by internally consistent anonymous 25-club alias graph**, yielding **1,200/1,200 unique structural correspondences and zero score mismatches checked only afterward**. No private match/team IDs, individual scores or private source rows exported; one known *public-only hypothetical* 2023/24 Spartak/Sochi correction, no source edits. This **does not certify** played goals, legal club identity, original actual kickoff/first-serving UTC, source rights, two missing seasons, any eligible training rows or M3 acceptance. [Evidence](docs/M3_SCORE_FREE_FIXTURE_GRAPH_EVIDENCE.json) · [reproduction](docs/M3_SCORE_FREE_FIXTURE_GRAPH_REPRODUCTION_2026-11-10.md) · [#271](https://github.com/StanleyLl0yd/FootballForecast/issues/271). A3 OPEN; M3 2/8.

M3-A3 2026-11-10 five-season independent CC0/public vs private source aggregates: **1,200/1,200** provider-finished and public rows checked across 2018/19, 2019/20, 2020/21, 2023/24, 2024/25. Four seasons have exactly equal **date+directed-score histograms**. 2023/24 has L1=2 caused at aggregate level by the independently documented erroneous public Spartak/Sochi direction; a **public-only simulated reversal** reduces histogram L1 to 0, with no source modifications. This does **not** certify 1,200 played goals, provider club-ID mapping, original timestamps, rights or model readiness. [Aggregate receipt](docs/M3_FIVE_SEASON_DATE_SCORE_HISTOGRAM_EVIDENCE.json) · [reproduction](docs/M3_FIVE_SEASON_DATE_SCORE_HISTOGRAM_REPRODUCTION_2026-11-10.md). A3 OPEN; M3 2/8.

M3-A3 anonymous distribution crosscheck (2026-11-10): Five pinned public CC0 development-season archives (5×240) compared via private SELECT-only scoreline histogram aggregates. Four seasons agree exactly; 2023/24 L1=2 (two divergent bins), explained at the distribution level by a **hypothetical public-only correction** of the independently documented Sochi–Spartak direction error (L1 becomes 0). No public/private source mutation, private bucket/ID export, played-status proof, original publication timestamp, rights clearance or training authorization. [Evidence](docs/M3_FIVE_SEASON_CC0_SCORELINE_HISTOGRAM_EVIDENCE.json) · [reproduction](docs/M3_FIVE_SEASON_CC0_SCORELINE_HISTOGRAM_REPRODUCTION_2026-11-10.md); **M3 remains 2/8 A3 OPEN**.

M3-A3 2026-11-10 first-party score-shape crosscheck: six previously anchored 2023/24 official RFS fixtures now have **6/6 exact-minute anonymous private score-shape agreements** under SELECT-only private aggregation; four **dated pre-match referee notices** name all six fixtures. Public scores are **retrospective official results**, not authenticated played goals; page display dates do not prove original first serving or kickoff UTC. No private IDs/rows/results exported, no training or M3 gate acceptance. [Public-safe receipt](docs/M3_SIX_OFFICIAL_SCORE_SHAPE_EVIDENCE.json) · [SQL/reproduction](docs/M3_SIX_OFFICIAL_SCORE_SHAPE_REPRODUCTION_2026-11-10.md) · [M3 #271](https://github.com/StanleyLl0yd/FootballForecast/issues/271). **M3 2/8 OPEN**.

## M3 parallel research backlog · tactical features (2026-11-10)

[#284](https://github.com/StanleyLl0yd/FootballForecast/issues/284) records 13 **unvalidated** player-compatibility, pressing, score-state, set-piece and substitution hypotheses from selected [СБГ Аналитика](https://t.me/s/sbganalitica) analysis and the owner's research handoff. [Readable protocol](docs/TACTICAL_HYPOTHESES_2026-11-10.md) · [machine-readable registry](docs/TACTICAL_HYPOTHESIS_REGISTRY_2026-11-10.json). **Research design only**, no approved tactical features or verified as-of event/tracking/player data. Continue [M3 #271](https://github.com/StanleyLl0yd/FootballForecast/issues/271) **A3** historical eligibility first, then at most pre-registered, five-fold challenger studies with matching data/source rights. 2025/26 one-use holdout, existing M2 escrow/RLS and production model remain untouched. This backlog **does not advance M3 acceptance (2/8)**.

M3-A3 calendar-mask continuation: eight public anomaly/swap event dates matched **unique anonymous private seven-season participation-mask role candidates** (8/8; six one-sided technical dates, two Sochi swap dates with an eight-club-ambiguous all-season opponent profile). Owner-only read-only UI now summarizes this together with the 16/16 profile histogram; no names assigned to private IDs, no verified UTC/local conversion, on-field score, source rights or eligible training rows. [Evidence](docs/M3_CALENDAR_MASK_CROSSCHECK_2026-11-09.md). **M3 remains 2/8 OPEN**.

M3-A3 additional bounded evidence: [seven-season membership signature audit](docs/M3_MEMBERSHIP_SIGNATURE_AUDIT_2026-11-09.md) compared full public and private 7-bit club-season profile histograms, 16/16 matched, 12 singleton-profile and 14 ambiguous-profile clubs. This is aggregate source topology **without** private ID mapping, per-fixture played-goal/time verification or real training authorization; **M3 remains 2/8 OPEN**.

The owner explicitly accepted the two complete M2 audits and disclosed exceptions ([#182](https://github.com/StanleyLl0yd/FootballForecast/issues/182), [audit](docs/M2_EXIT_AUDIT_2026-11-09.md)). This closes the research milestone, **not** production model approval. Protected main after #267 was `0d33cb03f2a2e023de3c3a9146f107e67e5fa369`, post-merge 10/10 PASS, Vercel READY / fra1 / three exact-SHA aliases. The stale deployment issue [#266](https://github.com/StanleyLl0yd/FootballForecast/issues/266) remains open.

The sole one-use [2025/26 study run #42590191735](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/42590191735) has 182 eligible outcomes and 58 abstentions among 240 finished fixtures. No repeat/re-scoring/tuning on the consumed holdout; private metrics stay private. Non-strict retrospective day-only study, missing verbatim CSV archive, no verified historical kickoffs/as-of, incomplete played-vs-awarded match reconciliation, selective coverage and no bookmaker comparison remain accepted limitations. No public forecasts or 2025/26 reuse. On 2026-11-09 the owner separately authorized **M3 private development-only research**, tracked by [#271](https://github.com/StanleyLl0yd/FootballForecast/issues/271). Authenticated non-owner browser denial remains unobserved.

The OPEN/4/8/5/8 notes and older **M3 prohibited** remarks below are **dated historical checkpoints**, superseded by M2 acceptance and M3 authorization. They do not authorize reusing the consumed holdout, real model fitting without eligibility or forecast publication.

## M2 2025/26 label-source eligibility and cross-provider identity — 2026-11-09

Independent pre-kickoff name-to-model aliases now have a pure provider-agnostic candidate, distinct from the legacy 2024 provider-ID commitment. Live OpenFoot RPL catalogue identifies FotMob/Unlicensed-Beta upstream, OpenFootball has no Russian 2025/26 archive at its pinned revision, and private-only Football-Data.co.uk remains a restricted **unapproved** alternative. [Source review](docs/M2_2025_HOLDOUT_SOURCE_REVIEW.json) and [protocol](docs/M2_OPENFOOTBALL_PROTOCOL.md#provider-independent-frozen-official-roster-identity-2026-11-09). No heldout data or source bytes read, no source approved, no immutable study lock or evaluation. **M2 5/8 OPEN.**

## M2 public dashboard accuracy and source attribution — 2026-11-05

Public dashboard now displays active M2 5/8 instead of stale M1, distinguishes the existing 2024/25–2026/27 public catalog from the private seven-season historical archive, and labels Poisson train-only and 2025/26 performance unmeasured. Existing CC BY attribution on public match data remains unchanged. No private content exposed, OAuth/RLS unchanged, no holdout labels or model predictions touched.

## M2 pre-holdout team mapping, synthetic-only — 2026-11-05

Pure train-derived source/team-to-fixed-model crosswalk prepared. It binds 16 immutable 2024/25 identities and a separately documented fixed 2025/26 roster without using heldout results; only a hash/count receipt may leave the future protected runner. Real mapping, source rights, independent roster attestation, study lock and single-use evaluation are **not yet completed**. [Protocol](docs/M2_OPENFOOTBALL_PROTOCOL.md#immutable-train-derived-team-crosswalk-preparation--2026-11-05). **M2 5/8 OPEN.**

## M2 independent-source evaluator, synthetic-only preparation — 2026-11-05

The new pure `openfootball_evaluate.py` scorer binds the frozen train-only model to a **different, independently pinned** 2025/26 source/snapshot/crosswalk; the legacy evaluator remains unchanged. Unit tests exercise outcome metrics, promoted-club abstention and bad-source/awarded/UTC/calendar refusals. **No real 2025/26 data, no study-lock approval, no model training or benchmarks. M2 remains 5/8 OPEN.** [Protocol](docs/M2_OPENFOOTBALL_PROTOCOL.md#source-independent-202526-evaluation-contract--2026-11-05-preparation-only).

## M2 owner-facing research UI accepted — 2026-11-05

**M2 актуальная приёмка (05.11.2026): 5/8, OPEN.** Владелец подтвердил реальный вход через GitHub и доступ к защищённому `/admin/research`; приватное окно без сессии перенаправляется на `/login`. Сервисные переменные Supabase/Vercel проверены, production `dpl_HL1zubyys1rZe6MfMf1WRijfK1tg` READY в `fra1` на `99d1b424c96e04eb75a853daa7225154bd14770e` и основной alias подтверждён. Проверка реального входа **чужого авторизованного** GitHub-аккаунта не выполнялась (unit-тесты отказа существуют). Временные токены управления отозваны владельцем. 2025/26 закрыт, study lock и оценка не утверждены; M3 запрещён. Подтверждение: [issue #182](https://github.com/StanleyLl0yd/FootballForecast/issues/182#issuecomment-6659061668).

Осталось три критерия M2: разрешённая однократная независимая оценка на 2025/26 после подтверждения пригодности источника; защищённый immutable study lock и исследовательский отчёт; два полных repository-wide exit-аудита с окончательной приёмкой владельцем. Выполненное в браузере не служит разрешением читать holdout или публиковать прогнозы.

## M2 shared development-season guard for market/revision comparisons — 2026-11-05

Three pure research modules now use one UTC season-window contract; the synthetic bookmaker comparator also rejects a forecast whose kickoff lies outside its declared validation season, even if the pre-game midnight cutoff is otherwise consistent. The 2019/20 July extension is preserved. No real market quotes or model scores were accessed, 2025/26 remains sealed, no new training or accuracy claims. **M2 4/8 OPEN; M3 prohibited.**

## M2 source-rights distinctions and revision season-date gate — 2026-11-05

The pure synthetic result-revision selector now rejects kickoffs mislabelled as a different development season, retaining the exceptional July 2020 end of 2019/20. Separate [public rights review](docs/M2_HISTORICAL_SOURCE_RIGHTS_GATE_EVIDENCE.json) distinguishes a CC0 repository declaration from independent original-source authorization and does not treat RFS/RSSSF site publication as bulk machine-use permission. No automatic import, private fixture crosswalk, new model, 2025/26 holdout read, or M2 acceptance change. **M2 4/8 OPEN; M3 prohibited.**

## M2 historical result revision and played-goal safety — 2026-11-05

Official RFS disciplinary and appeal notices and independent RSSSF archives establish an actually played 2022/23 match whose official result changed later. Development features now refuse unknown/awarded score origins, and a synthetic pure revision timeline helper separates on-field goals from official-table status. [Public evidence and unresolved historical first-serving UTC](docs/M2_PUBLIC_RPL_RESULT_REVISION_EVIDENCE.json). No private mapping, database mutation, real fit, held-out evaluation or acceptance-count change. **M2 4/8 OPEN; M3 prohibited.**

## M2 hourly weather and bounded model-horizon negative gates — 2026-11-05

Pure research-only preflight rejects fractional-hour valid instants and implausibly old forecast runs outside an explicit per-model declared horizon (24–384h). Current JMA nominal updates and historical Open-Meteo fixed lead values do **not** authenticate first original serving. No real match weather, source admission, model training, holdout access or M2 acceptance change. **M2 4/8 OPEN**.

## M2 non-operational stadium coordinate reference pairs — 2026-11-05

For the two independently confirmed swapped 2023/24 played venues, separate architectural and stadium-directory location listings agree within approximately 20 metres. [Bounded public evidence](docs/M2_CC0_RPL_ANOMALY_CORROBORATION_EVIDENCE.json) is a reference-point candidate, not an authenticated historical pitch coordinate, forecast grid, original product first-serving time, source-rights clearance, private fixture join or model-use permission. No DB/model/holdout access; **M2 4/8 OPEN**.

## M2 match-level historical venue proof — 2026-11-05

Two specific swapped 2023/24 fixtures now have dated official pre-match stadium notices and independent played-venue reports: 16 Sep 2023 (round 8, Открытие Банк Арена in Moscow) and 13 Apr 2024 (round 24, Фишт in Sochi). [Evidence](docs/M2_CC0_RPL_ANOMALY_CORROBORATION_EVIDENCE.json) is public, bounded, no private team IDs/scores, and only establishes *two* actual match venues. Exact coordinates, first source-serving UTC time, whole-season venues, lawful model-use rights, private fixture mapping and historical weather availability remain unverified. Original archives and 2025/26 holdout unchanged; no model fit; **M2 4/8 OPEN**.

## M2 independently corroborated CC0 anomalies — 2026-11-05

Pinned publisher data revealed a **specific 2023/24 direction error**: line 113 (matchday 8, 2023-09-16) retains the pre-reversal home/away schedule, creating the duplicate directed pair with line 328. The [home club's dated 2023-09-07 official swap notice](https://pfcsochi.ru/news/2023-2024/rfs-i-rpl-soglasovali-perenos-matchey-mezhdu-sochi-i-spartakom/), [RFS season calendar](https://www.rfs.ru/tournament/1434/calendar?round_id=18568), and [independent played-result record](https://www.championat.com/football/_russiapl/tournament/5441/match/1101821/) independently verify that this archived home/away direction is wrong. The publisher file and private snapshots were **not corrected or changed**; only the single public anomaly is corroborated, not the remainder of the season.

The six explicit `awarded` observations (four in 2019/20, two in 2020/21) were individually checked against external non-played/technical-result reports, with season, date, round, zero-based public archive ordinal and evidence link preserved **without recording provider club names, scores, or private IDs**. See the [append-only independent anomaly receipt](docs/M2_CC0_RPL_ANOMALY_CORROBORATION_EVIDENCE.json). These six results **cannot be used as played-goal training targets**. Neither the direction finding nor this adjudication authorizes source auto-repair, cross-provider identity mapping, backdating first publication, new model fitting, or opening sealed 2025/26. M2 remains 4/8.


## M2 five CC0 historical RPL source shape snapshots — 2026-11-05

Read-only original-repository, content-SHA-pinned evidence confirms 1,200 structurally present RPL fixtures across five 2018/19–2024/25 development seasons, **not 1,200 eligible played-score training rows**: 2019/20 contains four and 2020/21 two explicitly awarded results; 2023/24 Football.TXT has only 239 unique home/away pairings out of 240. Individual original kickoff/publication times and rights of upstream contributions are not independently verified. 2021/22 and 2022/23 are missing from the two checked CC0 repositories, not from the wider internet. [Research-only evidence](docs/M2_CC0_RPL_DEVELOPMENT_SOURCE_SHAPE_EVIDENCE.json); no private match read, model fitting, or 2025/26 holdout access. M2 4/8 OPEN.

## M2 synthetic weather candidate preflight and SStats specification status — 2026-11-05

A pure 26-test synthetic gate now refuses RPL historical weather without pre-cutoff source availability, verified venue validity and source rights; it **never** authorizes model admission. Official SStats docs expose `/Ls/Leagues` but its bounded query parameters, complete downloadable specification, and training rights remain unverified. No new SStats request, source data import, model fitting or holdout read. M2 4/8 OPEN; M3 unauthorized. [Details](docs/RPL_SEVEN_SEASON_ENRICHMENT_SOURCES.md).

## M2 bounded SStats catalog transfer-integrity finding — 2026-11-03

Protected [owner run #41697495298](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41697495298) safely classified HTTP200 catalog as JSON-prefixed, invalid JSON with **exactly 1,500,000 captured bytes**, equal to the configured maximum. Curl exit code was discarded by `|| true`, therefore successful full transfer cannot be attested and size-cap truncation is likely; no claim that SStats itself sends malformed JSON. Subsequent guarded source workflows must check nonzero curl status and fail closed as inconclusive transfer (all four bounded GETs). Do not raise the 1.5MB cap or repeat a large catalog download until endpoint/pagination/rights are independently qualified. No games, odds, model fitting or holdout reads. M2 4/8 OPEN; M3 forbidden. [Aggregate evidence](docs/M2_FREE_SOURCE_ENRICHMENT_OBSERVATION_EVIDENCE.json).

## M2 real seven-year JMA GSM city-reference receipt — 2026-11-03

Protected owner [run #41695184408](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41695184408): 7/7 full fixed reference dates, 168/168 non-null hourly temperature fields (August 1, 2018–2024; Saint Petersburg city, not stadium). No historical model-run issuance time, real RPL match joining or weather training permission. Protected repeat [SStats #41695180516](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41695180516) remained INCONCLUSIVE_SCHEMA; follow up by classifying non-JSON payloads using only size/type/SHA, no raw provider content. Holdout 2025/26 sealed; M2 4/8 OPEN; M3 prohibited. [Aggregate receipt](docs/M2_FREE_SOURCE_ENRICHMENT_OBSERVATION_EVIDENCE.json).

## M2 JMA GSM historical weather-year reference discovery — prepared 2026-11-03

Documentation confirms JMA GSM/MSM previous-run archive began in 2018. Add seven-owner-only fixed-reference-date GETs from 2018–2024 with a strict 24-hour-lead temp count-only validator and explicit per-year HTTP/shape statuses. Real full-season match venue coverage **not proven**; do not attach city reference temperatures to stadium matches, infer historical forecast issuance or train real weather models. Protected owner `/m2-weather-seven-years` completed; only bounded aggregate evidence is pinned. No sealed holdout, M3, paid API or public match data.

## M2 first actual external enrichment discovery results — 2026-11-03

Exact-main protected source jobs: SStats public official catalog #41690706216 **HTTP200 / INCONCLUSIVE_SCHEMA** (no historical games requested, no historical RPL API coverage claim), Open-Meteo Previous Runs #41690713868 **24/24 non-null fixed-lead hourly temperature values** for a Saint Petersburg reference location on 2024-08-01 (no match venue attestation, historical run ID or model inclusion). SHA-only evidence in [docs/M2_FREE_SOURCE_ENRICHMENT_OBSERVATION_EVIDENCE.json](docs/M2_FREE_SOURCE_ENRICHMENT_OBSERVATION_EVIDENCE.json). New safe JSON envelope diagnostic for SStats prepares one bounded retry. Still no new multi-season model training, historical bookmaker quote validation or holdout access.

## M2 bounded free multi-provider discovery — 2026-11-03

Official documentation reviewed for SStats.net public anonymous API (30 requests/minute/IP, league and match list endpoints), public RPL 2022/23 page, and Open-Meteo Previous Runs fixed 24-hour-lead forecasts (CC BY 4.0, noncommercial call caps). Owner-only [discovery workflow](.github/workflows/m2-enrichment-source-discovery.yml) adds a maximum of two SStats metadata/sample GETs and one Open-Meteo reference point GET; no raw source rows, data import, historical bookmaker performance claim or sealed holdout access. Exact API RPL coverage, rights for model training, venue history and forecast issuance remain gates. See [source qualification](docs/RPL_SEVEN_SEASON_ENRICHMENT_SOURCES.md) and [machine-readable plan](docs/RPL_SEVEN_SEASON_ENRICHMENT_PLAN.json).

## M2 seven-season enrichment source coverage VERIFIED (first pages only) — 2026-11-03

Protected owner [run #41674569785](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41674569785) read 7×50 first-page match records, confirmed 26 unique club IDs with adjacent overlaps 14/14/14/13/14/13 (**82** shared-ID name matches, zero name conflicts), and observed **0/350 nonempty candidate fields** for venues, cities, surface, weather, staff, lineups, players, xG, shots and odds. These are **sampled keys only**; full-season richness and independent club identity remain unproven. Next qualify SStats.net official free API for RPL extended match statistics and historical odds, Wikidata/TheSportsDB for dated venue and personnel identity, and Open-Meteo for historical as-of weather forecasts from ~2022. Preserve no-data/no-train/no-holdout guarantees. [Pinned aggregate-only receipt](docs/M2_RPL_TEAM_IDENTITY_SAMPLE_EVIDENCE.json) · [Prioritized enrichment matrix](docs/RPL_SEVEN_SEASON_ENRICHMENT_SOURCES.md).

## M2 owner-only historical club identity consistency discovery — 2026-11-03

Prepare a bounded seven-GET Starter-only private club-ID/name continuity audit; compare with previously verified private SQL aggregates (26 unique IDs, 19 multi-season, 8 in all seven; adjacent overlaps 14/14/14/13/14/13). No public team identifiers/names, no automatic aliases or extra data source and no holdout access. Even a perfect source-name match is not independent club identity evidence; remain unapproved until a cross-provider corroboration policy is reviewed.

## M2 seven-season development-fold and market-benchmark foundation — 2026-11-03

New pure synthetic-tested [five expanding development folds and paired H/D/A bookmaker comparator](docs/RPL_SEVEN_SEASON_DEVELOPMENT_PROTOCOL.md). Fixed validation seasons 2020/21–2024/25 (five × 240). No real new-model fitting, calibration, historical odds sourcing, holdout evaluation or production predictions authorized. Actual private adjacent-year source-team-ID overlap counts are 14/14/14/13/14/13 of 16: require independently reviewed identity continuity before cross-season training. Bookmaker outperformance is **not** established; compare only matched timestamp-authenticated, vig-adjusted quotes with Log Loss/Brier/RPS. M2 remains 4/8 OPEN and M3 forbidden.

## M2 seven-season private source archive VERIFIED — 2026-11-03

Protected owner [import #41668066639](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41668066639) completed **7 immutable private snapshots / 1,680 scored matches** in Supabase Frankfurt (2018/19–2024/25). Independent SQL readback confirms 240 finished matches and 16 clubs per season, source-only roles, FORCE RLS and denied anon/authenticated/service_role access, original 1 train-only M2 model unchanged and 0 public forecasts. The actual normalized archive fingerprint is pinned in [M2 private history evidence](docs/M2_PRIVATE_RPL_HISTORY_EVIDENCE.json); no raw provider rows in Git. Development-only [temporal feature protocol](docs/RPL_SEVEN_SEASON_TEMPORAL_FEATURES.md) now uses prior-day match history and excludes the sealed 2025/26 cohort. Do not treat retrospective data as authenticated historical as-of evidence. Existing M2 4/8 OPEN and M3 prohibition remain unchanged.

## M2 guarded private historical source importer — completed and independently verified

Added owner-only manual GitHub Actions seven-season historical import with 119 throttled free Starter requests, cross-team checking, canonical SHA receipts, a second Python validation layer and an atomic append-only Supabase transaction. No old Poisson model refit or sealed 2025/26 access. Executed in protected owner run #41668066639; independently verified **7 immutable snapshots and 1,680 matches** in Supabase Frankfurt, 0 public forecasts. See [private history contract](docs/M2_PRIVATE_RPL_HISTORY.md).

## M2 seven-season full historical score verification — 2026-11-03

Owner run [#41662712300](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41662712300) cross-confirmed 1,680/1,680 finished RPL development matches and nested final goals across 7 seasons (7×240), using 119 bounded free Starter requests. No sealed 2025/26 label was fetched. A private, append-only candidate history store with no model approval is introduced; never change the fixed M2 baseline or read held-out results before independent study lock. See [private history plan](docs/M2_PRIVATE_RPL_HISTORY.md).

M2 real protected training-only escrow ACCEPTED AS TECHNICAL EVIDENCE (2026-11-03; not M2 criterion acceptance): PR #220 merged protected, exact-main 10/10 PASS, Supabase Frankfurt migration `20261103125026_m2_private_openfootball_model_escrow` applied; owner run #41639171388 persisted exactly 1 private model (1447 bytes) with DB SHA256 verification matching two prior OpenFootball CC0 2024/25 replays, all client/service-role permissions denied, RLS+append-only triggers verified. Aggregate receipt securely anchored in Git, but **NOT a pre-holdout study lock**: independent 2025/26 evaluation source and owner research authenticated-browser acceptance still outstanding. No holdout read or predictions, M2 **4/8 OPEN**, M3 forbidden.
M2 source-rights and private model storage (2026-11-03): verified protected OpenFoot catalogue #41635173009 identifies RPL FotMob as `Unlicensed-Beta`; upstream terms do not authorize automatic production import. Added fail-closed catalog classification and prepared private append-only RLS model escrow for pinned OpenFootball 2024/25 train-only coefficients, protected manual GH runner, aggregate SHA evidence. Real DB migration/run/protected Git anchor still require verification; 2025/26 holdout remains sealed. M2 4/8 OPEN.
M2 free RPL 2026/27 source validation (2026-11-03): protected owner run #41632612945 confirmed 240/240 cross-confirmed fixtures across 16 free Starter team filters (104 finished / 136 scheduled, 0 missing UTC kickoff, 16/16 source metadata presence), still `STRUCTURALLY_COMPLETE_UNAPPROVED`. Added one owner-only exact issue-command authenticated free Starter `/v1/competitions` source licence/attribution audit; no provider rows/credentials/holdout. Source rights and independent score/time accuracy gates remain. M2 4/8 OPEN.
M2 Starter team-filter fallback (2026-11-03): protected #41631229550 reached first round but returned an ambiguous old preflight stop (not proof of invalid key). Implemented a separate manual owner-only 17-GET free team-filter source coverage audit using 16 club IDs resolved from a validated season page, with paired-team matching and no raw artifacts/pagination/holdout. First-round preflight now emits safe cause flags. Actual current RPL coverage remains pending; M2 4/8 OPEN.
M2 free-source coverage paging gate (2026-11-03): owner protected run #41628766870 verified authenticated free OpenFoot Starter returned a 50-finished-match default page / 16 clubs, not a complete RPL 2026/27 feed. Public OpenAPI documents default limit 50 and Developer-only cursor; no paid pagination. Prepared one new manual input `AUDIT_OPENFOOT_ROUNDS` (or exact owner-only #182 comment `/m2-openfoot-rounds`) in the same source-observation workflow: at most 30 ordinary free `round` filters, aggregate-only, no secrets or provider rows in logs, no holdout/model/public writes. Approval and actual execution pending. M2 4/8 OPEN.
M2 private free Starter API check (2026-11-03): owner-only manual one-shot authenticated RPL 2026/27 observation added to existing research workflow; requires private GitHub free-tier API key and exact confirmation, otherwise no request. A 240/16 result would still require independent quality/rights/temporal approval. No holdout access, model publication or production writes. M2 4/8 OPEN; M3 forbidden.
# Roadmap

## Personal forecasting research direction (owner, 2026-11-03)

The owner prioritizes a private, noncommercial RPL research laboratory over a public forecasting product. Research candidate horizon: 2018/19–2024/25 (up to 1,680 scheduled matches); 2025/26 remains sealed; 2026/27 is prospective only. Develop leakage-safe chronological team, coach, player, venue, weather and market-odds features, compare probabilistic forecasts against contemporaneous vig-adjusted bookmaker baselines with Log Loss/RPS/Brier and honest uncertainty. First executable deliverable is a manual, owner-only seven-season **sample** discovery against free OpenFoot Starter with no row retention (real owner run #41648185988: 7×50 finished matches, 16 clubs in each sample, pagination restricted; no complete season inferred). Next owner-only structured audit: 7×16 free club-filter pages, 119 total GETs or holdout access. See [research strategy](docs/RPL_PRIVATE_RESEARCH_STRATEGY.md) and [machine-readable discovery plan](docs/M2_SEVEN_SEASON_DISCOVERY_PLAN.json). Actual full source run #41651058492 cross-confirmed 7×240 unique historical fixtures on free Starter, with 0/1680 valid goal pairs at the initially expected top-level keys. Owner [single-request score probe #41652739590](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41652739590) confirmed nested `score.home`/`score.away` on 50/50 2018/19 sample rows. Full seven-season score replay PASSED in owner run #41662712300 (1,680/1,680). No new fitted model or feature set is approved by this change; existing M2 4/8 and M3 ban are preserved.


Updated 2026-11-03. Milestone acceptance requires verification, not code presence.

M2 OpenFootball model-lock preparation (2026-11-03): the canonical private in-memory coefficient codec now supports protocol-explicit OpenFootball calendar-only model fingerprints, rejecting legacy/calendar substitution. Synthetic tests only; no persisted model or immutable approved lock. Football-Data.co.uk advertises archived 2025/26 Russia CSV but remains **restricted-reference only** under the existing source registry, not an approved evaluation input (no holdout labels accessed). 2026/27 source still missing, M2 4/8 OPEN, M3 prohibited.

## M1 — RPL data foundation (ACCEPTED 2026-11-02)

- [x] Owner accepted [M1 issue #124](https://github.com/StanleyLl0yd/FootballForecast/issues/124) after two distinct full 232/232 **internal** technical audit passes, findings disposition and exact-main CI/Security/CodeQL/browser verification; no outside auditor signatures claimed.
- [x] At acceptance: three three-season Footbolno CC BY 4.0 data roles (2024/25 train candidate, 2025/26 sealed holdout, 2026/27 current); four immutable full 720-row revisions (2880 private records), two byte observations, 616 public canonical matches (583 finished, 33 scheduled), seven guarded current-season result events, zero forecasts. Live counts are a dated observation, not fixed perpetual invariants.
- [x] Protected $0-only source synchronization, immutable provenance, 15/15 RLS, client read/write denials, sealed holdout unchanged, server-enforced squash-only main, no bypasses, exact-main Frankfurt production READY.
- [x] Accepted remaining non-gating risks [#6](https://github.com/StanleyLl0yd/FootballForecast/issues/6) (mobile reachability), [#8](https://github.com/StanleyLl0yd/FootballForecast/issues/8) (controlled dev-only advisory), [#96](https://github.com/StanleyLl0yd/FootballForecast/issues/96) (production recovery). These remain **open, not fixed**.

**M2 is OPEN, owner-authorized 2026-11-02** ([issue #182](https://github.com/StanleyLl0yd/FootballForecast/issues/182)). The fixed independent-Poisson study must be pre-registered before any real-data training, with 2025/26 sealed. M3 remains not authorized. Two real ephemeral train-only fits reproduced the same fingerprint; no approved or retained model and no public forecast exists. Historical pre-match publication timestamps and independent calibration remain unproven.

M2 protected training input implemented in [PR #184](https://github.com/StanleyLl0yd/FootballForecast/pull/184), protected squash merge, exact-head 10/10 PASS. The 11th Supabase Frankfurt migration is applied, live aggregate SELECT confirms 240/240 2024/25 training records, 16 clubs with 30 games each, 0 non-training rows and 0 published forecasts. [Read-only contract](docs/M2_TRAINING_INPUT.md). No real fitted model or opened holdout; four remaining #182 tasks after conditional model-family deferral; source/holdout/immutable-evidence gates remain unaccepted.

M2 new OpenFootball real train-only repeatability proof (2026-11-03): two owner-triggered protected job runs #41601074078 and #41601164752 both PASS on exact main `b7812c531a7284a4db58c34ed77af8adeecf8d1f`, identical aggregate receipt SHA `381159c8928283c6f3d9a2b75bda4ee53d1b9a41f31184d5cd9a14ec267306b6`, same 240/16 cohort, model/train/source digests. [Recorded safe allowlisted evidence](docs/M2_OPENFOOTBALL_TRAIN_REPLAY_EVIDENCE.json), **TRAIN_ONLY_UNAPPROVED**, no model escrow, historical-as-of proof or holdout evaluation, M2 4/8.

M2 source-observation result (2026-11-03): protected owner run [#41613346756](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/41613346756) returned OpenFootball pinned 240/16, public OpenFoot demo only 5 finished records / 10 clubs, and a zero-record **single-day** SportScore RPL observation. Persisted only [closed-schema aggregate SHA evidence](docs/M2_PUBLIC_SOURCE_OBSERVATION_EVIDENCE.json), displayed after owner login; these observations establish neither a 2026/27 full fixture feed nor a licensed, pinned 2025/26 evaluation source. M2 still 4/8, original holdout sealed, M3 not started.

M2 empirical provider observation access (2026-11-03): the existing M2 manual-only public source workflow now emits its previously reviewed aggregate-only summaries and explicit INCONCLUSIVE flags to protected GitHub Actions job logs (in addition to the step summary), so independent verification of real provider responses is possible without publishing or retaining fixture identities. Synthetic regression protects no raw provider log leakage.

M2 prospective live-source one-shot probe (2026-11-03): add a third owner-only research job to existing public-sources workflow, using exactly one published public-demo OpenFoot API GET with explicit RPL competition and 2026/27 season; fail closed to aggregate-only INCONCLUSIVE/PARTIAL/STRUCTURALLY_COMPLETE_UNAPPROVED statuses and response SHA. No live feed integration, model/holdout/publishing approval or database write; provider rights and real season completeness still pending.

M2 retired legacy Footbolno push probes (2026-11-03): four M0 archival observation workflows now manual-only/owner-only, in addition to the existing manual-only M1 importer. An explicit workflow-level regression gate verifies no automatic Footbolno HTTP access; source history and manual emergency options remain intact.

M2 OpenFootball-first migration (2026-11-03): the owner removed Footbolno as a mandatory future provider. A separate preregistered [calendar-only CC0 train study](docs/M2_OPENFOOTBALL_PROTOCOL.md) uses the pinned 240/16 2024/25 text, an ephemeral no-secrets owner-only train-only workflow and isolated fixed Poisson solver. No invented kickoff instants; no legacy v1 or sealed 2025/26 holdout modification. Old scheduled/push Footbolno imports are disabled while preserved snapshots and manual recovery remain. Neither live-current-season nor a non-Footbolno 2025/26 licensed evaluation cohort is approved yet; M2 still 4/8, M3 unauthorized.

M2 source-independent follow-up (2026-11-03): owner-only manual public-source observation workflow with zero secrets and no Supabase access; exact OpenFootball 2024/25 pinned reference and at most one current UTC SportScore league-filtered GET, aggregate-only results with attribution, explicit INCONCLUSIVE unavailable state. Neither observations nor match rows are inserted into canonical data or used to train/publish any model; source selection remains fail-closed. M2 still 4/8 and no new acceptance asserted.

M2 source-outage work (2026-11-03): a strict, local-file-only OpenFootball 2024/25 independently pinned **reference** adapter reuses the historical structure/date parser, verifies the original Git blob before processing, checks 240 fixtures/16 clubs/30 rounds and emits aggregate-only diagnostics. All kickoff instants remain unknown. It introduces no new database write, ML training, sealed holdout read, or silent fallback in the frozen Footbolno study. SportScore remains bounded current-only corroboration; see [data-source decision](docs/DATA_SOURCES.md#m2-source-outage-independent-reference-path-2026-11-03). M2 acceptance remains 4/8.

M2 owner-facing UI work in progress: an owner-only `/admin/research` read-only console displays bounded committed train-only identifiers, independent public-source and train-only GitHub workflow metadata (no source-content approval inferred) and explicit blockers for exact-source reconfirmation, immutable pre-holdout anchoring and one-time evaluation. The public model lab stays read-only. The new page is guarded with `requireOwner()` before reading status or showing evidence; this is not acceptance of the entire UI, immutable-artifact or evaluation criterion. M2 remains OPEN 4/8.

A synthetic-only private model codec now serializes and independently rechecks a future fitted model using a closed canonical 8 KiB format and existing fitted-model SHA; synthetic-only tests reject tampering and malformed/noncanonical coefficients. This does **not** save real model weights, establish encrypted protected storage or open holdout. The immutable study-artifact criterion remains OPEN.

A synthetic-only M2 study-anchor request envelope is prepared: SHA-bound source comparison, execution identity, runtime/dependency digests and a future private model-artifact reference. It always states pending review/no holdout permission; no source-verified real lock, protected immutable anchor or evaluator authorization exists. The owner research console now supports browser-local inspection of the 24-field pending anchor request with strict schema and SHA checks, not external verification, persistence or approval. M2 stays 4/8.

The following M0 material is retained as historical acceptance evidence.


## M0 - Architecture & Web Foundation (ACCEPTED 2026-10-29)
- [x] Research preliminary RPL data source coverage and terms; owner-approved published-source uses are documented, not blanket production ingestion.
- [x] Add browser-only, on-demand Footbolno `235-matches.csv` structural consistency checks for three approved RPL seasons (strict streaming cap, one CSV GET, no persistence or ML).
- [x] Enable bounded, on-demand read-only Footbolno and SportScore browser research previews with immediate attribution; no vendor correspondence needed for the publicly permitted preview tier, no raw DB writes or ML.
- [x] Local monorepo and Next.js browser-first design with navigation and honest empty states.
- [x] Initial Python package and deterministic Poisson/scoring math primitives.
- [x] Initial RLS database schema and append-only prediction tables applied to Free Supabase Frankfurt, with live catalog and REST refusal verification.
- [x] Public read-only dashboard and protected administrator-only route; optional owner OAuth not yet integrated.
- [x] Keep optional OAuth middleware out of public routes and add regression tests for bad visitor cookies.
- [x] Basic CI, Gitleaks v3, npm audit, Dependabot and CodeQL verified on the initial exact-main commit.
- [x] Create public GitHub repo (`StanleyLl0yd/FootballForecast`).
- [x] Publish M0 source through reviewed PR #1; initial exact-main CI, Security and CodeQL PASS.
- [x] Generate and commit a workspace npm lockfile on a network-enabled GitHub runner; install with `npm ci` in CI/Security.
- [x] Run remote web lint, TypeScript typecheck and production build.
- [x] Verify Safari native WebDriver on hosted macOS, plus Firefox/Edge and Chrome in automated cross-browser diagnostics.
- [x] On exact-main [CI #39764646186](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/39764646186), reapply source-controlled migrations `0001`-`0003` to disposable PostgreSQL 17 and verify RLS, catalog, triggers and indexes; independently restore **synthetic** encrypted schema/data into a second PostgreSQL 17 container on the same runner, with SHA-256 agreement. Supabase-managed services/real production rows are outside this proof.
- [x] **2026-10-22 owner decision:** accept loss risk for the current near-empty Free prototype, verify source-controlled application schema rebuild and non-secret deployment configuration instead. Actual encrypted offsite backup/recovery is explicitly **deferred until FootballForecast is fully functional**, tracked in #96; it is **not an M0/M1 gate**. Synthetic CI restoration is not production recovery.
- [x] **2026-10-22 LIVE PASS:** manually dispatched [real publishable-key REST refusal proof](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/39763464499/job/119773072854) on exact-main `2d307fbf9159d063b3ee914c8cb65c64ec4a14a0`: 1 allowed GET HTTP 200, 7 SQLSTATE 42501-denied HTTP 401 operations. Local mocks alone do not count. Optional OAuth E2E remains deferred until enabled.
- [x] Confirm Firefox and Edge headless cross-browser diagnostics on Ubuntu 24.04: PASS on public dashboard, denied admin and mobile screenshots (PR #35).
- [x] Run unconfigured Next.js browser smoke in real headless Chrome on CI.
- [x] Unit-test stable GitHub identity decisions and negative non-owner/malformed provider cases in CI.
- [x] Add built Next.js production HTTP smoke: unconfigured/invalid-owner environments, protected routes, health and callback denial.
- [x] Exercise the M0 migration and negative RLS / forecast immutability checks against disposable PostgreSQL 17 in CI.
- [x] Configure public Supabase read-only environment; ordinary visitors need no registration.
- [x] Defer optional GitHub owner OAuth unless administrative login is enabled later; not an M0 acceptance gate.
- [x] Apply foundation/public-read migrations to Free Frankfurt Supabase and verify RLS/security advisors.
- [x] Finish #5's M0 application-schema/reproducible-migrations and real PostgREST authorization acceptance, backed by successful PostgreSQL 17 CI and live REST evidence. Owner deliberately moved **real offsite backup/restore** to non-gating #96, without claiming production data recovery.
- [x] Add synthetic PostgreSQL 17 pg_dump/pg_restore round-trip proof in CI, including RLS, data and immutable-archive triggers.
- [x] Apply and verify all three FK indexes; performance advisor no longer reports unindexed FKs.
- [x] Deploy public Vercel Hobby to Frankfurt from protected GitHub main and verify anonymous pages/admin redirect from GitHub Actions.
- [x] **2026-10-22 owner-approved M0 scope:** actual Russian home/wired Internet **without VPN** confirmed the live public health, dashboard and archive **3/3 HTTP 200 PASS**; hosted Safari/Firefox/Edge/Chrome compatibility PASS. Two failed St Petersburg mobile operators are explicitly documented but **non-gating** for M0 (#6 follow-up).
- [x] Connect public read-only dashboard/matches to Supabase REST via publishable key with unconfigured/error/empty states and mocked REST contract tests.
- [x] Verify live anonymous Supabase REST via production dashboard and external GitHub Actions HTTP canary.
- [x] Verify **one real Russian home/wired network** separately from GitHub runners: owner browser report 2026-10-22 11:33:03 UTC; API 130 ms, dashboard 368 ms, archive 333 ms, all HTTP 200. This checks only the observed network, not universal access or Russian mobile service.
- [x] Document and accept the actually published zero-cost source-use tier (Footbolno CC BY 4.0, SportScore attributed bounded API/derived analytics, OpenFootball CC0), with owner risk acceptance; see [scope/risks](docs/M0_EXIT_AUDIT_AND_SOURCE_DECISION.md). Production ETL, upstream rights, historical pre-kickoff snapshots and model training remain M1 intake requirements, not inferred M0 accomplishments.
- [x] Create M0 GitHub issues and activate main ruleset #25266406 (six required checks, no mandatory reviewers).
- [x] Verify protected PR merges #15 and #16 and exact-head/post-merge CI/Security/CodeQL.

## M1 - Data Foundation (ACCEPTED 2026-11-02 — see exit evidence above)
Licensed adapters, provenance, normalized seasons and teams, timestamp checks, data center and sync.

## M2 - Statistical Baselines (ACCEPTED 2026-11-09; opened 2026-11-02)

- [x] Frozen research protocol and independent deterministic Poisson solver, including malformed-data tests.
- [x] Protected 2024/25 real-data read-only training adapter with season/provenance gates.
- [x] One immutable 2025/26 fixed-model retrospective evaluation: 182 eligible, 58 abstentions, no reuse or tuning.
- [x] Conditional Elo/Dixon–Coles and calibration deferred without independent validation data.
- [x] Owner research UI with authorization; live non-owner browser session remains an accepted unobserved check.
- [x] Immutable one-use claim/result, protected job, SHA-only receipt and private result storage.
- [x] Training/source provenance, bounded execution, RLS and zero-cost constraints verified.
- [x] Two complete repo-wide audits, exact-head/main CI/Security/CodeQL/browser, Supabase private integrity, Vercel exact SHA/aliases and **explicit owner sign-off** ([#182](https://github.com/StanleyLl0yd/FootballForecast/issues/182)).

**M3 private development-only authorization: 2026-11-09, [#271](https://github.com/StanleyLl0yd/FootballForecast/issues/271). No production forecast approval.** The consumed 2025/26 holdout must never be used again. Release integrity [#266](https://github.com/StanleyLl0yd/FootballForecast/issues/266) remains open.

## M3 - Calibration & Evaluation (ACCEPTED 8/8, 2026-11-11; historical checklist below)

Private RPL development workbench; [frozen M3 protocol](docs/M3_PRIVATE_RESEARCH_PROTOCOL.md), [eight explicit acceptance gates #271](https://github.com/StanleyLl0yd/FootballForecast/issues/271). Keep M2 frozen and **never replay 2025/26 holdout**. Begin with 2018/19–2024/25 synthetic-only five-fold expanding validation, fixed Dirichlet-smoothed H/D/A baseline and Log Loss/Brier/RPS; it is not a measured real-RPL result.

- [x] A1: reviewed M3 protocol, eligibility and research/publication boundaries.
- [x] A2: synthetic-only five-fold baseline, positive/negative tests and per-fold honest metrics.

**Archived 09–10 November A3 investigation notes below** are retained as historical checkpoints; their statements of unfinished identity/eligibility were superseded by reviewed [#271](https://github.com/StanleyLl0yd/FootballForecast/issues/271) retrospective-only A3 acceptance on 11 November.
- [x] A3: seven-season 1,680/1,680 public/private fixture correspondences, 1,673 played-score candidates with seven exclusions; retrospective-only chronology, not authenticated original as-of.
  - Aggregate-only public evidence inventory and six-source fail-closed gate prepared: [M3-A3 readiness review](docs/M3_SOURCE_READINESS_2026-11-09.md). No per-fixture private crosswalk or verified eligible training count; A3 remains OPEN. Six CC0 technical awards and a 2023/24 schedule-direction anomaly must not be silently applied to private source rows.
  - Live read-only PostgreSQL 17 aggregate inspection (7x240, 6 strong technical-result *date+3:0 scoreline candidates* but **zero per-fixture identity proof**); verified RLS/FORCE RLS and no public/role SELECT. [Live aggregate receipt](docs/M3_PRIVATE_HISTORY_DATE_TRIAGE_EVIDENCE.json), [protocol](docs/M3_FIXTURE_ELIGIBILITY_TRIAGE_PROTOCOL.md).
  - Independently documented seven anomaly events now cross-check live private UTC **date + exact score direction + recurring provider club-ID constraints** (6 technical-award candidates, 2022/23 annulled 1:1→0:3, 2023/24 two reversed-venue 1:0 matches). Private identity map still not independently attested; [A3 evidence and caveats](docs/M3_FIXTURE_ELIGIBILITY_TRIAGE_PROTOCOL.md). Owner-only `/admin/research` surfaces only aggregate candidate counts; no automatic correction or training.
  - Synthetic-tested **per-fixture** source comparison now classifies explicit identity/score/date/direction/technical/revision conflicts into aggregate-only refusal counts. No real private per-row crosswalk executed; not training authorization. A3 remains OPEN.
  - Seven independent retrospective public RPL club rosters assembled (112 club-season appearances, 26 distinct public names, 82 adjacent overlap instances), matching **both the private source-ID sample and a new full 1,680-row live read-only PostgreSQL aggregate** (26 IDs, 82 adjacent repeats), but **not** a club-ID crosswalk. [Public roster evidence](docs/M3_PUBLIC_SEVEN_SEASON_CLUB_ROSTERS_EVIDENCE.json). Name continuity/rights/UTC still unverified; A3 OPEN.
- [x] A4: frozen deterministic team-Poisson prior-seasons-only development challenger; no M2 retuning.
  - Pure synthetic multi-season team Poisson candidate with fixed 12-game club smoothing and 20-game league prior, 5 expanding folds, proper scores and future-label leakage refusals: [frozen M3 candidate contract](docs/M3_PRIVATE_RESEARCH_PROTOCOL.md#a4-candidate-preparation-synthetic-multi-season-team-poisson-not-a4-acceptance). Real fit remains gated by A3.
- [x] A5: actual protected aggregate-only five-fold real development evaluation on 2018/19–2024/25, no 2025/26 access.
- [x] A6: per-fold Log Loss/Brier/RPS, abstentions/coverage and approximate uncertainty; bookmaker comparison unavailable, not claimed.
- [x] A7: protected owner-only GUI, fail-closed source/evidence checks and anonymous redirect; manual non-owner OAuth browser check remains accepted unobserved risk.
- [x] A8: two full repository-wide audits, exact-main 11/11, Vercel exact-SHA release and explicit owner acceptance on 2026-11-11.

## M4 - Production Forecasting (OPEN, private only; #304)

First focus: trusted future-only 2026/27 RPL **private shadow** forecasts with immutable revisions, scheduled updates, secure owner-only dispatch, Zenit reports solely for RPL fixtures and monitoring. No backdated played fixtures, no consumed 2025/26 re-use, no public forecast publication. [Eight gates](https://github.com/StanleyLl0yd/FootballForecast/issues/304) and [prospective protocol](docs/M4_PROSPECTIVE_PROTOCOL.md). The initial PR was synthetic-only; A1–A5 subsequently accepted with actual immutable pre-match forecasts. Current work follows P0 above.

A6 candidate preparation: [private evidence ledger](docs/M4_A6_PRIVATE_EVIDENCE_LEDGER.md), [KDK scope retention](docs/M4_A6_KDK_SCOPE_RETENTION.md), [live KDK scope receipt](docs/M4_A6_KDK_SCOPE_MANIFEST.md) and [protected worker prerequisites](docs/M4_A6_PROTECTED_WORKER_PREPARATION.md). [RFC 3161 CMS candidate](docs/M4_A6_RFC3161_CMS_CANDIDATE.md) and [direct-issuer candidate](docs/M4_A6_RFC3161_DIRECT_ISSUER_CANDIDATE.md). [Direct CRL candidate](docs/M4_A6_RFC3161_CRL_CANDIDATE.md). [Independent TSA trust evidence review](docs/M4_A6_INDEPENDENT_TSA_TRUST_EVIDENCE.md). [D-Trust service screening](docs/M4_A6_DTRUST_SERVICE_SCREENING.md). [Sigstore TSA/TUF screening](docs/M4_A6_SIGSTORE_TUF_SCREENING.md). Synthetic checks only; A6–A8 remain open. No live migration, source clearance or scoring.

**2026-12-02 historical decision:** [A6 practical minimal-retention policy](docs/M4_A6_PRACTICAL_RETENTION_POLICY.md) remains applicable to the strict tier; it is not the preliminary P0 dependency. In-memory permitted factual extraction and contemporaneous protected GitHub receipts replace mandatory original-document storage and external archival TSA as ordinary A6 prerequisites. Earlier archive designs remain optional research. Source provenance/rights, source-specific parsing, issued KDK review, immutable lineage and all release/authorization gates remain. M4 5/8; no new automated source fetch or live writes authorized.

**2026-12-04 owner decision:** [Delegated A6 review](docs/M4_A6_PRACTICAL_RETENTION_POLICY.md#owner-approved-delegated-review-2026-12-04) removes the requirement for the owner to personally research results or transcribe JSON. The project assistant may perform lawful direct factual review and private preparation. Preserve actual reviewer provenance, source-use restrictions, protected provider receipts, KDK scope, private transfer and separate live-operation approval. Inaccessible originals remain excluded; no positive evidence or A6 acceptance is claimed.

**2026-12-04 owner decision (latest priority):** [Preliminary private provider-agreement evaluation](docs/M4_A6_PRELIMINARY_EVALUATION.md) may use matching OpenFoot/MatchTV scores without official played-final clearance, excluding known disputed or technical outcomes and preserving all A5 identity, receipt, privacy and holdout controls. Strict final A6, durable settlement and model/publication approval retain their earlier gates. The owner additionally authorized a dedicated private append-only preliminary aggregate table and its protected aggregate-only write mode; no other live writes or migration 0017. Delegated official review and the transactional writer are deferred from the preliminary critical path. M4 remains 5/8.

**2026-12-02 hybrid route approved:** [manual official review policy](docs/M4_A6_PRACTICAL_RETENTION_POLICY.md#owner-approved-hybrid-route-2026-12-02), distinct structured-record integrity and dated KDK/appeal review. Partial coverage is allowed with explicit exclusions; all existing automated evidence and authorization gates remain. No live writes or scoring.

## M5 - Advanced Models
Incremental champion/challenger development as in P1, with simpler statistical challengers first; CatBoost and ensembles only if justified empirically.

## M6 - Multiple Leagues
Generic adapters and independently evaluated league-specific workflows.

- [x] Read published forecast archive (latest 20) through bounded anonymous REST, including revisions, model identity and SHA-256; avoid fictitious rows and distinguish upstream outages.

- [x] Generate TypeScript schema definitions from Frankfurt Supabase and type anonymous public REST clients; validate through required web typecheck/build.

- [x] Align disposable PostgreSQL SQL/RLS/integrity and dump/restore CI with the real Supabase PostgreSQL 17 major release.

- [x] Stabilize Chrome headless DOM smoke (PR #39), then verify exact-head and post-merge web/production-browser checks remain green.

- [x] Add pure offline Football.TXT fixture structural auditor and synthetic CI regression detecting the observed 2023/24 duplicate/missing directed pairing, with no data import or rights approval.

- [x] Stabilize Edge Chromium blank-DOM retry (PR #42) and verify post-merge exact-main browser diagnostics.

## Final M0 acceptance, independent of later data-foundation training

The reduced M0 recovery gate is **application migration re-creation**, **documented non-secret infrastructure configuration**, and **explicit acceptance of database-loss risk**. The live 2026-10-22 read-only check found zero imported matches, forecasts, source records or access grants. This is **not** proof of a complete Supabase platform restore. Backup work is tracked after a fully functional project in #96 and is not an M0/M1 acceptance condition.

- [x] M0 free-source strategy and owner's bounded-use acceptance (research issue #2 remains **closed by owner**; source/usage policy approved 2026-10-29, not a certification of raw data rights or strict historical as-of): **$0-only** legitimately reusable current RPL data and defensible historical provenance, triangulated with lawful independent evidence using the ranked registry (`docs/M0_FREE_SOURCE_REGISTRY.json`). **Owner-approved reduction 2026-10-20:** research the pilot minimum **2024/25 training, 2025/26 untouched evaluation, current 2026/27 fixtures** (`docs/M0_MINIMUM_RPL_SCOPE.json`); do not require 2015/16–2023/24 historical completeness. This is a scope reduction, **not** rights, accuracy or strict as-of approval. M1 may implement attributed Footbolno ingestion of these seasons, keeping OpenFootball 2023/24 anomalies quarantined; no paid feeds or fallbacks.
  - **Observed no-cost source consistency, 2026-10-22:** 2024/25 **240/240** directed fixtures with scores and dates agree Footbolno / OpenFootball (PR #103); 2025/26 **240/240** directed scores agree Footbolno / pinned Wikimedia CC BY-SA revision (PR #104); current 2026/27 **16/16** directed fixtures on six fixed dates agree Footbolno / filtered SportScore REST v1 (PR #107). [Aggregate evidence](docs/M0_SPORTSCORE_FILTERED_RPL_EVIDENCE.json) has enforced non-approval flags, and the [registry](docs/M0_FREE_SOURCE_REGISTRY.json) now reflects measured coverage. These are published-source comparisons, **not official protocol audits, 240-match current freshness, upstream data-license proofs, or authenticated prematch histories**. Provider integrations and real-model training were disabled during M0. M1 is now open for implementation of permitted source adapters and data-quality gates; the local source-accuracy tool differentiates scheduled and finished fixtures (PR #109).
- [x] #5: application schema replay + isolated **synthetic** PG17 restore PASS on [CI #39764646186](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/39764646186), real publishable-key REST [PASS](https://github.com/StanleyLl0yd/FootballForecast/actions/runs/39763464499/job/119773072854). Owner accepts lack of production-data recovery for this prototype and defers optional backup decision to #96 **once fully functional**.
- [x] #6 M0 **reduced acceptance (owner 2026-10-22): wired/home no-VPN PASS 3/3 is sufficient for current prototype**; historical two-independent-carrier requirement superseded. Mobile failures (T-Mobile on mostly T2 in St Petersburg, and MegaFon) remain real, known, **non-gating** limitations. Track deferred mobile network diagnostics under #6 without paid hosting, claiming resolution or delaying M0.
- [x] #8 **M0 exception history / 2026-11-10 resolution:** the owner accepted a narrow dev-only `braces@3.0.3` advisory risk on 2026-10-22; GitHub withdrew `GHSA-vfj7-8cjw-p6xm` on 2026-10-23 as not practically exploitable. The full npm audit now has 0 HIGH/CRITICAL findings; protected security CI enforces direct production and full audits with **no exception**. PR #292 removes the obsolete validator; close #8 after exact-head CI, post-merge CI and production attestation. Withdrawal is **not** a patched braces release. See `SECURITY.md`.

M0 exit evidence: two full-repository audit passes and fixes, successful protected exact-main CI/Security/CodeQL, Russian wired network acceptance, and independently verified Vercel production READY on exact commit `523d70d50a6f079ecbf9c84e48e469409c6fb765` (region `fra1`, deployment `dpl_7JvAPEn6Jp2K4WWZbfnAiVTYwuqU`). The owner accepted the remaining non-gating risks #6/#8/#96 and approved closing speculative source-rights review as an M0 blocker. M0 is accepted; M1 source/data foundation may proceed on free published terms. Historical as-of validation, accurate match status and sealed holdout separation remain technical M1 controls. No subscriptions or paid fallbacks.

### 2026-10-29 M0 exit audit / owner source-use decision

The repository-wide security/correctness and independent complexity sweeps, the PR #122 regression fixes and residual risks are documented in [M0 exit evidence](docs/M0_EXIT_AUDIT_AND_SOURCE_DECISION.md). The owner explicitly directed use of all 20 recorded free sources within the corresponding published terms, without further routine requests for upstream permissions or vendor letters. Existing licensed data may be used for M1 ingestion and training where the provider's terms cover that operation. Never misrepresent prohibited extraction, raw redistribution, missing chronological evidence or measured model accuracy. **M0 accepted 2026-10-29; M1 was OPEN at that checkpoint, and was subsequently ACCEPTED 2026-11-02.**

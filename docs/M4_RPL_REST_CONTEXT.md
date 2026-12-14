# D3a: RPL calendar separation

Fixed in [checkpoint #304 comment 7691579015](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7691579015)
before examining new real results. Reuse D2 as-of primary catalog and result
admission. For each target club independently require all 30 directed RPL
fixtures, all its scored facts to be admitted on completed local days, at
least one prior agreed completed match, and no pending non-target fixture
that might precede or overlap the target window. Contradicted schedule,
missing identity, incomplete primary coverage, or unavailable score yields
unknown, not zero. Supplements are not admitted by this initial method.

Record the last agreed RPL match day and the difference to both ends of the
target's calendar window. These are calendar days, not actual recovery hours;
cup, national-team, European, training, travel and injury activity are not
covered. Unknown kickoff remains unknown. No probability change, new source
request or evaluation-outcome read. Operational capture requires separate
immutable source/input/issue-time lineage (candidate below) and a fixed
incremental paired evaluation before predictive use; no outcome-based
coefficient or consumed holdout access.

## Prospective observation capture (candidate)

The protected D2 runner reuses its same-run unchanged original rechecks,
latest primary snapshot and latest as-of result evidence. It records D3a
before testing whether D2 probabilities changed, so unchanged form does
not suppress calendar context. Existing same-run D2 and D3a captures are
detected separately; neither suppresses an independently missing capture.
It records null for an independently unknown
club, and refuses an invalid target/input. It does not backfill old checks
or expand the cohort to original abstentions. The separate 0029 ledger
references the immutable recheck and catalog, retains a cut and digest of
the verified identity mapping and latest correction inputs, and stores the
two prior match days (or null) and exact calendar window. A server clock
and conservative earliest-window/confirmed-day 15-minute margin apply.
The guard checks current catalog, schedule and result evidence, and requires
complete primary facts for any claimed previous day, and independently
rejects contradictions from the latest as-of revisions in both current-window
result ledgers. No additional network
request, privilege, probability change or public output. D2 remains
independent if D3a is not installed or its separate transaction fails.

The private read-only report
[research/sql/m4_owner_rpl_rest_coverage.sql](../research/sql/m4_owner_rpl_rest_coverage.sql)
distinguishes no capture from a captured unknown value. It reports all,
first and latest unchanged original D1 rechecks by actual check order,
including pre-activation checks; no-capture therefore does not imply
a runtime failure. Home/away/both/one/neither coverage is measured without
result reads, forecast scoring or outcome-based selection. Do not infer
improvement from availability or compare different cohorts.
A future candidate coefficient must be fixed from eligible development
evidence, not from already-observed 2026/27 outcomes. Register a new future
cutoff and evaluate that frozen candidate against the same-fixture,
same-horizon D2/frozen baseline on the same eligible independently agreed
outcomes, using LL/Brier/RPS, coverage and paired uncertainty; no consumed
holdout, R15 read or retrospective promotion. No predictive coefficient or
accuracy claim is part of 0029.

## D3b: fixed exploratory historical calendar-gap study

Pre-registered [#304 comment 7698702385](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7698702385)
before accessing any new private outcome evidence. The read-only study
`research/sql/m4_development_calendar_gap_study.sql` reuses the seven fixed
development snapshots and administrative exclusions. Match-day differences use
Europe/Moscow calendar dates, not physiological recovery. No cross-season gap;
an earlier excluded result for a club leaves its gap unknown. A duplicate
local-day club appearance, overlapping actual season times or invalid season
topology refuses the report.

For each season from 2019/20, calculate frozen prior-season venue Poisson rates
using the existing M3 shrinkage. Fit a shared own-team scoring-rate multiplier
for a 1–3-day gap from earlier seasons' eligible short-gap goals and expected
goals: (20 + goals)/(20 + expected goals). Both clubs must be known to the
prior-season baseline and both gaps known. All other rates are unchanged;
the existing 0.05–6 clamp applies. Evaluate 2020/21–2024/25 using coefficients
fit only to earlier residual seasons. Separate all known-gap and short-exposed
paired cohorts, count all eligible targets, show matched LL/Brier/RPS and
approximate paired LL intervals. Neither validation labels nor later seasons
fit that season's coefficient. No hyperparameter search, no 2025/26 or
2026/27 labels, no claim of independent or strict as-of testing on previously
used development seasons. No new model bytes, source query, forecast write or
publication. Actual execution is a separately reviewed read-only owner study;
numeric metrics and coefficients remain private. Synthetic PG17 evaluates the
exact feature/fit/scoring query and checks chronology and duplicate-day refusal.

If supported, a later frozen coefficient requires a new prospective cutoff
and paired evaluation against same-horizon D2/frozen forecasts. This study
does not select, approve or activate a coefficient.

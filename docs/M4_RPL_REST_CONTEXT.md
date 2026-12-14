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

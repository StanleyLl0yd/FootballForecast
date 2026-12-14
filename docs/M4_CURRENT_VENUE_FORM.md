# D2 fixed exploratory current-season venue form

Pre-registered in [#304 comment 7678562530](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7678562530).
A separate prospective challenger, not production-model approval or a rerun of
the four fixed historical studies. The current frozen Poisson is the comparator.

For each of the target club's home/away attack and defence rates, use the
unchanged historical venue mean as the prior with the existing 12 pseudo-match
regularization. With n eligible current-season venue results and sum g, the
updated mean is (12 * historical_mean + g)/(12 + n). With no eligible current
venue results the mean is unchanged. Reuse frozen league means, rate clamps
and score distribution. Known frozen-model clubs only. Do not mix the separate
cold-start research cohort or re-admit an original abstention.

Current 2026/27 facts must be available from a latest, immutable, independently
corroborated snapshot before the actual issue time, and only from completed
calendar days. Preserve observation and commit times, exact identities,
explicit exclusions and source digest. Agreement is preliminary, not final
played-score certification. Never read or refit on 2025/26; no R15 evaluation
access or outcome tuning. No guessed future or same-day results. A known score
for the target pair or ambiguous identity refuses the forecast. Only AGREED
observations with both identities mapped to the frozen model contribute.

The pure calculation and synthetic tests are the first slice. No real data
read, forecast write or accuracy claim in this slice. Operational persistence
requires review of source admission and correction handling, separate immutable
model/source/time lineage and actual pre-kickoff commitment. Evaluate the same
prospectively scored cohort against the unchanged comparator, with coverage,
LL/Brier/RPS and uncertainty, not against abstentions. No automatic promotion.

## Current catalog admission (D2b work in progress)

Use the latest immutable primary 0024 snapshot, not a union of older results.
Require the target to remain scheduled in the same round and day window.
Omit results not yet available on a completed local day, unknown identities,
and facts contradicted by the latest available current-season result revisions.
Do not add rows missing from the primary snapshot, even from a result ledger;
reviewed supplemental facts are not admitted in this first form method.
Missing data is not zero. Fail closed on malformed or duplicate evidence.
Freshness is bounded to eight days during the winter pause and two days
from the reviewed spring restart. The caller must select latest snapshot and
latest as-of corrections under the protected read path; the pure helper
cannot establish database provenance or chronology independently. No private
facts have been read or stored. The separate forecast lineage and paired
report remain required before activation.

## Proposed durable capture and evaluation

Use a separate FORCE-RLS ledger linked to a same-day successful unchanged
baseline recheck, original forecast and latest eligible catalog observation.
The server assigns the actual commitment time, requires a conservative day
cutoff minus 15 minutes (including when exact kickoff is known), and rejects
changed schedules or known results. First capture is recorded even if the
probabilities equal the baseline; later identical probabilities and rates
are not duplicated. A later change may return to earlier values. Each version
retains the input digest, source cut, method, model, check and predecessor.
This deliberately does not implement T-60/T-1.

Use the existing original forecast's latest preliminary result revision;
no extra result source request or duplicate result ledger. Report FIRST and
LATEST form revisions separately, selected by sequence before inspecting the
outcome, with matched original probabilities. Chronologically ineligible,
missing, adverse or unresolved results stay unscored. Different stage cohorts
need not be identical; do not infer horizon improvement from unmatched scores.
Approximate paired intervals are not dependence-adjusted. Existing bounded
post-match correction window applies. No public private metrics or promotion.

The proposed runner is wired after D1 rechecks and before the existing result
evaluator. It uses only same-run unchanged original forecast checks and the
latest primary catalog available at a database input cut. Latest as-of
current-window result revisions are read from both existing ledgers; no
R15 evaluation read or extra source request. Missing/invalid evidence skips
the target, unexpected storage failure is reported generically. If a separate
catalog refresh wins the race, the server refuses the superseded input; the
next normal cycle can retry. No duplicate probabilities, and no new grants.
The input digest covers the exact admitted scores and verified ID mapping;
source facts remain in immutable catalog/result ledgers. Python and disposable
PG17 regression tests are wired to CI; no live activation or test result
is implied by the proposed implementation.

## D5 same-fixture first-versus-latest comparison

Keep the existing FIRST and LATEST comparisons against the original unchanged.
LATEST_VS_FIRST selects the same initial and last stored versions by revision,
before inspecting the latest shared preliminary result. It requires two distinct
revisions and chronological eligibility on both; a single stored version is not
a pair. The denominator is all original baseline forecast targets; captured means
a pair of distinct versions. Pending, adverse, unresolved and corrected counts
remain explicit. Log Loss, Brier and RPS use the identical scored pairs, with
first form as comparator and latest form as challenger. The paired LL interval
is approximate and not dependence-adjusted. Do not select or tune by outcome.
No new model, data source, result write, consumed holdout or strict R15 read.
After compatible frontend deployment, separately apply the reviewed private
helper replacement with exact prior body and unchanged roles/grants/public RPC.
No real paired performance claim until genuine results arrive.

# Private preliminary date-window forecasts (owner decision, 2026-12-09)

The approved product strategy separates initial forecast formation from strict
exact-kickoff M4 acceptance. A confirmed directed fixture can receive a
preliminary private forecast with only an explicitly planned date window.
Each match is evaluated independently; a missing/conflicting match must not
prevent unrelated matches. No invented kickoff, backdating, source-rights
change, model fitting, public forecast or strict A5/A6 acceptance.

## First operational slice

- One bounded GET of the already permitted current-season [MatchTV
  calendar](https://matchtv.ru/football/rpl/calendar/2026-27), dynamically
  discovers the next eligible round's directed scheduled pairs. Exact times
  are intentionally not trusted by this tier. A displayed TBA or nominal
  time does not create an exact kickoff. Duplicated pairs, overlapping club
  fixtures, unknown names, scored fixtures and dates outside the published
  window are not admitted. No full-round completeness requirement.
- Planned 2027 round windows are the league season schedule as reproduced
  by [the official CSKA announcement, 24 June 2026](https://pfc-cska.com/ru/novosti/vse-novosti/32212-opublikovan-kalendar-rossiyskoy-premer-ligi-i-kubka-rossii-na-sezon-202627/)
  and [Sport-Express](https://www.sport-express.ru/football/rfpl/news/chempionat-rossii-po-futbolu-polnyy-kalendar-rpl-sezona-2026-2027-2433734/).
  They are reviewed metadata, not fixed fixture lists. The R18 window is
  26 February through 1 March inclusive, not a particular kickoff. The
  current [Rostov club calendar](https://fc-rostov.ru/matches/upcoming)
  and [CSKA match calendar](https://pfc-cska.com/ru/matchi/kalendar-matchej/?view=calendar)
  resolve the old season announcement's reversed home/away pairing in R18.
  A live calendar outside a reviewed window is refused for that match;
  wider/rescheduled windows need actual reliable updated bounds.
- Existing verified private A5 club-ID anchors are reused, not guessed
  from team names. An unknown/ambiguous ID or an unknown frozen-model club
  becomes an explicit abstention, without blocking other matches.
- The frozen Poisson is read through the existing protected DB connection.
  Each separate transaction appends a row in the new FORCE-RLS private
  ledger (0020, independent of unapplied 0017/0019). Stable season/directed
  pair identity is independent of round and kickoff. Server clock and
  15-minute margin before Moscow midnight at the earliest planned day,
  fresh source observation, immutable history, revision lineage and replay
  refusal protect chronology. A change to an already expired window is not
  automatically re-admitted. Later actual kickoff still must be checked
  before any preliminary post-match scoring.
- Owner-protected GitHub Actions schedule: Monday 06:17 UTC in December
  and January; daily 06:17 UTC February–May. Manual dispatch or exact
  /m4-window-capture on #304 uses the same protected main/environment.
  No API key, paid endpoint or extra DB grant. If migration absent, the
  cycle reports not installed without fetching source data. Source/DB
  errors report only a bounded status, never private match values or counts.

Read the private [window forecast report](../research/sql/m4_owner_window_forecasts.sql)
via the existing authorized connection. For each stored Poisson forecast,
read-time analytics derive the three most likely scorelines from the
unnormalized 0..8 grid (explicit residual mass), unbounded over/under 2.5
and both-teams-to-score probabilities. Abstentions retain null analytics.
These are derived from immutable rates, not new forecasts, exact kickoff,
calibration claims or final results. Keep it separate from strict
[forecast history](../research/sql/m4_owner_forecast_history.sql) and
stored preliminary metrics. No public API or GUI privileges.

## First genuine operation (2026-12-09)

#419 released, 0020 installed. Protected run 48255303998 and independent
SELECT-only readback verified all eight R18 initial rows (six forecasts and
two abstentions), including Zenit. Repeat 48255651128 created no duplicates
or revisions. Exact kickoff remained null. Strict history unchanged.

## Exact schedule refinement (operational)

0021 adds a separate append-only schedule metadata lineage linked to the
original immutable window forecast. A live MatchTV non-midnight clock is
only a candidate. For already tracked future directed pairs, the existing
free authenticated OpenFoot Starter exact-day route must agree on UTC,
current season, scheduled status, canonical names and verified provider
club IDs; conflicts stay unresolved independently. At most four UTC days
per cycle, no request for TBA or unchanged confirmed times, no extra paid
access. Changed dates outside the initial window may be recorded only
with exact two-source agreement. Refuse changes after the previous
confirmed cutoff; actual postponed/played status requires separate review.
The original probabilities are unchanged because the frozen model does
not depend on kickoff. Keep schedule agreement distinct from actual
kickoff and final evaluation. #420 released; live 0021 applied, protected
run 48267017537 PASS; independent readback confirmed no unverified exact
kickoff rows and unchanged original history. See
[private schedule report](../research/sql/m4_owner_window_schedule_history.sql).

## Changed calendar days (under review)

0023 extends the existing schedule ledger, not the model or original
forecasts. If a tracked directed pair moves outside its original reviewed
window, changes an agreed day/round, or loses a previously agreed exact
clock, corroborate the new Moscow day using the already permitted free
Starter current-season home-club route. If a previously untracked next-round
match lies outside the planned window (or the conservative round cutoff
has already passed), it can receive an initial single-day forecast only
when both sources agree on the date and the server is at least 15 minutes
before Moscow midnight of that day. Both observations are saved atomically
with the initial forecast. Ordinary unchanged TBA fixtures need no additional
request. At most four extra club pages per cycle; no historical/holdout
route. Date disagreement, ambiguity, unknown IDs, played/adverse status or
expired day is refused independently. A date-only agreement has NULL kickoff;
only explicit equal hours yield exact agreement. Prior schedule cutoff and
original immutable forecast chronology remain binding; no new model output
on a schedule revision. Previous exact rows remain unchanged. The owner report
shows DATE_AGREEMENT separately from SCHEDULE_AGREEMENT. Migration not yet
installed; real changed dates still need actual source observations.

## Preliminary post-match evaluation (operational; played-match verification pending)

0022 stores append-only private result-observation revisions tied to the
original forecast, not per-match metric rows. Use the same current-season
MatchTV calendar and the already exercised authenticated free Starter
current-season home-club page. A scored directed pair triggers a bounded
comparison; no extra result requests for future/TBA fixtures. Require
stable club and match IDs, same score and reported Moscow match day,
finished source status, no explicit adverse flags, and at least 120 minutes
from the reported kickoff to observation. The original server-committed
forecast must precede even midnight of the reported match day by 15 minutes.
This is conservative preliminary chronology, NOT actual-kickoff or
played-final attestation. Do not equate reported kickoff with actual play.
Conflicts and ambiguous calendar day annotations exclude the affected
match; explicit provider adverse evidence is terminal. Changes append a
revision, identical semantic replay does not. Rechecks cover displayed
results in the last 14 days, at most 16 tracked matches per cycle (cached
one request per home club). Later corrections outside that window are not
automatically discovered; unknown/unobserved results stay unscored. A
formerly scored match explicitly displayed again as scheduled is unresolved.
Transient transport failure is not proof of a changed result; retain prior
observation with its time, do not claim current/final truth.

[Private aggregate report](../research/sql/m4_owner_window_evaluation.sql)
uses the first forecast only and latest result revision, same-cohort
Log Loss, multiclass Brier, RPS and uniform 1X2 baseline/deltas. Includes
coverage, pending, unresolved/adverse and abstentions. Empty scoring means
null metrics. No strict A6 or R15 aggregate changes; no public output.
#421 released, live 0022 installed; protected winter cycle 48274546576
and independent readback verified unchanged forecasts, no result rows and
NULL unobserved metrics. Real result acceptance awaits played matches.

## Owner retrieval

The protected /admin/prospective page provides dated operational status and
links to the private read-only queries; it does not read the private tables.
The window forecast report retains every forecast revision and includes latest
observed schedule/result metadata from the original anchor, explicit lifecycle
status and original-only preliminary scoring eligibility. An unresolved or
adverse latest result hides any earlier agreed goals in this report. Scheduled
time is distinct from actual kickoff; no final attestation. For Zenit, filter
on zenit_match; for all fixtures retain all rows, including abstentions. Use
an existing authorized database connection (including the connected Supabase
assistant), never the public REST client. No new grants or credentials.

## Next slices

1. Confirm the owner report and updated protected screen against reviewed CI;
   genuine pre-match cycle has already produced no fabricated results.
2. Observe real exact times when published; extend date-only revised-window
   discovery when sufficiently reliable updated bounds become available.
3. Verify first actual post-match agreement/coverage and aggregate metrics.
   Actual-kickoff and played-final evidence remain separate; strict A5/A6
   and the consumed holdout are unchanged.

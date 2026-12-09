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
via the existing authorized connection. Keep it separate from strict
[forecast history](../research/sql/m4_owner_forecast_history.sql) and
stored preliminary metrics. No public API or GUI privileges.

## First genuine operation (2026-12-09)

#419 released, 0020 installed. Protected run 48255303998 and independent
SELECT-only readback verified all eight R18 initial rows (six forecasts and
two abstentions), including Zenit. Repeat 48255651128 created no duplicates
or revisions. Exact kickoff remained null. Strict history unchanged.

## Exact schedule refinement (under review)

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
kickoff and final evaluation. This migration is not yet applied. See
[private schedule report](../research/sql/m4_owner_window_schedule_history.sql).

## Next slices

1. Integrate and verify 0021, including no exact-time write for TBA and
   no repeat source calls when confirmed schedule is unchanged.
2. Observe real exact times when published; extend date-only revised-window
   discovery when sufficiently reliable updated bounds become available.
3. Automate post-match result corroboration and per-match eligible
   preliminary evaluation, with actual kickoff chronology, known adverse
   exclusions and comparable proper scores. Do not mix with strict A5/A6
   settlement or R15 metrics. Preserve the consumed holdout.

# D4 near-kickoff candidate input admission

Fixed before any new real near-kickoff observations in
[checkpoint #304 comment 7692662464](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7692662464).
The owner's mandatory-lineup correction
[comment 7692789856](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7692789856)
supersedes the previous T1 unknown-lineup exception.
No scheduler, source requests, forecast writer, public data, new credentials,
cost or model coefficient. The existing D1/D2/D3 conservative cutoffs are
unchanged.

The protected caller must use the latest exact schedule lineage, not an
uncorroborated calendar clock, and prove that the exact clock was confirmed
at least 15 minutes before both the prior possible-play boundary and its
new kickoff. Date-only or changed/unverified times are not eligible. Known
play or any result evidence vetoes both slots.

| Candidate slot | Accepted actual lead | Maximum status observation age |
| --- | --- | --- |
| T60 | 55–65 minutes | 120 seconds |
| T1 | 45–75 seconds | 10 seconds |

These are initial explicit engineering tolerances, not measured dispatch
accuracy. The receipt contains target and actual check timestamps and actual
lead seconds. The future database writer must independently enforce the
actual server commitment time, latest schedule/status and immutable
forecast lineage; a pure receipt is not a forecast or permission to write.
Missing/late slots cannot be backfilled.

Use the existing bounded OpenFoot Starter current-season day route (no paid
lineups) to admit only the exact directed fixture, stable IDs, UTC kickoff,
scheduled status and absence of adverse/score evidence; refuse incomplete,
paid, malformed or duplicate provider responses. A second separately
verified MatchTV explicit NOT_STARTED claim is required. A calendar clock
alone is insufficient. Independent current retrieval timestamps and
different digests do not prove upstream data serving freshness or actual
play status. A real adapter needs actual bounded pre-kickoff observation
and documented source/status semantics before any activation.

Both T60 and T1 require two attributed official 11-player starting XIs with
stable verified player IDs. T1 must reconfirm both within the same 10-second
observation-age bound as final status, including any late changes. Earlier
observations alone cannot prove that the lineups remain unchanged. No predicted,
missing, partial, contradictory or stale lineup permits a forecast. On missing
confirmation, mark the slot missed and retain the last valid immutable forecast.
Fresh retrieval is not proof of upstream publication freshness.
No automated extraction from the official RPL website.
No MatchTV pregame or lineup adapter is implemented by this candidate.

Next: observe genuine eligible sources during a real match window, implement
the actual source adapter and immutable near-kickoff server guard. Measure
dispatch delay and real source response availability before enabling any
zero-cost scheduler. No GitHub/Vercel cron precision claim; the previously
identified Supabase Cron candidate remains disabled.

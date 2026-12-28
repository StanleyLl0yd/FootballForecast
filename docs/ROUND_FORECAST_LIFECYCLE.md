# Round-focused forecast lifecycle (owner decision 2026-12-13)

[Owner direction / checkpoint #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7678039485).
The full current-season factual calendar is maintained, but routine forecast
refreshes focus on the nearest relevant round. No mandatory all-season
probability refresh. Preserve the existing preliminary, strict and cold-start
records. Product-first, zero cost, owner-only.

## Update policy

- Winter pause: weekly, not daily. Active season between rounds: daily.
- Each fixture has its own corroborated schedule. A TBA or nominal hour is
  not a kickoff. The penultimate target is approximately T-60 when official
  starting lineups are available; the final target is T-1 minute. Both slots
  require both officially confirmed starting XIs; T-1 requires fresh
  reconfirmation including late changes (owner correction 2026-12-14,
  #304 comment 7692789856). Actual issue time, source availability and status
  govern the label, not a planned timer. No guarantee of minute precision.
- On changed date/time, replan using corroboration, preserve earlier versions.
  Never reopen after possible play or known result. If a target is missed or
  data are missing, retain the last valid prediction and show missing/missed.
- Keep initial forecasts immutable. A check of unchanged inputs and frozen
  output is not a new improved prediction. A changed output requires its
  own immutable model/input/issue-time lineage. Do not mix with strict A5
  or the cold-start prospective study.

## Implementation order

D1 records actual baseline rechecks (not new predictions) from the existing
protected cycle. The conservative 15-minute margin remains: latest confirmed
exact schedule if it still agrees with the fresh calendar; corroborated day
otherwise; original earliest planned day when no schedule is confirmed.
Do not cross possible play based on a later uncorroborated date. A matched
day-only observation does not authorize minute-level targets. Unchanged
checks reference original probabilities; mismatches are explicit and cannot
overwrite them. No additional source request or credential. D1 permits one actual recheck per original per Moscow calendar week during winter, and per Moscow day from the reviewed 26 February restart (an observed earlier spring result permits daily checks). The serialized protected runner excludes existing checks since the start of the actual period, so a delayed Monday run can fill missing checks on Tuesday or later without backdating or duplicating completed checks. The database retains its actual-day uniqueness, server clock, schedule and prospective cutoff guards. Calendar acquisition frequency and source budget are unchanged for scheduled runs.

Owner-requested exceptional refresh (2026-12-16): the explicit `/m4-window-capture-extra` command on checkpoint #304 uses the same protected owner-only workflow, but selects missing checks on the actual Moscow day rather than the winter week. It does not change the scheduled cadence, reuse a previous check, backdate records, override the server cutoff or create a duplicate within the day. D2/D3a still require a genuinely new same-run unchanged forecast check and eligible latest current-season evidence. Ordinary `/m4-window-capture` and automatic triggers retain the existing cadence. No additional credentials or paid services. The new private SQL report distinguishes unchanged forecasts, unchanged abstentions and input/output changes; it is not a forecast-version or quality claim.

D2 adds a separate empirically validated dynamic prediction lineage, using
form and team strength first. D3 adds verified availability, starting
lineups, transfers, coaches, rest, venue and weather as time-available
features; distinguish missing from negative facts. Do not use future observed
weather or speculative long-range conditions. No arbitrary probability
adjustment; evaluate each factor against fixed baselines on chronological
eligible data. The consumed 2025/26 and fixed evaluation cohorts remain closed.

Owner direction 2026-12-21: move operational scheduling to the existing
Supabase/Vercel free-tier path with owner-requested refresh independent of
GitHub cron. Every execution transport must share one database-session
mutex across the entire window cycle, including per-fixture commits, before
any source request. Use a dedicated session, not transaction-mode pooling;
busy executions must not fetch or write. Keep existing truthful GitHub
provenance for GitHub runs; a separate reviewed execution identity and
immutable provenance contract is required for non-GitHub writes. The probe,
authentication, durable request admission, runtime limits, budgets and
measured real operation must pass before switching; no scheduler precision
guarantee, duplicate or backdated write.

The owner console exposes a separate manual request only when the web
deployment is production main and the owner-refresh enable flag is present.
The same-origin bodyless POST requires a fresh Supabase owner identity;
the web server alone signs an OWNER request with a distinct server-only key.
The worker independently admits the signed request and database identity,
then shares the existing serialized cycle. A timeout is unknown, never an
automatic retry or proof of completion. No new prediction is promised for
a completed check. Keep the button disabled until the exact protected worker,
disposable PG17 acceptance, scoped runtime activation and real owner-only
execution have been qualified. No secrets in preview, no schedule change.

D4 implements and verifies a bounded event-aware scheduler and fresh status
agreement before near-kickoff writes. Existing GitHub Actions daily/weekly
cron is not precise enough to guarantee T-60/T-1. No weakening the existing
15-minute initial ledger guard. Near-kickoff writes need a separate stricter
actual-time/status/source guard and measured dispatch latency; fail closed if
not feasible for zero cost. T-60 should be tied to the publication of an
official lineup, not guessed availability. T-1 requires both official starting
XIs freshly reconfirmed; missing/stale/conflicting lineups mark a missed slot,
retaining the last valid forecast. T-1 is a target, never a backdated timestamp.
D5 evaluates the same matched fixtures by actual issue horizon,
reports coverage, abstentions, missed slots and proper scores with uncertainty,
and exposes the separate lineage in the authorized owner console.

Current state: D1 released and activated on 2026-12-13; first actual recovery
cycle on 2026-12-14 passed. Scheduled delivery remains unobserved. U4 adds a
narrow owner-only projection of real baseline checks, with actual source and
check timestamps, distinct unchanged/changed decision labels and bounded
history. Deploy the backward-compatible parser before atomically applying the
reviewed owner provisioning extension. No new public routine or direct client
grant. D2 released and 0028 activated on 2026-12-14; no real form version yet.
D3–D5 not operational.

The U4 owner projection also returns the separate actual cold-start forecast
probabilities, neutral-club indicators, source and issue times, and latest
preliminary result observation. Original abstentions and base metrics remain
unchanged. No private model keys or provider IDs, no new public routine, and
no claim of paired accuracy from an observed result alone.

U4b adds separately stored dynamic revisions and paired FIRST/LATEST scores
through a second restricted owner RPC extension after U4a. The evaluation
uses the same fixed scoring query with explicit permitted columns and a
scope filter; it is not computed from truncated display history. The input
cut is not the source observation timestamp. No invented scores or public
private metrics. U4b was released and activated on 2026-12-14 after the
compatible frontend and release integrity passed. Actual browser OAuth
retrieval and future D2 matched scoring remain unobserved.

D3a merged in #447: capture immutable RPL calendar separation from the same
protected D1/D2 current-season inputs before the day cutoff. See
[M4_RPL_REST_CONTEXT.md](M4_RPL_REST_CONTEXT.md). No probability adjustment
or physical rest/availability claim; no activation until reviewed CI and
separate live migration. Other D3 factors and D4–D5 remain pending.

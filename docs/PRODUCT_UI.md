# Product UI contract (owner-approved 2026-12-13)

[Owner direction / checkpoint #304](https://github.com/StanleyLl0yd/FootballForecast/issues/304#issuecomment-7678204908).
Develop the private football product experience alongside D1–D5. Use existing
real data and routes; don't require completed challenger research to make
the current product usable. No public private forecasts or model approval.

## Information architecture

| Section | User purpose | Initial implementation |
|---|---|---|
| Home | What is happening in the nearest round? | /dashboard, protected owner summary; clear public/login fallback |
| Championship | RPL calendar, scores, standings | /championship, guarded owner catalog, round/team filters; retain /matches as public catalog |
| Forecasts | Probabilities, scores, factors, coverage and history | /admin/analytics, existing protected cards and reports |
| Zenit | Team form, remaining fixtures, forecasts and expected points | /admin/analytics?team=zenit, focused team presentation |
| Models and Accuracy | What model is used and how well does it perform? | /models and /analytics, current baseline, genuine available metrics |
| Administration | Technical evidence, sources, workflow and recovery status | existing /admin, /admin/research and /admin/prospective |

Retain old URLs or intentional redirects, not broken bookmarks. Archive,
data and connectivity diagnostics belong in the relevant protected or
public-compatible administrative/support view. Keep technical evidence
available; don't merely hide unreviewed private data behind a client toggle.

## First slice: models and accuracy

Replace stale M2/M3 laboratory content, old train-only experiment as the
apparent current model, and the empty historical-testing placeholder.
Distinguish:
- the frozen Poisson baseline actually used for owner-only predictions;
- the historical archive versus the model's eligible training cohort;
- the separate deployed prospective cold-start study (not a replacement);
- the four completed historical challenger investigations, no invented
  winner or absent numeric results, and dynamic factors not yet admitted;
- retrospective evidence, preliminary prospective metrics, and strict
  final validation; no unsupported confidence, profitability or superiority.

Use the protected read path for actual available private metrics and forecasts.
Show counts, coverage, evaluation status and same-cohort proper scores, with
unavailable/insufficient evidence explicitly labeled. Anonymous/non-owner
views cannot receive private data, including server-rendered or serialized
payloads. Describe private operation separately from public release approval.
Preserve existing technical controls and evidence at guarded research routes.

## Product design and acceptance

Use Russian, football-first labels, consistent responsive navigation and
cards, accessible contrast, keyboard focus, readable tables and timestamps
in Moscow time. Show source observation versus read time, date window versus
confirmed kickoff, no forecast versus abstention, unchanged check versus
new immutable forecast, and preliminary versus official result. Do not
estimate league standings from incomplete/conflicting fixtures or claim
official ranking without evidence; explicitly mark provisional calculations.

Reuse existing components, guarded RPC, owner OAuth and data contracts;
extend only narrow reviewed private projections when required. Never add
broad client grants, new secrets, paid services or unnecessary dependencies.
Test actual available data and unavailable/denied/empty states, responsive
desktop/mobile rendering, deep links, and absence of private payloads for
non-owner users. A real authenticated owner browser session is still an
unobserved acceptance gate. Ship protected small slices, no unnecessary
redesign churn or duplicate CI. D1–D5 continue in parallel.

## U2/U3 working slice

Six football-first navigation entries link existing protected forecasts, Zenit,
models and admin; old public catalog, source, archive and connectivity routes
remain reachable. The home route checks owner identity before the existing
independently guarded RPC; public fallback stays separate. Championship is a
new protected route. The table requires a complete 240-pair validated catalog,
no elapsed unscored window, duplicate played club/day or known conflicting latest
result; it is provisional
score-only ordering (points, goal difference, goals scored), not official
settlement or tie-breaking. No private payload for non-owner, no new grants.
The nearest round follows earliest remaining calendar window, not nominal round
number alone. All data are from stored observations, not live scores.

## U4d — fixture-level update evidence

Show the latest actual regular check and latest stored dynamic form version
on the original forecast card, including the Zenit filter. The unchanged
check is never a new forecast; a changed check is not proof of a new write.
Keep the original probabilities, markets and scorelines intact and label
dynamic probabilities, expected goals, source cut and issue time separately.
Show percentage-point changes against the original, not model improvement.
Unavailable, not recorded and truncated histories remain distinct; an
original abstention has no D2 form projection. Strict A5 cards and the
separate cold-start history are unchanged. Reuse the existing parsed owner
RPC response only; no new data, privileges, model or public interface.

## U5 follow-up — calendar versus forecast schedule

Keep catalog dates and date windows unchanged; an independently corroborated
upcoming plan is labeled separately in the forecast column and card. Never
infer an actual start from a planned timestamp, and omit the extra calendar
label for completed, conflicting, expired, missing or ambiguous observations.
Default team views collapse the full calendar; an explicit catalog round
opens it, keeping the nearest forecast easier to reach. No new data or grants.

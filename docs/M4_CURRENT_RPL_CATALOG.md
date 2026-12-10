# P0 current RPL factual catalog

Owner priority 2026-12-10: restore fresh played results and calendar before
optional UI or model changes. Existing public catalog requires exact kickoff
and has separate publication eligibility; private date-window observations
must not fabricate hours or overwrite the public dataset.

Use one bounded GET each of the exact 2026/27 RSSSF page (Theodore Dreiman,
RSSSF, document copy notice, https://www.rsssf.org/tablesr/rus2027.html)
and already permitted MatchTV current-season calendar. The strict RSSSF
full-season validator remains unchanged in behavior. For this distinct
per-fixture route, only a fully parsed 30-round current-season source with
unique directed pairs admitted individually; all occurrences of repeated
pairs are excluded, then require MatchTV same directed pair, round, day/score
for played matches or compatible date window for scheduled matches. Reject
explicit adverse/ambiguous displays, unknown identities, conflicting scores,
past unscored dates and schedule disagreement. No 2025/26 or detail pages.
These are corroborated preliminary football facts, not actual kickoff,
official played-final or independent upstream provenance attestation.

PR observation job uses no credentials, outputs counts and source digests
only. After protected integration and reviewed migration 0024, the owner-only
main workflow uses existing m1-source-import credentials and pinned TLS CA.
Issue #304 command /m4-current-catalog-refresh or winter weekly/spring daily
schedule. Store only normalized current facts, count coverage/exclusions,
source hashes, observation/commit time, exact code/run identity in an immutable
private snapshot. FORCE RLS, no browser/anon/service role grants, no public
surface or forecasting/model modification. New snapshot is a separate
observation, not a revision of an existing forecast. No raw publisher payload
retention. Exclusions remain unknown; previous observations remain historical.
Use latest successful snapshot only with disclosed observation age and
coverage. Owner UI connection through the existing guarded RPC is the next
slice after actual acquisition; no extra owner credential. No paid services.

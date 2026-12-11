# P0.6 — private owner analytics

**Owner decision 2026-12-09:** reuse existing GitHub OAuth via Supabase Auth
and the Supabase Data API. The previous direct PostgreSQL connection design
is superseded before any credential was created. #428 successfully provisioned
the two restricted NOLOGIN roles and fixed read-only snapshot; keep them.
No new password, Vercel environment variable, pooler activation or service key.

## Reviewed access boundary

- Vercel server route checks the current provider identity using trusted
  `auth.getUser()` and `APP_OWNER_GITHUB_ID`, then calls the RPC with the same
  signed session, existing publishable key, bounded scope and timeout.
- Only `authenticated` receives EXECUTE on the exact new
  `public.ff_owner_analytics_rpc(integer,text)`. Anonymous and service
  roles cannot execute it. Every other public routine and relation remains
  covered by the strict public-surface attestation.
- The RPC runs as the existing `ff_owner_analytics` NOLOGIN, NOBYPASSRLS
  reader, with locked search path. Before any report read, it requires
  a current GitHub identity matching the established numeric owner ID,
  verified JWT subject and an existing session for that same user.
  Unlinked, banned, anonymous, missing or revoked sessions fail closed.
  No caller-controlled identity argument or mutable user metadata.
- A private security-barrier view, owned by the managed provisioner with
  existing Auth catalog access, returns only a boolean for that session.
  The restricted reader receives no access to the Auth schema/tables or
  other identity data. The existing private snapshot remains inaccessible
  directly to browser and service roles; its separate NOLOGIN definer has
  the original eight FORCE-RLS policies and column restrictions.
- Neither role gains LOGIN, BYPASSRLS, administrative privileges or direct
  mutation privileges. Temporary schema CREATE and provisioner SET are
  revoked within the provisioning transaction.

## Deployment and verification

`database/provisioning/m4_owner_analytics.sql` is the already-applied base
provisioning. `database/provisioning/m4_owner_analytics_rpc.sql` is separately
applied only after owner-approved reviewed integration and mandatory checks.
It requires both roles, exact snapshot, and unique current owner identity.
CI reproduces managed non-superuser provisioning, positive owner and negative
non-owner/forged metadata/missing or mismatched/revoked session/unlinked/banned/
anonymous/service role cases, exact public-surface posture and the existing
snapshot validator. No real identity or session data is copied into fixtures.
After activation, verify catalog, anonymous API refusal and real owner
retrieval without exposing tokens or payloads. Application failures remain
unavailable, not invented zeros. Do not claim acceptance from synthetic tests.

## Owner experience

The server-rendered /admin/analytics route remains dynamic and uncached. It
displays the existing separate window and strict history, 1X2, expected model
goals (not measured xG), likely scores, totals, BTTS, abstentions, status and
revisions, R15 and window proper scores, coverage and same-cohort baseline
deltas. Team and round filters remain bounded; Zenit has a quick filter.
No changes to frozen models, historical data, source rights, immutable
predictions, post-match protocol or consumed holdout.

## Team-oriented forecast summary

The owner analytics view defaults to a Zenit summary when all teams are selected,
or uses the selected team and round. It derives coverage, expected points
(3P(win)+P(draw)), expected goals for/against and mean win probability directly
from the immutable original window forecasts. It does not merge strict A5
history, count revisions as fixtures, include abstentions in projected totals,
or extrapolate to missing fixtures or the league table. Future/current windows
with no result use the Moscow date or confirmed exact scheduled kickoff;
already-passed confirmed kickoff is not presented as upcoming. Realized points
and goals are compared with the same eligible original preliminary-result
subset, with no numerical comparison when no results qualify. Duplicate,
missing-original or truncated input suppresses the summary. No new DB grants,
network calls, model changes, historical reads or persisted predictions.

## Calendar-to-forecast coverage

The factual calendar links to the immutable original window forecast for the
same directed current-season pair and matching round when present in the
validated scoped snapshot (window ledger admits rounds 18–30, unlike the
broader A5/report filter). Explicit abstentions, absent records, outside-scope
fixtures, ambiguous/truncated history and changed round numbers are distinct.
A score in the factual catalog does not establish preliminary settlement or
change forecast probabilities. The archive A5 remains separate. No extra
request, model computation, privilege or persisted data is introduced.

# P0.6 — private owner analytics

This is an implementation branch, not permission to change production access.

## Narrow server boundary

Existing Vercel metadata exposes only the Supabase publishable key, app base URL,
and owner GitHub ID. The current authenticated client cannot read the FORCE-RLS
private ledgers. Do not reuse the administrative ingest password, a service-role
key, a JWT signing secret, or add browser-role grants.

The proposed dedicated server login `ff_owner_analytics` can only execute
`ff_private.ff_owner_analytics_snapshot(integer,text)` in the private schema.
The function has fixed report SQL, no dynamic SQL, a locked search path, and a
separate NOLOGIN, NOBYPASSRLS owner with scoped column SELECT grants and RLS
policies. Neither role receives model bytes, OIDC receipts, source bodies,
provider identifiers or mutation privileges. Canonical existing owner reports
are used; `node scripts/build-owner-analytics-sql.mjs --check` verifies the
generated provisioning file. Separate window and strict preliminary cohorts
are not combined. Filtered forecast/history arrays are limited to 1001 rows
(overflow explicitly indicated by the UI); metrics stay full-cohort.

`database/provisioning/m4_owner_analytics.sql` is deliberately not an automatic
migration. CI executes it in a rollback-only disposable PG17 transaction.
Both roles start NOLOGIN. Actual role/policy creation, dedicated password/login
activation, production-only server credential and real authenticated owner
retrieval require explicit authorization of that access boundary and secure
provisioning. Do not put a database password in Git, chat, logs, public
artifacts, a NEXT_PUBLIC variable or preview deployments. No production grants
or secrets have been changed. Until an authorized server connection is
available, the UI must fail closed and identify the data as unavailable.

## Owner experience

The server-rendered /admin/analytics route checks existing owner identity before
opening any connection, rejects non-dedicated credentials and arbitrary hosts,
uses verified TLS with the existing pinned Supabase root CA (bundled for serverless
runtime, checked against the canonical certificate and DER fingerprint in CI)
and a bounded read-only transaction, validates the exact
snapshot shape, and never logs database errors or private rows. It displays
current-window and strict history separately, 1X2/model goals/likely scores,
totals and BTTS, explicit abstentions, status and revisions, R15 and window
proper scores/coverage and baseline deltas. Team and round filters are bound
parameters; Zenit has a quick filter. Metrics stay same-cohort, not team-level.
Unknown or failed data reads remain unavailable, never a fake zero or result.

## Activation metadata check

The protected `m4-owner-window-capture.yml` has a separate owner-only
`/m4-owner-analytics-pooler-check` command on #304. The first fixed candidate
check on released #426 returned UNVERIFIED (run 48313463440), as the existing
`M1_PGHOST` does not match the example `aws-0` host. Supabase explicitly states
that the shared pooler cluster index is not derivable from the region:
https://supabase.com/kb/troubleshooting/tenant-or-user-not-found.

Use only the already verified configured host, not a guessed endpoint. The
command accepts the exact documented shared-pooler hostname form for the
independently verified eu-central-1 region, with a canonical numeric index
of at most three digits. It emits only this validated public routing index
or a fixed DIRECT_HOST_ONLY/UNVERIFIED status. It never outputs the configured
host, credentials, connection string, arbitrary substring, private rows or
source responses. No database or source/network request, no capture or
evaluation, no extra secret access. A direct or unrecognized host leaves
session pooler activation blocked. Run only on reviewed protected main; the
command neither provisions a role nor activates a secret.

## Managed PostgreSQL provisioning compatibility

Supabase PostgreSQL 17 uses a non-superuser `postgres` with CREATEROLE. Newly created roles give the creator ADMIN, not SET, by default. The first live provisioning attempt failed atomically at the function ownership transfer (SQLSTATE 42501); both roles and the function remained absent. The generated SQL now grants EXECUTE before ownership transfer, temporarily grants SET (not INHERIT or ADMIN) on the newly created definer only to the current provisioner, and revokes that exact self-grant and temporary schema CREATE before commit. No additional membership is given to either analytics role. The managed provisioner's implicit ADMIN-only membership remains unchanged. CI provisions under a disposable non-superuser CREATEROLE schema/table owner and verifies the absence of residual SET/INHERIT/CREATE plus the original read/denial contract. No credential or real data is included in provisioning SQL.

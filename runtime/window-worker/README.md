# Private forecast worker (disabled build candidate)

This directory is a separate, function-only Vercel project root, not the
existing Next.js project's root. Use Hobby, Frankfurt, Fluid Compute and
include source files outside the root directory for the build. Do not enable
a paid plan, paid add-on, scheduler, public forecast or extra data source.

The build command stages only Python source from the exact checkout; all
source Python files remain canonical in ml/src and scripts. The only public
static asset is robots.txt. This configuration must pass a disabled Git-linked
preview build and route smoke test before it is considered deployable. Verify
the staging step, dependency install, route mapping, bundle contents and
trusted Vercel metadata availability by comparing the staged source manifest
hash to the private preview runtime log and the identity hash to the actual
Git-linked deployment. A local staging test is not a Vercel build. Do not expose source files or a catch-all static repository route.

No secrets or production authorization are required for the disabled preview.
An unsigned request, a GET and a preview request must not connect to the
database. No credentials in Preview/Development. The production enable flag
and separate owner/scheduler signing secrets stay absent until approved
activation; the database must independently authorize the exact deployment,
project and code SHA. A revoked/older deployment cannot execute even with a
valid request signature.

Only after protected integration, disposable PG17 acceptance and disabled
deployment qualification: configure least-privilege DB access, verified TLS,
owner-only server signer and Supabase Cron signer, then separately qualify
actual source/runtime/CPU budgets and real same-run D2/D3a. Existing GitHub
schedules remain unchanged until the new operational path is accepted.

The staging script also bundles the pinned Supabase root CA at
`scripts/certs/supabase-root-2021-ca.crt` and records its digest in the staged
source manifest, which the preview bundle check verifies. The runner pins
`port=5432` (refusing transaction-pooler port `6543` so session advisory locks
span fixture commits) and validates `PGHOST`, then verifies the root CA PEM in
Python against its pinned DER SHA-256 fingerprint and expiry before passing
`sslmode=verify-full` to PostgreSQL. Disposable PostgreSQL 17 CI now also
qualifies the runtime through real TCP LOGIN connections (without `SET ROLE`)
across ACL/FORCE RLS checks, claim-bound D1/D2/D3a writes, cross-session,
replay and revocation refusals. The worker runtime remains disabled and this
PR authorizes no production migration, activation or schedule change.

# Supabase scheduler activation gate (not an activation)

A scheduled dispatch is not a forecast, a completed cycle, or evidence of
D2/D3a. The private attempt UUID identifies a queued request; only the
runtime's durable claim and immutable forecast/check records prove what ran.
pg_net responds asynchronously; a request delayed beyond the signed
60-second admission window is refused, not replayed. A timeout is unknown
until read-only evidence is reconciled. No automatic retry or backfill.

Before enabling:
- Protected main, actual disabled worker build and no-owner refusal, verified
  runtime budget, exact deployment authorization, dedicated DB access and TLS.
- Current Supabase metadata: pgcrypto and Vault present; pg_cron and pg_net
  were absent on 2026-12-22. Enable only under the current owner's authorized
  production change process, review actual extension versions and privileges,
  ensure the request queue, responses and HTTP invocation are not available
  to anon/authenticated/service_role; run security advisors. Never put signing
  secrets or Vault values in CI logs, SQL source, client variables or reports.
- The owner and scheduler keys must differ; configure the scheduler key and
  the reviewed worker deployment/project URL in Vault. Bind worker authorization
  to the exact protected deployment and revision. No preview credentials.
- Qualify one genuine eligible future cycle and same-execution D1/D2/D3a
  using read-only evidence. Do not duplicate the previously failed period.
- Register jobs using documented cron.schedule functions as postgres, never
  directly modify cron.job. Preserve current approved dates and time:
  17 6 * 12,1 1 (December/January Monday) and 17 6 * 2-5 * (February–May
  daily), UTC. Verify the actual Cron timezone and no duplicate active jobs.
  Do not disable GitHub scheduling before separate operational acceptance and
  protected cutover; prevent overlap with an explicit authorized cutover.
  T-60/T-1 lineup scheduling is a separate acceptance criterion and requires
  both verified official XIs, fresh kickoff evidence and no backdating.

Immediately revoke worker authorization (enabled=false under executor lock)
on a confirmed integrity/security failure; any subsequent scheduling change
must follow the authorized procedure. Retain the immutable history.

# Supabase scheduler activation gate (not an activation)

A scheduled dispatch is not a forecast, a completed cycle, or evidence of
D2/D3a. The private attempt UUID identifies a queued request; only the
runtime's durable claim and immutable forecast/check records prove what ran.
pg_net responds asynchronously; a request delayed beyond the signed
60-second admission window is refused, not replayed. A timeout is unknown
until read-only evidence is reconciled. No automatic retry or backfill.

## Scope and dependencies (0032 / 0048)

`database/migrations/0032_m4_window_scheduler_dispatch.sql` creates only the
RLS-protected, append-only queue evidence table
`ff_private.ff_m4_window_scheduler_dispatches` and the `SECURITY INVOKER`
functions `ff_private.ff_m4_schedule_signature(text,uuid,bigint)` and
`ff_private.ff_m4_enqueue_window_refresh()`, with no EXECUTE/DML grants to
`public`, `anon`, `authenticated`, or `service_role`. It installs no
extensions, creates no secrets, registers no cron jobs, and performs no
network requests.

`database/tests/0048_m4_window_scheduler_dispatch.sql` is the disposable
PostgreSQL 17 qualification test (runs in CI only under `m4_disposable_ci=1`,
uses synthetic Vault/pg_net stubs inside a rolled-back transaction, and never
contacts HTTP endpoints or registers cron).

Migration 0032 depends on already-applied `0030_m4_window_execution_lineage.sql`
and `0031_m4_runtime_execution_authorization.sql`. At dispatch time it requires
the latest row in `ff_private.ff_m4_window_runtime_authorizations` (ordered by
`activation_id desc`) to have `enabled=true` and exact `code_sha`, `project_id`,
and `deployment_id`, and copies that identity into the queue evidence row.
This does not replace worker-side admission: the worker still re-validates the
authorization generation, holds the shared cycle advisory lock
(`hashtextextended('ff:m4:window-cycle:executor:v1',0)`), and writes its own
same-session single-use claim. Setting `enabled=false` in a newer generation
(under the executor lock) stops further scheduled dispatches immediately.

Applying migration 0032 does NOT activate scheduling. Activation remains a
separately authorized production change gated by every condition below.

Before enabling:
- Protected main, actual disabled worker build and no-owner refusal, verified
  runtime budget, exact deployment authorization, dedicated DB access and TLS.
- Current Supabase metadata: pgcrypto and Vault present; pg_cron and pg_net
  were absent on 2026-12-22. Enable only under the current owner's authorized
  production change process, review actual extension versions and privileges
  (0032 requires the standard five-argument `net.http_post(text,jsonb,jsonb,jsonb,integer)`
  signature and reads `vault.decrypted_secrets` by unique `name`), ensure the
  request queue, responses, Vault decrypted secrets and HTTP invocation are
  not available to anon/authenticated/service_role; run security advisors.
  Never put signing secrets or Vault values in CI logs, SQL source, client
  variables or reports.
- The owner and scheduler keys must differ; configure the scheduler key
  (`ff_m4_window_scheduler_key`, 32-byte lowercase hex) and the reviewed worker
  deployment URL (`ff_m4_window_worker_url`, exact
  `https://<deployment>.vercel.app/api/m4-window`) in Vault. Bind worker
  authorization to the exact protected deployment and revision. No preview
  credentials.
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

-- Preserve genuine GitHub run metadata. Non-GitHub window executions instead
-- reference an immutable, single-use Vercel request claim (no synthetic GitHub ID).
-- No activation, client grants, scheduler, or service account in this migration.
create table ff_private.ff_m4_window_execution_claims (
  request_id uuid primary key check (request_id::text ~
    '^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$'),
  origin text not null check (origin in ('OWNER','SCHEDULE')),
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  project_id text not null check (project_id ~ '^prj_[A-Za-z0-9]{10,128}$'),
  deployment_id text not null check (deployment_id ~ '^dpl_[A-Za-z0-9]{10,128}$'),
  issued_at timestamptz not null,
  claimed_at timestamptz not null default clock_timestamp(),
  backend_pid integer not null default pg_backend_pid(),
  check (issued_at between claimed_at-interval '60 seconds' and claimed_at+interval '5 seconds'),
  unique (request_id,code_sha)
);

-- The runtime must take the existing shared cycle session lock before claiming
-- a request, and hold it across every transaction in the admitted cycle.
create function ff_private.ff_m4_window_executor_lock_held()
returns boolean language sql volatile set search_path='' as $lock$
  select exists (
    select 1 from pg_catalog.pg_locks l
    where l.locktype='advisory' and l.pid=pg_catalog.pg_backend_pid()
      and l.mode='ExclusiveLock' and l.granted and l.objsubid=1
      and l.classid::bigint=((pg_catalog.hashtextextended('ff:m4:window-cycle:executor:v1',0)>>32)&4294967295)
      and l.objid::bigint=(pg_catalog.hashtextextended('ff:m4:window-cycle:executor:v1',0)&4294967295)
  );
$lock$;
revoke all on function ff_private.ff_m4_window_executor_lock_held()
  from public,anon,authenticated,service_role;

-- Only the currently authorized deployment can claim. Empty history means
-- disabled; an owner-controlled event revokes previous deployments, including
-- direct URLs that retain old environment variables. No runtime write grant.
create table ff_private.ff_m4_window_runtime_authorizations (
  activation_id bigint generated always as identity primary key,
  enabled boolean not null,
  code_sha text check (code_sha ~ '^[a-f0-9]{40}$'),
  project_id text check (project_id ~ '^prj_[A-Za-z0-9]{10,128}$'),
  deployment_id text check (deployment_id ~ '^dpl_[A-Za-z0-9]{10,128}$'),
  authorized_at timestamptz not null default clock_timestamp(),
  check ((enabled and code_sha is not null and project_id is not null
          and deployment_id is not null) or
         (not enabled and code_sha is null and project_id is null and deployment_id is null))
);
alter table ff_private.ff_m4_window_runtime_authorizations enable row level security;
alter table ff_private.ff_m4_window_runtime_authorizations force row level security;
revoke all on ff_private.ff_m4_window_runtime_authorizations
  from public,anon,authenticated,service_role;
revoke all on sequence ff_private.ff_m4_window_runtime_authorizations_activation_id_seq
  from public,anon,authenticated,service_role;

create function ff_private.ff_m4_window_runtime_authorization_guard()
returns trigger language plpgsql set search_path='' as $guard$
begin
  if not ff_private.ff_m4_window_executor_lock_held() then
    raise exception 'M4 authorization requires cycle lock';
  end if;
  new.authorized_at := clock_timestamp();
  return new;
end;
$guard$;
revoke all on function ff_private.ff_m4_window_runtime_authorization_guard()
  from public,anon,authenticated,service_role;
create trigger ff_m4_runtime_authorization_clock before insert
  on ff_private.ff_m4_window_runtime_authorizations for each row
  execute function ff_private.ff_m4_window_runtime_authorization_guard();
create trigger ff_m4_runtime_authorization_immutable before update or delete
  on ff_private.ff_m4_window_runtime_authorizations for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_runtime_authorization_no_truncate before truncate
  on ff_private.ff_m4_window_runtime_authorizations for each statement
  execute function ff_private.ff_reject_ingest_mutation();

create function ff_private.ff_m4_window_execution_claim_guard()
returns trigger language plpgsql set search_path='' as $guard$
begin
  if not ff_private.ff_m4_window_executor_lock_held() then
    raise exception 'M4 execution requires cycle lock';
  end if;
  if not coalesce((
    select a.enabled and a.code_sha=new.code_sha and a.project_id=new.project_id
           and a.deployment_id=new.deployment_id
    from ff_private.ff_m4_window_runtime_authorizations a
    order by a.activation_id desc limit 1
  ),false) then
    raise exception 'M4 runtime deployment not authorized';
  end if;
  new.claimed_at := clock_timestamp();
  new.backend_pid := pg_backend_pid();
  return new;
end;
$guard$;
revoke all on function ff_private.ff_m4_window_execution_claim_guard()
  from public,anon,authenticated,service_role;
create trigger ff_m4_window_execution_claim_clock before insert
  on ff_private.ff_m4_window_execution_claims for each row
  execute function ff_private.ff_m4_window_execution_claim_guard();
create trigger ff_m4_window_execution_claim_immutable before update or delete
  on ff_private.ff_m4_window_execution_claims for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_window_execution_claim_no_truncate before truncate
  on ff_private.ff_m4_window_execution_claims for each statement
  execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_window_execution_claims enable row level security;
alter table ff_private.ff_m4_window_execution_claims force row level security;
revoke all on ff_private.ff_m4_window_execution_claims
  from public,anon,authenticated,service_role;

-- A service row needs the actual claim from the same dedicated database
-- session, current code revision and five-minute maximum worker lifetime.
-- Legacy GitHub rows return immediately and need no new table privileges.
create function ff_private.ff_m4_window_execution_lineage_guard()
returns trigger language plpgsql set search_path='' as $guard$
begin
  if new.vercel_execution_id is null then return new; end if;
  if not ff_private.ff_m4_window_executor_lock_held() or not exists (
    select 1 from ff_private.ff_m4_window_execution_claims c
    where c.request_id=new.vercel_execution_id and c.code_sha=new.code_sha
      and c.backend_pid=pg_backend_pid()
      and c.claimed_at<=clock_timestamp()
      and c.claimed_at>=clock_timestamp()-interval '300 seconds'
  ) then raise exception 'M4 execution lineage refused'; end if;
  return new;
end;
$guard$;
revoke all on function ff_private.ff_m4_window_execution_lineage_guard()
  from public,anon,authenticated,service_role;

-- D2 and D3a retain their existing immutable refresh_id linkage. Historical
-- rows are not rewritten. The separate daily catalog runner is not migrated here.
do $migration$
declare t text;
begin
  foreach t in array array[
    'ff_m4_window_forecasts','ff_m4_window_schedule_revisions','ff_m4_window_result_revisions',
    'ff_m4_cold_start_forecasts','ff_m4_cold_start_result_revisions','ff_m4_round_refresh_checks'
  ] loop
    execute format('alter table ff_private.%I '
      'alter column github_run_id drop not null, alter column github_run_attempt drop not null, '
      'add column vercel_execution_id uuid, '
      'add constraint ff_m4_exclusive_execution_lineage check ('
        '(github_run_id is not null and github_run_attempt is not null and vercel_execution_id is null) or '
        '(github_run_id is null and github_run_attempt is null and vercel_execution_id is not null)), '
      'add constraint ff_m4_vercel_execution_ref foreign key (vercel_execution_id,code_sha) '
        'references ff_private.ff_m4_window_execution_claims(request_id,code_sha)',t);
    execute format('create index %I on ff_private.%I(vercel_execution_id,code_sha)',t||'_exec_idx',t);
    execute format('create trigger zz_ff_m4_execution_lineage before insert on ff_private.%I '
      'for each row execute function ff_private.ff_m4_window_execution_lineage_guard()',t);
  end loop;
end;
$migration$;

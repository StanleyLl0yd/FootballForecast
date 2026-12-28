-- Least-privilege non-GitHub runtime authorization. Additive: this migration
-- creates no role, credential, scheduler or activation, and grants nothing to
-- client roles. Provisioning of the dedicated execution identity is a separate
-- reviewed step (database/provisioning/m4_window_runtime.sql).
--
-- A dedicated execution identity (role ff_m4_window_runtime) must not fabricate
-- legacy GitHub run lineage, and its M4 writes must reference an immutable
-- same-session execution claim bound to the current runtime authorization
-- generation and held exclusive cycle lock. Legacy GitHub writers are
-- unchanged: they are not members of the runtime role.
set local statement_timeout = '60s';

-- Shared marker for the M4 lineage guards: the current effective role is the
-- dedicated non-GitHub runtime identity. Superuser and BYPASSRLS owners are
-- never treated as runtime, and a missing role simply yields false. Not
-- executable by client roles.
create or replace function ff_private.ff_m4_window_runtime_writer()
returns boolean language sql stable set search_path='' as $runtime$
  select exists(select 1
    from pg_catalog.pg_roles u, pg_catalog.pg_roles r
    where u.rolname=current_user and not u.rolsuper and not u.rolbypassrls
      and r.rolname='ff_m4_window_runtime'
      and pg_catalog.pg_has_role(u.oid,r.oid,'USAGE'));
$runtime$;
revoke all on function ff_private.ff_m4_window_runtime_writer()
  from public,anon,authenticated,service_role;

-- Bind every runtime-issued claim to the authorization generation current
-- when it was claimed. History is append-only; a later revocation row makes
-- all earlier claims ineffective for lineage and D2/D3a writes.
alter table ff_private.ff_m4_window_execution_claims
  add column activation_id bigint;
alter table ff_private.ff_m4_window_execution_claims
  add constraint ff_m4_execution_claim_activation_fk
  foreign key (activation_id)
  references ff_private.ff_m4_window_runtime_authorizations(activation_id);

create or replace function ff_private.ff_m4_window_execution_claim_guard()
returns trigger language plpgsql set search_path='' as $guard$
declare
  v_activation bigint;
begin
  if not ff_private.ff_m4_window_executor_lock_held() then
    raise exception 'M4 execution requires cycle lock';
  end if;
  select a.activation_id into v_activation
    from ff_private.ff_m4_window_runtime_authorizations a
    where a.enabled and a.code_sha=new.code_sha and a.project_id=new.project_id
      and a.deployment_id=new.deployment_id
      and a.activation_id=(select max(x.activation_id)
        from ff_private.ff_m4_window_runtime_authorizations x);
  if v_activation is null then
    raise exception 'M4 runtime deployment not authorized';
  end if;
  new.activation_id := v_activation;
  new.claimed_at := clock_timestamp();
  new.backend_pid := pg_backend_pid();
  return new;
end;
$guard$;
revoke all on function ff_private.ff_m4_window_execution_claim_guard()
  from public,anon,authenticated,service_role;

-- Replace the lineage guard from 0030: identical for GitHub writers. Vercel
-- writes still require the shared exclusive cycle lock, the same-session,
-- same-code, unexpired claim, and that the claim's authorization generation
-- is still the latest enabled row; a runtime writer is refused the legacy
-- GitHub branch. The legacy GitHub branch is deliberately inlined (no helper
-- call), so a minimally privileged legacy writer needs no helper EXECUTE.
create or replace function ff_private.ff_m4_window_execution_lineage_guard()
returns trigger language plpgsql set search_path='' as $guard$
declare
  v_current bigint;
begin
  if new.vercel_execution_id is null then
    if exists(select 1
      from pg_catalog.pg_roles u, pg_catalog.pg_roles r
      where u.rolname=current_user and not u.rolsuper and not u.rolbypassrls
        and r.rolname='ff_m4_window_runtime'
        and pg_catalog.pg_has_role(u.oid,r.oid,'USAGE'))
    then raise exception 'M4 execution lineage refused'; end if;
    return new;
  end if;
  select a.activation_id into v_current
    from ff_private.ff_m4_window_runtime_authorizations a
    order by a.activation_id desc limit 1;
  if v_current is null or not exists(
    select 1 from ff_private.ff_m4_window_runtime_authorizations a
    where a.activation_id=v_current and a.enabled
  ) or not ff_private.ff_m4_window_executor_lock_held() or not exists (
    select 1 from ff_private.ff_m4_window_execution_claims c
    where c.request_id=new.vercel_execution_id and c.code_sha=new.code_sha
      and c.activation_id=v_current and c.activation_id is not null
      and c.backend_pid=pg_backend_pid()
      and c.claimed_at<=clock_timestamp()
      and c.claimed_at>=clock_timestamp()-interval '300 seconds'
  ) then raise exception 'M4 execution lineage refused'; end if;
  return new;
end;
$guard$;
revoke all on function ff_private.ff_m4_window_execution_lineage_guard()
  from public,anon,authenticated,service_role;

-- D2 (current form) and D3a (RPL calendar context) records previously carried
-- only the immutable refresh_id. They now carry the same exclusive execution
-- lineage: a nullable Vercel request reference, constrained to an immutable
-- claim, for the same-session, same-code, unexpired identity bound to the
-- current enabled authorization generation. Historical rows and the legacy
-- GitHub path (all lineage columns null) are unchanged, and that branch is
-- again inlined so legacy writers need no helper EXECUTE.
-- Bind D2/D3a writes to the validated same-session claim when a Vercel request
-- id is present, and refuse a runtime writer that omits it. Neither table has
-- its own code_sha column; both reference the round refresh check created by
-- the same validated execution claim, whose code_sha must match the claim.
create or replace function ff_private.ff_m4_d2d3a_execution_claim_guard()
returns trigger language plpgsql set search_path='' as $claim$
declare
  v_claim record;
  v_current bigint;
begin
  if new.vercel_execution_id is null then
    if exists(select 1
      from pg_catalog.pg_roles u, pg_catalog.pg_roles r
      where u.rolname=current_user and not u.rolsuper and not u.rolbypassrls
        and r.rolname='ff_m4_window_runtime'
        and pg_catalog.pg_has_role(u.oid,r.oid,'USAGE'))
    then raise exception 'M4 D2/D3a execution lineage refused'; end if;
    return new;
  end if;
  if not ff_private.ff_m4_window_executor_lock_held() then
    raise exception 'M4 D2/D3a execution lineage refused';
  end if;
  select a.activation_id into v_current
    from ff_private.ff_m4_window_runtime_authorizations a
    order by a.activation_id desc limit 1;
  if v_current is null or not exists(
    select 1 from ff_private.ff_m4_window_runtime_authorizations a
    where a.activation_id=v_current and a.enabled
  ) then raise exception 'M4 D2/D3a execution lineage refused'; end if;
  select c.code_sha, c.backend_pid, c.claimed_at, c.activation_id into v_claim
    from ff_private.ff_m4_window_execution_claims c
    where c.request_id=new.vercel_execution_id;
  if not found or v_claim.activation_id is null
     or v_claim.activation_id<>v_current
     or not exists (select 1 from ff_private.ff_m4_round_refresh_checks r
       where r.id=new.refresh_id
         and r.vercel_execution_id=new.vercel_execution_id
         and r.code_sha=v_claim.code_sha)
     or v_claim.backend_pid<>pg_backend_pid()
     or v_claim.claimed_at>clock_timestamp()
     or v_claim.claimed_at<clock_timestamp()-interval '300 seconds'
  then raise exception 'M4 D2/D3a execution lineage refused'; end if;
  return new;
end;
$claim$;
do $migration$
declare t text;
begin
  foreach t in array array[
    'ff_m4_current_form_forecasts','ff_m4_rpl_rest_context'
  ] loop
    execute format('alter table ff_private.%I add column vercel_execution_id uuid, '
      'add constraint %I foreign key (vercel_execution_id) '
      'references ff_private.ff_m4_window_execution_claims(request_id)',t,t||'_vercel_ref');
    execute format('create index %I on ff_private.%I(vercel_execution_id)',t||'_exec_idx',t);
    execute format('create trigger aa_ff_m4_d2d3a_execution_claim before insert '
      'on ff_private.%I for each row execute function '
      'ff_private.ff_m4_d2d3a_execution_claim_guard()',t);
  end loop;
end;
$migration$;

revoke all on function ff_private.ff_m4_d2d3a_execution_claim_guard()
  from public,anon,authenticated,service_role;

-- Disposable PG17 only. Stub Vault and pg_net; never perform HTTP or register Cron.
\if :m4_disposable_ci
begin;
create schema if not exists extensions;
create extension if not exists pgcrypto with schema extensions;
create schema vault;
create schema net;
create table vault.decrypted_secrets(name text primary key,decrypted_secret text not null);
create table net.http_request_queue(
  id bigint generated always as identity primary key,
  url text,body jsonb,headers jsonb,timeout_milliseconds integer
);
create table net._http_response(id bigint);
create function net.http_post(url text,body jsonb default '{}'::jsonb,
  params jsonb default '{}'::jsonb,headers jsonb default '{}'::jsonb,
  timeout_milliseconds integer default 2000)
returns bigint language sql set search_path='' as $stub$
  insert into net.http_request_queue(url,body,headers,timeout_milliseconds)
  values ($1,$2,$4,$5) returning id;
$stub$;
revoke all on function net.http_post(text,jsonb,jsonb,jsonb,integer)
  from public,anon,authenticated,service_role;
revoke all on net.http_request_queue,net._http_response from public,anon,authenticated,service_role;
create function pg_temp.fail_dispatch_insert()
returns trigger language plpgsql set search_path='' as $fail$
begin
  raise exception 'forced evidence failure %',(select decrypted_secret
    from vault.decrypted_secrets where name='ff_m4_window_scheduler_key');
end;
$fail$;
do $test$
declare
  id uuid;
  queued record;
  request record;
  lock_key bigint := hashtextextended('ff:m4:window-cycle:executor:v1',0);
  client_role text;
  privilege_name text;
  diag_detail text;
  diag_hint text;
  diag_context text;
begin
  if ff_private.ff_m4_schedule_signature(repeat('62',32),
      'cced178a-a915-42b2-8979-97ad35f03824',1797897600)
      <>'2084af59cfbb7eb65d0c889bfba5c10a7d61267f1f3f0ca10884f04f3d808cd3'
  then raise exception 'schedule HMAC protocol mismatch'; end if;
  begin
    perform ff_private.ff_m4_schedule_signature('bad-key',
      'cced178a-a915-42b2-8979-97ad35f03824',1797897600);
    raise exception 'invalid signing key accepted';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_SIGNING_REFUSED' then raise; end if;
  end;
  if not exists (select 1 from pg_class
      where oid='ff_private.ff_m4_window_scheduler_dispatches'::regclass
        and relrowsecurity and relforcerowsecurity)
  then raise exception 'scheduler attempt RLS missing'; end if;
  if (select count(*) from pg_proc p join pg_namespace n on n.oid=p.pronamespace
      where n.nspname='ff_private'
        and p.proname in ('ff_m4_schedule_signature','ff_m4_enqueue_window_refresh')
        and not p.prosecdef and exists (select 1 from unnest(p.proconfig) cfg
          where cfg in ('search_path=','search_path=""')))<>2
  then raise exception 'scheduler function security/search_path contract broken'; end if;
  if (select count(*) from pg_trigger where not tgisinternal and tgenabled='O'
      and tgrelid='ff_private.ff_m4_window_scheduler_dispatches'::regclass
      and tgname in ('ff_m4_scheduler_dispatch_immutable','ff_m4_scheduler_dispatch_no_truncate'))<>2
  then raise exception 'scheduler immutability triggers missing'; end if;
  foreach client_role in array array['public','anon','authenticated','service_role'] loop
    if has_function_privilege(client_role,'ff_private.ff_m4_enqueue_window_refresh()','EXECUTE')
       or has_function_privilege(client_role,'ff_private.ff_m4_schedule_signature(text,uuid,bigint)','EXECUTE')
    then raise exception 'scheduler client function privilege'; end if;
    foreach privilege_name in array array['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'] loop
      if has_table_privilege(client_role,'ff_private.ff_m4_window_scheduler_dispatches',privilege_name)
      then raise exception 'scheduler client table privilege'; end if;
    end loop;
  end loop;

  -- Empty authorization history refuses before touching Vault or pg_net.
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'disabled runtime queued';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;

  -- Exact shared cycle session lock key checked by ff_m4_window_executor_lock_held().
  perform pg_advisory_lock(lock_key);
  insert into ff_private.ff_m4_window_runtime_authorizations(enabled,code_sha,project_id,deployment_id)
    values (true,repeat('c',40),'prj_Synthetic123','dpl_Synthetic123');
  perform pg_advisory_unlock(lock_key);

  -- Enabled authorization with missing Vault secrets fails closed (INTO STRICT,
  -- 0 rows) without leaking SQLERRM detail or queuing an HTTP request.
  insert into vault.decrypted_secrets values
    ('ff_m4_window_worker_url','https://synthetic-worker.vercel.app/api/m4-window');
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'missing Vault key accepted';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;
  if (select count(*) from net.http_request_queue)<>0
    or (select count(*) from ff_private.ff_m4_window_scheduler_dispatches)<>0
  then raise exception 'missing Vault key queued records'; end if;

  insert into vault.decrypted_secrets values
    ('ff_m4_window_scheduler_key',repeat('62',32));
  id := ff_private.ff_m4_enqueue_window_refresh();
  select * into strict queued from ff_private.ff_m4_window_scheduler_dispatches where request_id=id;
  select * into strict request from net.http_request_queue q where q.id=queued.net_request_id;
  if request.url<>'https://synthetic-worker.vercel.app/api/m4-window'
     or (request.body->>'version')::integer<>1
     or request.body->>'origin'<>'SCHEDULE' or request.body->>'request_id'<>id::text
     or request.body->>'purpose'<>'WINDOW_CAPTURE' or request.timeout_milliseconds<>290000
     or (request.body->>'issued_at')::bigint not between extract(epoch from clock_timestamp())-60
        and extract(epoch from clock_timestamp())+5
     or request.headers->>'X-M4-Signature'<>ff_private.ff_m4_schedule_signature(
        repeat('62',32),id,(request.body->>'issued_at')::bigint)
     or queued.code_sha<>repeat('c',40) or queued.project_id<>'prj_Synthetic123'
     or queued.deployment_id<>'dpl_Synthetic123'
  then raise exception 'unexpected scheduler envelope'; end if;

  begin
    update ff_private.ff_m4_window_scheduler_dispatches set net_request_id=2 where request_id=id;
    raise exception 'scheduler attempt changed';
  exception when raise_exception then
    if sqlerrm<>'Source snapshot history is append-only' then raise; end if;
  end;
  begin
    delete from ff_private.ff_m4_window_scheduler_dispatches where request_id=id;
    raise exception 'scheduler attempt deleted';
  exception when raise_exception then
    if sqlerrm<>'Source snapshot history is append-only' then raise; end if;
  end;
  begin
    truncate ff_private.ff_m4_window_scheduler_dispatches;
    raise exception 'scheduler attempt truncated';
  exception when raise_exception then
    if sqlerrm<>'Source snapshot history is append-only' then raise; end if;
  end;

  -- Even BYPASSRLS client roles lack ACL grants and function EXECUTE; postgres-only guard holds.
  execute 'set local role service_role';
  begin
    perform count(*) from ff_private.ff_m4_window_scheduler_dispatches;
    raise exception 'service_role read scheduler evidence';
  exception when insufficient_privilege then null; end;
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'service_role executed scheduler';
  exception when insufficient_privilege then null; end;
  execute 'reset role';
  if current_user<>'postgres' then raise exception 'role reset failed'; end if;

  -- A client-readable queue or Vault must refuse before any additional network enqueue.
  grant select on net.http_request_queue to authenticated;
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'unsafe client-readable queue accepted';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;
  revoke select on net.http_request_queue from authenticated;
  grant select on vault.decrypted_secrets to anon;
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'client-readable Vault accepted';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;
  revoke select on vault.decrypted_secrets from anon;

  update vault.decrypted_secrets set decrypted_secret='http://synthetic-worker.vercel.app/api/m4-window'
    where name='ff_m4_window_worker_url';
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'unsafe URL accepted';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;
  update vault.decrypted_secrets set decrypted_secret='https://synthetic-worker.vercel.app/api/m4-window?next=evil'
    where name='ff_m4_window_worker_url';
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'URL query accepted';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;
  update vault.decrypted_secrets set decrypted_secret='https://synthetic-worker.vercel.app/api/m4-window'
    where name='ff_m4_window_worker_url';

  -- NULL secret must refuse rather than pass NULL through STRICT signer into http_post.
  alter table vault.decrypted_secrets alter column decrypted_secret drop not null;
  update vault.decrypted_secrets set decrypted_secret=null where name='ff_m4_window_scheduler_key';
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'NULL Vault secret accepted';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;
  update vault.decrypted_secrets set decrypted_secret=repeat('62',32) where name='ff_m4_window_scheduler_key';
  alter table vault.decrypted_secrets alter column decrypted_secret set not null;

  -- Raw pg_net errors containing signed headers must never leak through SQLERRM/DETAIL/HINT/CONTEXT.
  create or replace function net.http_post(url text,body jsonb default '{}'::jsonb,
    params jsonb default '{}'::jsonb,headers jsonb default '{}'::jsonb,
    timeout_milliseconds integer default 2000)
  returns bigint language plpgsql set search_path='' as $stub$
  begin
    raise exception 'pg_net failure sig=% RAW_PGNET_SECRET_SENTINEL',headers->>'X-M4-Signature';
  end;
  $stub$;
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'pg_net failure accepted';
  exception when raise_exception then
    get stacked diagnostics diag_detail=pg_exception_detail,diag_hint=pg_exception_hint,
      diag_context=pg_exception_context;
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' or coalesce(diag_detail,'')<>'' or coalesce(diag_hint,'')<>''
       or coalesce(diag_context,'') like '%RAW_PGNET_SECRET_SENTINEL%'
       or coalesce(diag_context,'') like '%sig=%'
    then raise; end if;
  end;
  create or replace function net.http_post(url text,body jsonb default '{}'::jsonb,
    params jsonb default '{}'::jsonb,headers jsonb default '{}'::jsonb,
    timeout_milliseconds integer default 2000)
  returns bigint language sql set search_path='' as $stub$
    insert into net.http_request_queue(url,body,headers,timeout_milliseconds)
    values ($1,$2,$4,$5) returning id;
  $stub$;

  -- Failure after http_post rolls back both the pg_net queue row and evidence insert.
  create trigger zz_test_fail_dispatch before insert
    on ff_private.ff_m4_window_scheduler_dispatches for each row
    execute function pg_temp.fail_dispatch_insert();
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'failing evidence insert accepted';
  exception when raise_exception then
    get stacked diagnostics diag_detail=pg_exception_detail,diag_hint=pg_exception_hint,
      diag_context=pg_exception_context;
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' or coalesce(diag_detail,'')<>'' or coalesce(diag_hint,'')<>''
       or coalesce(diag_context,'') like '%'||repeat('62',32)||'%'
    then raise; end if;
  end;
  drop trigger zz_test_fail_dispatch on ff_private.ff_m4_window_scheduler_dispatches;

  -- A later disabled generation revokes scheduler eligibility immediately.
  perform pg_advisory_lock(lock_key);
  insert into ff_private.ff_m4_window_runtime_authorizations(enabled) values (false);
  perform pg_advisory_unlock(lock_key);
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'revoked runtime queued';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;

  if (select count(*) from net.http_request_queue)<>1
    or (select count(*) from ff_private.ff_m4_window_scheduler_dispatches)<>1
  then raise exception 'unexpected queue/attempt records'; end if;
end;
$test$;
rollback;
\echo M4_WINDOW_SCHEDULER_DISPATCH_PG17_PASS
\else
select 1/0;
\endif

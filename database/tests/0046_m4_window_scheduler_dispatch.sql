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
insert into vault.decrypted_secrets values
  ('ff_m4_window_worker_url','https://synthetic-worker.vercel.app/api/m4-window'),
  ('ff_m4_window_scheduler_key',repeat('62',32));
do $test$
declare
  id uuid;
  queued record;
  request record;
  lock_key bigint := hashtextextended('ff:m4:window-cycle:executor:v1',0);
  client_role text;
begin
  if ff_private.ff_m4_schedule_signature(repeat('62',32),
      'cced178a-a915-42b2-8979-97ad35f03824',1797897600)
      <>'2084af59cfbb7eb65d0c889bfba5c10a7d61267f1f3f0ca10884f04f3d808cd3'
  then raise exception 'schedule HMAC protocol mismatch'; end if;
  if not exists (select 1 from pg_class
      where oid='ff_private.ff_m4_window_scheduler_dispatches'::regclass
        and relrowsecurity and relforcerowsecurity)
  then raise exception 'scheduler attempt RLS missing'; end if;
  foreach client_role in array array['anon','authenticated','service_role'] loop
    if has_function_privilege(client_role,'ff_private.ff_m4_enqueue_window_refresh()','EXECUTE')
       or has_function_privilege(client_role,'ff_private.ff_m4_schedule_signature(text,uuid,bigint)','EXECUTE')
       or has_table_privilege(client_role,'ff_private.ff_m4_window_scheduler_dispatches','SELECT,INSERT,UPDATE,DELETE,TRUNCATE')
    then raise exception 'scheduler client privilege'; end if;
  end loop;
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'disabled runtime queued';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;
  perform pg_advisory_lock(lock_key);
  insert into ff_private.ff_m4_window_runtime_authorizations(enabled,code_sha,project_id,deployment_id)
    values (true,repeat('c',40),'prj_Synthetic123','dpl_Synthetic123');
  perform pg_advisory_unlock(lock_key);
  id := ff_private.ff_m4_enqueue_window_refresh();
  select * into strict queued from ff_private.ff_m4_window_scheduler_dispatches where request_id=id;
  select * into strict request from net.http_request_queue q where q.id=queued.net_request_id;
  if request.url<>'https://synthetic-worker.vercel.app/api/m4-window'
     or request.body->>'origin'<>'SCHEDULE' or request.body->>'request_id'<>id::text
     or request.body->>'purpose'<>'WINDOW_CAPTURE' or request.timeout_milliseconds<>290000
     or request.headers->>'X-M4-Signature'<>ff_private.ff_m4_schedule_signature(
        repeat('62',32),id,(request.body->>'issued_at')::bigint)
     or queued.code_sha<>repeat('c',40)
  then raise exception 'unexpected scheduler envelope'; end if;
  begin
    update ff_private.ff_m4_window_scheduler_dispatches set net_request_id=2 where request_id=id;
    raise exception 'scheduler attempt changed';
  exception when raise_exception then
    if sqlerrm='scheduler attempt changed' then raise; end if;
  end;
  -- A client-readable queue must refuse before any additional network enqueue.
  grant select on net.http_request_queue to authenticated;
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'unsafe client-readable queue accepted';
  exception when raise_exception then
    if sqlerrm<>'M4_SCHEDULE_DISPATCH_REFUSED' then raise; end if;
  end;
  revoke select on net.http_request_queue from authenticated;
  update vault.decrypted_secrets set decrypted_secret='http://synthetic-worker.vercel.app/api/m4-window'
    where name='ff_m4_window_worker_url';
  begin
    perform ff_private.ff_m4_enqueue_window_refresh();
    raise exception 'unsafe URL accepted';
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

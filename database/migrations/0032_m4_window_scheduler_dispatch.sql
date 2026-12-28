-- Private queue evidence only. No extension installation, secrets, grants,
-- cron registration or network request is performed by this migration.
create table ff_private.ff_m4_window_scheduler_dispatches (
  request_id uuid primary key check (request_id::text ~
    '^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$'),
  net_request_id bigint not null check (net_request_id > 0),
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  project_id text not null check (project_id ~ '^prj_[A-Za-z0-9]{10,128}$'),
  deployment_id text not null check (deployment_id ~ '^dpl_[A-Za-z0-9]{10,128}$'),
  issued_at timestamptz not null,
  queued_at timestamptz not null default clock_timestamp(),
  check (queued_at between issued_at and issued_at+interval '60 seconds')
);
alter table ff_private.ff_m4_window_scheduler_dispatches enable row level security;
alter table ff_private.ff_m4_window_scheduler_dispatches force row level security;
revoke all on ff_private.ff_m4_window_scheduler_dispatches from public,anon,authenticated,service_role;
create trigger ff_m4_scheduler_dispatch_immutable before update or delete
  on ff_private.ff_m4_window_scheduler_dispatches for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_scheduler_dispatch_no_truncate before truncate
  on ff_private.ff_m4_window_scheduler_dispatches for each statement
  execute function ff_private.ff_reject_ingest_mutation();

create function ff_private.ff_m4_schedule_signature(
  secret_hex text, dispatch_id uuid, issued_epoch bigint
) returns text language plpgsql immutable strict security invoker set search_path='' as $sign$
begin
  if secret_hex !~ '^[a-f0-9]{64}$' or issued_epoch<=0 or
     dispatch_id::text !~ '^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$'
  then raise exception 'M4_SCHEDULE_SIGNING_REFUSED'; end if;
  return encode(extensions.hmac(
    convert_to('footballforecast:m4-window-dispatch:v1'||chr(10)||
               'SCHEDULE'||chr(10)||dispatch_id::text||chr(10)||issued_epoch::text,'UTF8'),
    decode(secret_hex,'hex'),'sha256'),'hex');
end;
$sign$;
revoke all on function ff_private.ff_m4_schedule_signature(text,uuid,bigint)
  from public,anon,authenticated,service_role;

-- Called only by the separately authorized postgres-owned Cron job.
-- Vault and pg_net are required at execution, not created implicitly.
create function ff_private.ff_m4_enqueue_window_refresh()
returns uuid language plpgsql volatile security invoker set search_path='' as $queue$
declare
  active record;
  dispatch_id uuid;
  issued_epoch bigint;
  worker_url text;
  secret_hex text;
  signed text;
  net_id bigint;
  client_role text;
begin
  if current_user<>'postgres' then raise exception 'M4_SCHEDULE_DISPATCH_REFUSED'; end if;
  select a.enabled,a.code_sha,a.project_id,a.deployment_id into active
    from ff_private.ff_m4_window_runtime_authorizations a
    order by a.activation_id desc limit 1;
  if not found or active.enabled is distinct from true
  then raise exception 'M4_SCHEDULE_DISPATCH_REFUSED'; end if;
  -- Do not queue a fresh signature where untrusted database roles can read it.
  foreach client_role in array array['anon','authenticated','service_role'] loop
    if has_table_privilege(client_role,'vault.decrypted_secrets','SELECT')
       or has_table_privilege(client_role,'net.http_request_queue','SELECT,INSERT,UPDATE,DELETE,TRUNCATE')
       or has_table_privilege(client_role,'net._http_response','SELECT,INSERT,UPDATE,DELETE,TRUNCATE')
       or has_function_privilege(client_role,'net.http_post(text,jsonb,jsonb,jsonb,integer)','EXECUTE')
    then raise exception 'M4_SCHEDULE_DISPATCH_REFUSED'; end if;
  end loop;
  select decrypted_secret into strict worker_url from vault.decrypted_secrets
    where name='ff_m4_window_worker_url';
  select decrypted_secret into strict secret_hex from vault.decrypted_secrets
    where name='ff_m4_window_scheduler_key';
  if worker_url is null or secret_hex is null
    or worker_url !~ '^https://[a-z0-9][a-z0-9-]{0,62}\.vercel\.app/api/m4-window$'
    or secret_hex !~ '^[a-f0-9]{64}$'
  then raise exception 'M4_SCHEDULE_DISPATCH_REFUSED'; end if;
  dispatch_id := gen_random_uuid();
  issued_epoch := floor(extract(epoch from clock_timestamp()))::bigint;
  signed := ff_private.ff_m4_schedule_signature(secret_hex,dispatch_id,issued_epoch);
  if signed is null then raise exception 'M4_SCHEDULE_DISPATCH_REFUSED'; end if;
  net_id := net.http_post(
    url:=worker_url,
    body:=jsonb_build_object('version',1,'origin','SCHEDULE','request_id',dispatch_id,
                            'issued_at',issued_epoch,'purpose','WINDOW_CAPTURE'),
    headers:=jsonb_build_object('Content-Type','application/json','X-M4-Signature',signed),
    timeout_milliseconds:=290000
  );
  -- pg_net only starts the HTTP request after transaction commit. The UUID
  -- relates queue evidence to a genuine worker claim, never to invented results.
  insert into ff_private.ff_m4_window_scheduler_dispatches
    (request_id,net_request_id,code_sha,project_id,deployment_id,issued_at)
  values (dispatch_id,net_id,active.code_sha,active.project_id,active.deployment_id,
          to_timestamp(issued_epoch));
  return dispatch_id;
exception when others then
  raise exception 'M4_SCHEDULE_DISPATCH_REFUSED';
end;
$queue$;
revoke all on function ff_private.ff_m4_enqueue_window_refresh()
  from public,anon,authenticated,service_role;

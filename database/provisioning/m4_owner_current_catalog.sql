-- Owner-only extension of the existing guarded RPC; apply after 0024.
-- Run atomically with the existing managed provisioning identity.
do $preflight$
begin
  if (select count(*) from pg_roles where rolname in
      ('ff_owner_analytics','ff_owner_analytics_definer')
      and not (rolcanlogin or rolbypassrls or rolsuper or rolcreaterole
        or rolcreatedb or rolreplication or rolinherit)) <> 2
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or has_schema_privilege('ff_owner_analytics','auth','USAGE')
     or not has_function_privilege('ff_owner_analytics',
       'ff_private.ff_owner_analytics_snapshot(integer,text)','EXECUTE')
     or not exists(select 1 from pg_proc where
       oid='public.ff_owner_analytics_rpc(integer,text)'::regprocedure
       and pg_get_userbyid(proowner)='ff_owner_analytics'
       and prosecdef and provolatile='s' and proconfig=array['search_path=""']
       and prosrc=$previous$
begin
  if not exists(select 1 from ff_private.ff_owner_analytics_identity where allowed) then
    raise exception 'Owner analytics access denied' using errcode='42501';
  end if;
  return ff_private.ff_owner_analytics_snapshot(p_round,p_team);
end;
$previous$)
  then raise exception 'Current catalog analytics prerequisites not satisfied'; end if;
end;
$preflight$;

grant select (season,observed_at,committed_at,agreed_finished,agreed_scheduled,
  excluded,facts,publication_allowed,holdout_2025_26_read,github_run_id,github_run_attempt)
  on ff_private.ff_current_rpl_catalog_observations to ff_owner_analytics_definer;
create policy ff_owner_analytics_select on ff_private.ff_current_rpl_catalog_observations
  for select to ff_owner_analytics_definer using
    (season='2026/27' and not (publication_allowed or holdout_2025_26_read));

create function ff_private.ff_owner_current_catalog()
returns jsonb language sql stable security definer set search_path='' as $catalog$
select pg_catalog.jsonb_build_object(
  'season',season,'observed_at',observed_at,'committed_at',committed_at,
  'agreed_finished',agreed_finished,'agreed_scheduled',agreed_scheduled,
  'excluded',excluded,'facts',facts)
from ff_private.ff_current_rpl_catalog_observations
where season='2026/27' and not (publication_allowed or holdout_2025_26_read)
order by observed_at desc,committed_at desc,github_run_id desc,github_run_attempt desc
limit 1;
$catalog$;
revoke all on function ff_private.ff_owner_current_catalog() from public,anon,authenticated,service_role;
grant execute on function ff_private.ff_owner_current_catalog() to ff_owner_analytics;
grant ff_owner_analytics_definer to current_user with admin false, inherit false, set true granted by current_user;
grant create on schema ff_private to ff_owner_analytics_definer;
alter function ff_private.ff_owner_current_catalog() owner to ff_owner_analytics_definer;
revoke create on schema ff_private from ff_owner_analytics_definer;
revoke ff_owner_analytics_definer from current_user granted by current_user;

grant create on schema public to ff_owner_analytics;
do $upgrade$
declare provisioner text:=current_user;
begin
  execute format('grant ff_owner_analytics to %I with admin false, inherit false, set true granted by %I',
    provisioner,provisioner);
  execute 'set local role ff_owner_analytics';
  execute $ddl$
create or replace function public.ff_owner_analytics_rpc(p_round integer,p_team text)
returns jsonb language plpgsql stable security definer set search_path='' as $rpc$
declare snapshot jsonb;
begin
  if not exists(select 1 from ff_private.ff_owner_analytics_identity where allowed) then
    raise exception 'Owner analytics access denied' using errcode='42501';
  end if;
  snapshot:=ff_private.ff_owner_analytics_snapshot(p_round,p_team);
  if snapshot is null then return null; end if;
  return snapshot || pg_catalog.jsonb_build_object(
    'current_catalog',ff_private.ff_owner_current_catalog());
end;
$rpc$;
$ddl$;
  execute format('set local role %I',provisioner);
  execute format('revoke ff_owner_analytics from %I granted by %I',provisioner,provisioner);
end;
$upgrade$;
revoke create on schema public from ff_owner_analytics;

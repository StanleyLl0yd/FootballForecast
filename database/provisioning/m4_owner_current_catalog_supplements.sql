-- Apply atomically after reviewed 0025 and the current catalog RPC upgrade.
do $preflight$
begin
  if (select count(*) from pg_roles where rolname in
      ('ff_owner_analytics','ff_owner_analytics_definer')
      and not (rolcanlogin or rolbypassrls or rolsuper or rolcreaterole
        or rolcreatedb or rolreplication or rolinherit))<>2
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or has_function_privilege('ff_owner_analytics',
       'ff_private.ff_current_rpl_catalog_supplement_projection(jsonb,date)','EXECUTE')
     or not exists(select 1 from pg_class where
       oid='ff_private.ff_current_rpl_catalog_supplements'::regclass
       and relrowsecurity and relforcerowsecurity)
     or not exists(select 1 from pg_proc where
       oid='ff_private.ff_current_rpl_catalog_supplement_projection(jsonb,date)'::regprocedure
       and not prosecdef and provolatile='s' and proconfig=array['search_path=""'])
     or not exists(select 1 from pg_proc where
       oid='ff_private.ff_owner_current_catalog()'::regprocedure
       and pg_get_userbyid(proowner)='ff_owner_analytics_definer'
       and prosecdef and provolatile='s' and proconfig=array['search_path=""']
       and prosrc=$previous_catalog$
select pg_catalog.jsonb_build_object(
  'season',season,'observed_at',observed_at,'committed_at',committed_at,
  'agreed_finished',agreed_finished,'agreed_scheduled',agreed_scheduled,
  'excluded',excluded,'facts',facts)
from ff_private.ff_current_rpl_catalog_observations
where season='2026/27' and not (publication_allowed or holdout_2025_26_read)
order by observed_at desc,committed_at desc,github_run_id desc,github_run_attempt desc
limit 1;
$previous_catalog$)
  then raise exception 'Reviewed catalog supplement prerequisites not satisfied'; end if;
end;
$preflight$;

grant select (season,round_number,home,away,window_start,window_end,home_goals,away_goals,
  reviewed_on,source_a,source_b,publication_allowed,holdout_2025_26_read)
  on ff_private.ff_current_rpl_catalog_supplements to ff_owner_analytics_definer;
create policy ff_owner_analytics_select on ff_private.ff_current_rpl_catalog_supplements
  for select to ff_owner_analytics_definer using
    (season='2026/27' and not (publication_allowed or holdout_2025_26_read));
grant execute on function ff_private.ff_current_rpl_catalog_supplement_projection(jsonb,date)
  to ff_owner_analytics_definer;

grant create on schema ff_private to ff_owner_analytics_definer;
do $upgrade$
declare provisioner text:=current_user;
begin
  execute format('grant ff_owner_analytics_definer to %I with admin false, inherit false, set true granted by %I',
    provisioner,provisioner);
  execute 'set local role ff_owner_analytics_definer';
  execute $ddl$
create or replace function ff_private.ff_owner_current_catalog()
returns jsonb language sql stable security definer set search_path='' as $catalog$
select pg_catalog.jsonb_build_object(
  'season',season,'observed_at',observed_at,'committed_at',committed_at,
  'agreed_finished',agreed_finished,'agreed_scheduled',agreed_scheduled,
  'excluded',excluded,'facts',facts,
  'supplements',ff_private.ff_current_rpl_catalog_supplement_projection(
    facts,(statement_timestamp() at time zone 'Europe/Moscow')::date))
from ff_private.ff_current_rpl_catalog_observations
where season='2026/27' and not (publication_allowed or holdout_2025_26_read)
order by observed_at desc,committed_at desc,github_run_id desc,github_run_attempt desc
limit 1;
$catalog$;
$ddl$;
  execute format('set local role %I',provisioner);
  execute format('revoke ff_owner_analytics_definer from %I granted by %I',provisioner,provisioner);
end;
$upgrade$;
revoke create on schema ff_private from ff_owner_analytics_definer;

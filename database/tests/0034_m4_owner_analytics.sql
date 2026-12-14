-- Run after all reviewed migrations, inside an isolated rollback transaction.
-- The provisioning SQL preceding this test creates NOLOGIN roles only.
do $test$
declare
  model uuid;
  artifact bytea;
  start_day date := greatest(date '2027-02-26',(clock_timestamp() at time zone 'Europe/Moscow')::date+1);
  actor text;
begin
  if exists(select 1 from pg_roles where rolname in ('ff_owner_analytics','ff_owner_analytics_definer')
      and (rolcanlogin or rolsuper or rolbypassrls or rolcreaterole or rolcreatedb or rolreplication))
  then raise exception 'unsafe analytics role'; end if;
  if exists(select 1 from pg_auth_members am join pg_roles r on r.oid=am.member
      where r.rolname in ('ff_owner_analytics','ff_owner_analytics_definer'))
  then raise exception 'unexpected analytics role membership'; end if;
  if current_user <> 'postgres' then raise exception 'CI test must restore administrative role'; end if;
  if pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','SET')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','USAGE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or has_schema_privilege('ff_owner_analytics','ff_private','CREATE')
     or exists(select 1 from pg_auth_members am
       join pg_roles target on target.oid=am.roleid
       join pg_roles member on member.oid=am.member
       where target.rolname in ('ff_owner_analytics','ff_owner_analytics_definer')
         and member.rolname='ff_analytics_ci_provisioner'
         and (am.set_option or am.inherit_option))
  then raise exception 'temporary provisioning privilege retained'; end if;
  if not exists(select 1 from pg_proc p join pg_roles r on r.oid=p.proowner
     where p.oid='ff_private.ff_owner_analytics_snapshot(integer,text)'::regprocedure
       and r.rolname='ff_owner_analytics_definer' and p.prosecdef)
     or not has_function_privilege('ff_owner_analytics','ff_private.ff_owner_analytics_snapshot(integer,text)','EXECUTE')
  then raise exception 'function ownership or reader grant invalid'; end if;
  foreach actor in array array['anon','authenticated','service_role'] loop
    if has_function_privilege(actor,'ff_private.ff_owner_analytics_snapshot(integer,text)','EXECUTE')
    then raise exception 'browser/service role may invoke analytics'; end if;
  end loop;
  if has_table_privilege('ff_owner_analytics','ff_private.ff_m4_window_forecasts','SELECT')
     or has_column_privilege('ff_owner_analytics','ff_private.ff_m4_window_forecasts','home_win','SELECT')
     or has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_candidate_models','model_bytes','SELECT')
     or has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_time_proofs','source_oidc_jwt','SELECT')
     or has_table_privilege('ff_owner_analytics_definer','ff_private.ff_m4_window_forecasts','INSERT')
  then raise exception 'analytics exceeds read scope'; end if;
  if start_day+4>=date '2027-07-01' then return; end if;
  select convert_to(jsonb_build_object('teams',jsonb_agg(jsonb_build_array(
    'synthetic-'||n,1,1,1,1,1,1) order by n))::text,'UTF8') into artifact
  from generate_series(0,25) n;
  insert into ff_private.ff_m4_candidate_models (
    model_version,training_scope,training_matches,distinct_clubs,source_manifest_sha256,
    eligible_rows_sha256,model_sha256,model_bytes,code_sha,github_run_id
  ) values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',1673,26,
    repeat('a',64),repeat('b',64),encode(sha256(artifact),'hex'),
    artifact,repeat('c',40),9924001)
  returning id into model;
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,
    home_provider_id,away_provider_id,home_win,draw,away_win,expected_home,expected_away
  ) values (18,'zenit','fakel',start_day,start_day+3,model,1,repeat('d',64),
    clock_timestamp(),repeat('c',40),9924002,1,'FORECAST','synthetic-home','synthetic-away',
    .5,.3,.2,1.2,.8);
end;
$test$;

set local role ff_owner_analytics;
do $reader$
declare
  snapshot jsonb;
  filtered jsonb;
begin
  select ff_private.ff_owner_analytics_snapshot(0,'') into snapshot;
  if snapshot is null or snapshot->>'version'<>'1'
     or jsonb_typeof(snapshot->'window_forecasts')<>'array'
     or jsonb_typeof(snapshot->'strict_metrics')<>'array'
  then raise exception 'analytics snapshot shape invalid'; end if;
  if (clock_timestamp() at time zone 'Europe/Moscow')::date+5<date '2027-07-01' then
    if jsonb_array_length(snapshot->'window_forecasts')<>1
       or (snapshot->'window_forecasts'->0->>'home_win')::double precision<>.5
       or snapshot->'window_forecasts'->0->>'lifecycle_status'<>'WINDOW_ONLY'
       or jsonb_array_length(snapshot->'window_forecasts'->0->'derived_top_scorelines')<>3
    then raise exception 'analytics original prediction unavailable'; end if;
    select ff_private.ff_owner_analytics_snapshot(18,'zenit') into filtered;
    if jsonb_array_length(filtered->'window_forecasts')<>1
    then raise exception 'Zenit filter failed'; end if;
    select ff_private.ff_owner_analytics_snapshot(19,'') into filtered;
    if jsonb_array_length(filtered->'window_forecasts')<>0
    then raise exception 'round filter failed'; end if;
  end if;
  if ff_private.ff_owner_analytics_snapshot(99,'') is not null then
    raise exception 'invalid scope accepted';
  end if;
  begin
    perform home_win from ff_private.ff_m4_window_forecasts;
    raise exception 'direct reader access accepted';
  exception when insufficient_privilege then null;
  end;
end;
$reader$;
reset role;

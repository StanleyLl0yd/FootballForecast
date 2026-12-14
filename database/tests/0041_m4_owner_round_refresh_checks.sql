-- Disposable PG17 rollback-only, after owner/catalog fixtures and 0027.
do $access$
declare actor text;
begin
  foreach actor in array array['anon','authenticated','service_role','ff_owner_analytics'] loop
    if has_table_privilege(actor,'ff_private.ff_m4_round_refresh_checks',
        'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
      or has_any_column_privilege(actor,'ff_private.ff_m4_round_refresh_checks',
        'SELECT,INSERT,UPDATE,REFERENCES')
      or (actor<>'ff_owner_analytics' and has_function_privilege(actor,
        'ff_private.ff_owner_round_refreshes(integer,text)','EXECUTE'))
    then raise exception 'Round refresh direct access accepted'; end if;
  end loop;
  if has_table_privilege('ff_owner_analytics_definer','ff_private.ff_m4_round_refresh_checks',
       'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
     or has_any_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_round_refresh_checks',
       'INSERT,UPDATE,REFERENCES')
     or has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_round_refresh_checks',
       'source_sha256','SELECT')
     or has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_round_refresh_checks',
       'github_run_id','SELECT')
     or not has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_round_refresh_checks',
       'checked_at','SELECT')
     or not has_function_privilege('ff_owner_analytics','ff_private.ff_owner_round_refreshes(integer,text)','EXECUTE')
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics','SET')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','SET')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics','USAGE')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','USAGE')
     or not exists(select 1 from pg_proc where
       oid='ff_private.ff_owner_round_refreshes(integer,text)'::regprocedure
       and pg_get_userbyid(proowner)='ff_owner_analytics_definer'
       and prosecdef and provolatile='s' and proconfig=array['search_path=""'])
  then raise exception 'Round refresh definer access invalid'; end if;
end;
$access$;

set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $empty$
begin
  if public.ff_owner_analytics_rpc(0,'')->'round_refreshes' is distinct from '[]'::jsonb
  then raise exception 'Empty check history fabricated'; end if;
  begin
    perform ff_private.ff_owner_round_refreshes(0,'');
    raise exception 'Direct check history function accepted';
  exception when insufficient_privilege then null;
  end;
end;
$empty$;
reset role;

-- Use the already-created synthetic original, not real forecasts.
insert into ff_private.ff_m4_round_refresh_checks (
  original_id,fixture_key,round_number,displayed_day,model_sha256,status,
  source_sha256,observed_at,code_sha,github_run_id,github_run_attempt)
select f.id,f.fixture_key,f.round_number,f.window_start,m.model_sha256,
  'UNCHANGED_FORECAST',repeat('d',64),clock_timestamp(),repeat('c',40),9927005,1
from ff_private.ff_m4_window_forecasts f
join ff_private.ff_m4_candidate_models m on m.id=f.model_id
where f.season='2026/27' and f.revision=1 and f.entry_kind='FORECAST'
  and f.github_run_id=9924002;

set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $scope$
declare s jsonb;
begin
  s:=public.ff_owner_analytics_rpc(18,'zenit');
  if (clock_timestamp() at time zone 'Europe/Moscow')::date+5<date '2027-07-01' then
    if jsonb_array_length(s->'round_refreshes')<>1
       or s->'round_refreshes'->0->>'status'<>'UNCHANGED_FORECAST'
       or s->'round_refreshes'->0->>'fixture_key'<>s->'window_forecasts'->0->>'fixture_key'
       or s->'round_refreshes'->0->'corroborated_schedule' is distinct from 'false'::jsonb
       or (select count(*) from jsonb_object_keys(s->'round_refreshes'->0))<>7
    then raise exception 'Round refresh projection mismatch'; end if;
  end if;
  if public.ff_owner_analytics_rpc(19,'')->'round_refreshes' is distinct from '[]'::jsonb
     or public.ff_owner_analytics_rpc(0,'cska')->'round_refreshes' is distinct from '[]'::jsonb
     or public.ff_owner_analytics_rpc(99,'') is not null
  then raise exception 'Round refresh scope mismatch'; end if;
  perform set_config('request.jwt.claims',
    '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000102","session_id":"00000000-0000-4000-8000-000000000202"}',true);
  begin
    perform public.ff_owner_analytics_rpc(0,'');
    raise exception 'Non-owner check history accepted';
  exception when insufficient_privilege then null;
  end;
end;
$scope$;
reset role;

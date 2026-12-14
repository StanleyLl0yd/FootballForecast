-- Managed-provisioner PG17 and rollback-only synthetic D3a coverage.
do $access$
declare actor text;
begin
  foreach actor in array array['anon','authenticated','service_role','ff_owner_analytics'] loop
    if has_table_privilege(actor,'ff_private.ff_m4_rpl_rest_context',
        'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
      or has_any_column_privilege(actor,'ff_private.ff_m4_rpl_rest_context',
        'SELECT,INSERT,UPDATE,REFERENCES')
      or (actor<>'ff_owner_analytics' and has_function_privilege(actor,
        'ff_private.ff_owner_rpl_rest_coverage(integer,text)','EXECUTE'))
    then raise exception 'Direct calendar context access accepted'; end if;
  end loop;
  if has_table_privilege('ff_owner_analytics_definer','ff_private.ff_m4_rpl_rest_context',
      'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
    or has_any_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_rpl_rest_context',
      'INSERT,UPDATE,REFERENCES')
    or has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_rpl_rest_context','input_sha256','SELECT')
    or has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_rpl_rest_context','catalog_id','SELECT')
    or not has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_rpl_rest_context','home_previous_day','SELECT')
    or has_schema_privilege('ff_owner_analytics','public','CREATE')
    or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
    or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics','SET')
    or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','SET')
    or not exists(select 1 from pg_proc where
      oid='ff_private.ff_owner_rpl_rest_coverage(integer,text)'::regprocedure
      and pg_get_userbyid(proowner)='ff_owner_analytics_definer'
      and prosecdef and provolatile='s' and proconfig=array['search_path=""'])
  then raise exception 'Calendar context definer access invalid'; end if;
end;
$access$;

set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $missing$
declare s jsonb;
begin
  s:=public.ff_owner_analytics_rpc(18,'zenit');
  if jsonb_array_length(s->'rpl_rest_coverage')<>3
     or exists(select 1 from jsonb_array_elements(s->'rpl_rest_coverage') m
       where (m->>'captured')::integer<>0 or (m->>'neither_known')::integer<>0
          or (m->>'rechecks')::integer<>(m->>'not_captured')::integer)
  then raise exception 'Absent capture fabricated as unknown'; end if;
  begin
    perform ff_private.ff_owner_rpl_rest_coverage(0,'');
    raise exception 'Direct calendar context helper accepted';
  exception when insufficient_privilege then null;
  end;
end;
$missing$;
reset role;

-- Reuse the exact current primary snapshot and original recheck from 0042.
insert into ff_private.ff_m4_rpl_rest_context (
  refresh_id,catalog_id,source_cut_at,input_sha256,window_start,window_end)
select c.refresh_id,c.catalog_id,clock_timestamp(),repeat('f',64),f.window_start,f.window_end
from ff_private.ff_m4_current_form_forecasts c
join ff_private.ff_m4_window_forecasts f on f.id=c.original_id
where f.github_run_id=9924002;

set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $scope$
declare s jsonb;
begin
  s:=public.ff_owner_analytics_rpc(18,'zenit');
  if jsonb_array_length(s->'current_form_forecasts')>0 then
    if jsonb_array_length(s->'rpl_rest_coverage')<>3
       or exists(select 1 from jsonb_array_elements(s->'rpl_rest_coverage') m
         where (m->>'rechecks')::integer<>1 or (m->>'distinct_fixtures')::integer<>1
           or (m->>'captured')::integer<>1 or (m->>'neither_known')::integer<>1
           or (m->>'not_captured')::integer<>0 or (m->>'both_known')::integer<>0
           or m->'publication_allowed' is distinct from 'false'::jsonb
           or (select count(*) from jsonb_object_keys(m))<>11)
    then raise exception 'Calendar context coverage mismatch'; end if;
  end if;
  if exists(select 1 from jsonb_array_elements(public.ff_owner_analytics_rpc(19,'')->'rpl_rest_coverage') m
      where (m->>'rechecks')::integer<>0)
     or exists(select 1 from jsonb_array_elements(public.ff_owner_analytics_rpc(0,'cska')->'rpl_rest_coverage') m
      where (m->>'rechecks')::integer<>0)
     or public.ff_owner_analytics_rpc(99,'') is not null
  then raise exception 'Calendar context scope mismatch'; end if;
  perform set_config('request.jwt.claims',
    '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000102","session_id":"00000000-0000-4000-8000-000000000202"}',true);
  begin
    perform public.ff_owner_analytics_rpc(0,'');
    raise exception 'Non-owner calendar context accepted';
  exception when insufficient_privilege then null;
  end;
end;
$scope$;
reset role;

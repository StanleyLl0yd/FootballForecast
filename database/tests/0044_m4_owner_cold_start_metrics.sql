-- Managed-provisioner PG17 and rollback-only existing cold-start fixture.
do $access$
declare actor text; relation text;
begin
  foreach relation in array array['ff_private.ff_m4_cold_start_forecasts',
    'ff_private.ff_m4_cold_start_result_revisions','ff_private.ff_m4_window_result_revisions'] loop
    foreach actor in array array['anon','authenticated','service_role','ff_owner_analytics'] loop
      if has_table_privilege(actor,relation,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
        or has_any_column_privilege(actor,relation,'SELECT,INSERT,UPDATE,REFERENCES')
        or (actor<>'ff_owner_analytics' and has_function_privilege(actor,
          'ff_private.ff_owner_cold_start_metrics(integer,text)','EXECUTE'))
      then raise exception 'Direct cold-start metrics access accepted'; end if;
    end loop;
    if has_table_privilege('ff_owner_analytics_definer',relation,
      'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
      or has_any_column_privilege('ff_owner_analytics_definer',relation,'INSERT,UPDATE,REFERENCES')
    then raise exception 'Cold-start metrics definer exceeds column access'; end if;
  end loop;
  if has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_cold_start_forecasts',
       'home_model_key','SELECT')
     or has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_cold_start_result_revisions',
       'matchtv_sha256','SELECT')
     or not has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_cold_start_forecasts',
       'league_home_win','SELECT')
     or not has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_window_result_revisions',
       'source_match_id','SELECT')
     or not has_function_privilege('ff_owner_analytics',
       'ff_private.ff_owner_cold_start_metrics(integer,text)','EXECUTE')
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics','SET')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','SET')
     or not exists(select 1 from pg_proc where
       oid='ff_private.ff_owner_cold_start_metrics(integer,text)'::regprocedure
       and pg_get_userbyid(proowner)='ff_owner_analytics_definer'
       and prosecdef and provolatile='s' and proconfig=array['search_path=""'])
  then raise exception 'Cold-start metrics helper privilege invalid'; end if;
end;
$access$;

set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $scope$
declare s jsonb; m jsonb;
begin
  s:=public.ff_owner_analytics_rpc(18,'rodina');
  m:=s->'cold_start_metrics';
  if jsonb_typeof(m) is distinct from 'object' or m->>'scope'<>'ALL_COLD_START'
     or (m->>'captured')::integer<>jsonb_array_length(s->'cold_start_forecasts')
     or (m->>'scored')::integer<>0 or m->'cold_ll' is distinct from 'null'::jsonb
     or (m->>'potential_targets')::integer<>(m->>'captured')::integer+(m->>'not_captured')::integer
     or (m->>'pending')::integer<>(m->>'captured')::integer
     or (select count(*) from jsonb_object_keys(m))<>28
     or m->'publication_allowed' is distinct from 'false'::jsonb
  then raise exception 'Cold-start metrics pending contract mismatch'; end if;
  if jsonb_array_length(s->'cold_start_forecasts')>0 and
    ((m->>'potential_targets')::integer<>1 or (m->>'captured')::integer<>1
      or s->'window_forecasts'->0->>'entry_kind'<>'ABSTAIN')
  then raise exception 'Original cold-start denominator changed'; end if;
  m:=public.ff_owner_analytics_rpc(18,'zenit')->'cold_start_metrics';
  if (m->>'potential_targets')::integer<>0 or (m->>'captured')::integer<>0
     or m->'capture_fraction' is distinct from 'null'::jsonb
     or m->'uniform_ll' is distinct from 'null'::jsonb
     or public.ff_owner_analytics_rpc(99,'') is not null
  then raise exception 'Cold-start metrics empty scope mismatch'; end if;
  begin
    perform ff_private.ff_owner_cold_start_metrics(0,'');
    raise exception 'Direct cold-start metrics helper accepted';
  exception when insufficient_privilege then null;
  end;
  perform set_config('request.jwt.claims',
    '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000102","session_id":"00000000-0000-4000-8000-000000000202"}',true);
  begin
    perform public.ff_owner_analytics_rpc(0,'');
    raise exception 'Non-owner cold-start metrics accepted';
  exception when insufficient_privilege then null;
  end;
end;
$scope$;
reset role;

-- Disposable managed-provisioner PG17 test, existing rollback transaction.
do $access$
declare actor text; routine text;
begin
  foreach actor in array array['anon','authenticated','service_role','ff_owner_analytics'] loop
    if has_table_privilege(actor,'ff_private.ff_m4_current_form_forecasts',
        'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
      or has_any_column_privilege(actor,'ff_private.ff_m4_current_form_forecasts',
        'SELECT,INSERT,UPDATE,REFERENCES')
    then raise exception 'Direct form history access accepted'; end if;
    foreach routine in array array['ff_private.ff_owner_current_form_forecasts(integer,text)',
                                    'ff_private.ff_owner_current_form_metrics(integer,text)'] loop
      if actor<>'ff_owner_analytics' and has_function_privilege(actor,routine,'EXECUTE')
      then raise exception 'Form helper exposed'; end if;
    end loop;
  end loop;
  if has_table_privilege('ff_owner_analytics_definer','ff_private.ff_m4_current_form_forecasts',
        'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
     or has_any_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_current_form_forecasts',
        'INSERT,UPDATE,REFERENCES')
     or has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_current_form_forecasts',
        'input_sha256','SELECT')
     or not has_column_privilege('ff_owner_analytics_definer','ff_private.ff_m4_current_form_forecasts',
        'home_win','SELECT')
     or has_schema_privilege('ff_owner_analytics','public','CREATE')
     or has_schema_privilege('ff_owner_analytics_definer','ff_private','CREATE')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics','SET')
     or pg_has_role('ff_analytics_ci_provisioner','ff_owner_analytics_definer','SET')
  then raise exception 'Form definer access invalid'; end if;
end;
$access$;

set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $empty$
declare s jsonb;
begin
  s:=public.ff_owner_analytics_rpc(18,'zenit');
  if s->'current_form_forecasts' is distinct from '[]'::jsonb
     or exists(select 1 from jsonb_array_elements(s->'current_form_metrics') m
       where (m->>'captured')::integer<>0 or (m->>'scored')::integer<>0
          or m->'challenger_ll' is distinct from 'null'::jsonb)
  then raise exception 'Empty form history invented'; end if;
  begin
    perform ff_private.ff_owner_current_form_forecasts(0,'');
    raise exception 'Direct form helper accepted';
  exception when insufficient_privilege then null;
  end;
end;
$empty$;
reset role;

do $seed$
declare f record; catalog uuid; today date:=(clock_timestamp() at time zone 'Europe/Moscow')::date;
begin
  select w.id,w.fixture_key,w.window_start,w.window_end,m.model_sha256,r.id refresh_id into f
  from ff_private.ff_m4_window_forecasts w
  join ff_private.ff_m4_candidate_models m on m.id=w.model_id
  join ff_private.ff_m4_round_refresh_checks r on r.original_id=w.id
  where w.github_run_id=9924002 and w.revision=1;
  if not found or today<date '2026-07-01' then return; end if;
  insert into ff_private.ff_current_rpl_catalog_observations
    (observed_at,rsssf_sha256,matchtv_sha256,code_sha,github_run_id,github_run_attempt,
     rsssf_unique_candidates,matchtv_unique_candidates,agreed_finished,agreed_scheduled,excluded,facts)
    values(clock_timestamp(),repeat('a',64),repeat('b',64),repeat('c',40),
      9927043,1,2,2,1,1,238,jsonb_build_array(
        jsonb_build_object('round_number',17,'home','rubin','away','akron',
          'window_start',today::text,'window_end',today::text,'home_goals',1,'away_goals',0),
        jsonb_build_object('round_number',18,'home','zenit','away','fakel',
          'window_start',f.window_start::text,'window_end',f.window_end::text,
          'home_goals',null,'away_goals',null))) returning id into catalog;
  insert into ff_private.ff_m4_current_form_forecasts (
    original_id,refresh_id,catalog_id,fixture_key,revision,model_sha256,source_cut_at,
    input_sha256,home_win,draw,away_win,expected_home,expected_away)
  values(f.id,f.refresh_id,catalog,f.fixture_key,1,f.model_sha256,clock_timestamp(),
    repeat('e',64),.6,.25,.15,1.4,.7);
end;
$seed$;
set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $scope$
declare s jsonb;
begin
  s:=public.ff_owner_analytics_rpc(18,'zenit');
  if jsonb_array_length(s->'window_forecasts')>0
     and (clock_timestamp() at time zone 'Europe/Moscow')::date>=date '2026-07-01' then
    if jsonb_array_length(s->'current_form_forecasts')<>1
       or s->'current_form_forecasts'->0->>'home_win'<>'0.6'
       or s->'window_forecasts'->0->>'home_win'<>'0.5'
       or (select count(*) from jsonb_object_keys(s->'current_form_forecasts'->0))<>9
       or jsonb_array_length(s->'current_form_metrics')<>3
       or exists(select 1 from jsonb_array_elements(s->'current_form_metrics') m
         where (m->>'captured')::integer<>case when m->>'stage'='LATEST_VS_FIRST' then 0 else 1 end
           or (m->>'scored')::integer<>0
           or m->'challenger_ll' is distinct from 'null'::jsonb)
    then raise exception 'Form projection changed baseline or lost evidence'; end if;
  end if;
  if public.ff_owner_analytics_rpc(19,'')->'current_form_forecasts' is distinct from '[]'::jsonb
     or public.ff_owner_analytics_rpc(0,'cska')->'current_form_forecasts' is distinct from '[]'::jsonb
  then raise exception 'Form history scope mismatch'; end if;
  perform set_config('request.jwt.claims',
    '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000102","session_id":"00000000-0000-4000-8000-000000000202"}',true);
  begin
    perform public.ff_owner_analytics_rpc(0,'');
    raise exception 'Non-owner form history accepted';
  exception when insufficient_privilege then null;
  end;
end;
$scope$;
reset role;

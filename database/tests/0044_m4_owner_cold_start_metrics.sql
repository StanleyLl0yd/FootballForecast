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

-- Disposable fixture only: evaluate the real owner RPC, then restore the pending
-- fixture for the existing web-contract test. No production clock is modified.
\if :{?m4_disposable_ci}
\if :m4_disposable_ci
savepoint cold_metrics_scoring;
do $fixture$
declare c record; kickoff timestamptz; observed timestamptz;
begin
  select id,fixture_key,window_start,committed_at into c
  from ff_private.ff_m4_cold_start_forecasts where github_run_id=9927042;
  if not found then return; end if;
  if (select count(*) from ff_private.ff_m4_cold_start_forecasts)<>1
     or exists(select 1 from ff_private.ff_m4_cold_start_result_revisions)
     or not exists(select 1 from ff_private.ff_m4_window_forecasts
       where github_run_id=9927041 and home_club_key='rodina' and away_club_key='rubin')
  then raise exception 'Expected isolated synthetic cold-start fixture'; end if;
  kickoff:=(c.window_start::timestamp+interval '18 hours') at time zone 'Europe/Moscow';
  observed:=kickoff+interval '3 hours';
  -- A future committed result must not become visible to the owner RPC.
  -- Clock guard is independently tested in m4-cold-start-pg17-roundtrip.py.
  alter table ff_private.ff_m4_cold_start_result_revisions
    disable trigger ff_m4_cold_start_result_clock;
  insert into ff_private.ff_m4_cold_start_result_revisions (
    cold_start_id,fixture_key,revision,result_day,state,reason,source_match_id,
    reported_kickoff_at,home_goals,away_goals,matchtv_sha256,openfoot_sha256,
    matchtv_observed_at,openfoot_observed_at,code_sha,github_run_id,github_run_attempt,committed_at)
  values(c.id,c.fixture_key,1,c.window_start,'AGREED','PROVIDER_AGREEMENT',
    'synthetic-owner-cold-result',kickoff,2,1,repeat('a',64),repeat('b',64),
    observed,observed,repeat('c',40),9927044,1,observed);
  alter table ff_private.ff_m4_cold_start_result_revisions
    enable trigger ff_m4_cold_start_result_clock;
end;
$fixture$;
set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $future$
declare m jsonb;
begin
  m:=public.ff_owner_analytics_rpc(18,'rodina')->'cold_start_metrics';
  if (m->>'scored')::int<>0 or m->'cold_ll' is distinct from 'null'::jsonb
     or (m->>'pending')::int<>(m->>'captured')::int
  then raise exception 'Future cold-start result visible'; end if;
end;
$future$;
reset role;
rollback to savepoint cold_metrics_scoring;

-- Arithmetic-only logical result fixture: the hypothetical spring observation
-- is projected into the current disposable transaction's visibility horizon.
-- This deliberately simulates a scored ledger row, not real clock admission.
-- Never use this fixture for chronological or production acceptance.
do $scored_seed$
declare c record; kickoff timestamptz; observed timestamptz;
begin
  select id,fixture_key,window_start into c
  from ff_private.ff_m4_cold_start_forecasts where github_run_id=9927042;
  if not found then return; end if;
  if (select count(*) from ff_private.ff_m4_cold_start_forecasts)<>1
     or exists(select 1 from ff_private.ff_m4_cold_start_result_revisions)
     or not exists(select 1 from ff_private.ff_m4_window_forecasts
       where github_run_id=9927041 and home_club_key='rodina' and away_club_key='rubin')
  then raise exception 'Expected isolated synthetic cold-start fixture'; end if;
  kickoff:=(c.window_start::timestamp+interval '18 hours') at time zone 'Europe/Moscow';
  observed:=kickoff+interval '3 hours';
  alter table ff_private.ff_m4_cold_start_result_revisions
    disable trigger ff_m4_cold_start_result_clock;
  insert into ff_private.ff_m4_cold_start_result_revisions (
    cold_start_id,fixture_key,revision,result_day,state,reason,source_match_id,
    reported_kickoff_at,home_goals,away_goals,matchtv_sha256,openfoot_sha256,
    matchtv_observed_at,openfoot_observed_at,code_sha,github_run_id,github_run_attempt,committed_at)
  values(c.id,c.fixture_key,1,c.window_start,'AGREED','PROVIDER_AGREEMENT',
    'synthetic-owner-cold-result',kickoff,2,1,repeat('a',64),repeat('b',64),
    observed,observed,repeat('c',40),9927044,1,clock_timestamp());
  alter table ff_private.ff_m4_cold_start_result_revisions
    enable trigger ff_m4_cold_start_result_clock;
end;
$scored_seed$;
set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $scored$
declare s jsonb; m jsonb;
begin
  s:=public.ff_owner_analytics_rpc(18,'rodina');
  m:=s->'cold_start_metrics';
  if (m->>'captured')::int=0 then return; end if;
  if (m->>'potential_targets')::int<>1 or (m->>'captured')::int<>1
     or (m->>'scored')::int<>1 or (m->>'pending')::int<>0
     or (m->>'not_scored')::int<>0 or (m->>'corrected')::int<>0
     or s->'window_forecasts'->0->>'entry_kind'<>'ABSTAIN'
     or not coalesce(abs((m->>'cold_ll')::float8-ln(2.0::float8))<1e-12,false)
     or not coalesce(abs((m->>'league_ll')::float8+ln(.4::float8))<1e-12,false)
     or not coalesce(abs((m->>'uniform_ll')::float8-ln(3.0::float8))<1e-12,false)
     or not coalesce(abs((m->>'cold_brier')::float8-.38)<1e-12,false)
     or not coalesce(abs((m->>'league_brier')::float8-.54)<1e-12,false)
     or not coalesce(abs((m->>'uniform_brier')::float8-2.0/3)<1e-12,false)
     or not coalesce(abs((m->>'cold_rps')::float8-.29)<1e-12,false)
     or not coalesce(abs((m->>'league_rps')::float8-.45)<1e-12,false)
     or not coalesce(abs((m->>'uniform_rps')::float8-5.0/9)<1e-12,false)
     or not coalesce(abs((m->>'league_ll_gain')::float8-ln(1.25::float8))<1e-12,false)
     or m->'league_gain_approx_halfwidth' is distinct from 'null'::jsonb
     or m->'uniform_gain_approx_halfwidth' is distinct from 'null'::jsonb
     or m->'publication_allowed' is distinct from 'false'::jsonb
     or m->'actual_kickoff_attested' is distinct from 'false'::jsonb
     or m->'played_final_attested' is distinct from 'false'::jsonb
  then raise exception 'Cold-start scored owner RPC contract mismatch'; end if;
  if (public.ff_owner_analytics_rpc(18,'zenit')->'cold_start_metrics'->>'scored')::int<>0
     or (public.ff_owner_analytics_rpc(19,'')->'cold_start_metrics'->>'scored')::int<>0
  then raise exception 'Cold-start score leaked across scope'; end if;
end;
$scored$;
reset role;
do $correction$
declare s record;
begin
  select * into s from ff_private.ff_m4_cold_start_result_revisions
    where github_run_id=9927044 and revision=1;
  if not found then return; end if;
  alter table ff_private.ff_m4_cold_start_result_revisions
    disable trigger ff_m4_cold_start_result_clock;
  insert into ff_private.ff_m4_cold_start_result_revisions (
    cold_start_id,fixture_key,revision,previous_id,result_day,state,reason,
    matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
    code_sha,github_run_id,github_run_attempt,committed_at)
  values(s.cold_start_id,s.fixture_key,2,s.id,s.result_day,'ADVERSE','EXPLICIT_ADVERSE',
    repeat('d',64),repeat('e',64),s.matchtv_observed_at+interval '1 hour',
    s.openfoot_observed_at+interval '1 hour',repeat('c',40),9927044,1,clock_timestamp());
  alter table ff_private.ff_m4_cold_start_result_revisions
    enable trigger ff_m4_cold_start_result_clock;
end;
$correction$;
set local role authenticated;
set local request.jwt.claims = '{"role":"authenticated","sub":"00000000-0000-4000-8000-000000000101","session_id":"00000000-0000-4000-8000-000000000201"}';
do $corrected$
declare m jsonb;
begin
  m:=public.ff_owner_analytics_rpc(18,'rodina')->'cold_start_metrics';
  if (m->>'captured')::int=0 then return; end if;
  if (m->>'scored')::int<>0 or (m->>'not_scored')::int<>1
     or (m->>'corrected')::int<>1 or (m->>'adverse')::int<>1
     or (m->>'pending')::int<>0 or m->'cold_ll' is distinct from 'null'::jsonb
     or m->'league_ll_gain' is distinct from 'null'::jsonb
  then raise exception 'Adverse cold-start correction not excluded'; end if;
end;
$corrected$;
reset role;
rollback to savepoint cold_metrics_scoring;
release savepoint cold_metrics_scoring;
\else
do $$begin raise exception 'Disposable CI marker required'; end$$;
\endif
\else
do $$begin raise exception 'Disposable CI marker required'; end$$;
\endif

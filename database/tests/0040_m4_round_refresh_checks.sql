-- Disposable PG17 rollback-only baseline recheck contract.
begin;
do $test$
declare
  model uuid;
  digest text := encode(sha256(convert_to('synthetic-refresh-model','UTF8')),'hex');
  original uuid;
  schedule uuid;
  first uuid;
  pair text;
  day date := greatest(date '2027-02-26',(clock_timestamp() at time zone 'Europe/Moscow')::date+1);
  kickoff timestamptz;
  role_name text;
  privilege_name text;
begin
  if not exists(select 1 from pg_class where oid='ff_private.ff_m4_round_refresh_checks'::regclass
                and relrowsecurity and relforcerowsecurity)
  then raise exception 'refresh RLS missing'; end if;
  foreach role_name in array array['anon','authenticated','service_role'] loop
    foreach privilege_name in array array['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'] loop
      if has_table_privilege(role_name,'ff_private.ff_m4_round_refresh_checks',privilege_name)
      then raise exception 'refresh client privilege'; end if;
    end loop;
  end loop;
  if day+4>=date '2027-07-01' then return; end if;
  kickoff := (day::timestamp+interval '18 hours') at time zone 'Europe/Moscow';
  insert into ff_private.ff_m4_candidate_models (
    model_version,training_scope,training_matches,distinct_clubs,source_manifest_sha256,
    eligible_rows_sha256,model_sha256,model_bytes,code_sha,github_run_id)
  values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',
    1673,26,repeat('a',64),repeat('b',64),digest,
    convert_to('synthetic-refresh-model','UTF8'),repeat('c',40),9927001)
  returning id into model;
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,
    home_provider_id,away_provider_id,home_win,draw,away_win,expected_home,expected_away)
  values (18,'zenit','akron',day,day+3,model,1,repeat('d',64),clock_timestamp(),
    repeat('c',40),9927002,1,'FORECAST','synthetic-home','synthetic-away',.5,.3,.2,1.2,.8)
  returning id,fixture_key into original,pair;
  begin
    insert into ff_private.ff_m4_round_refresh_checks (
      original_id,fixture_key,round_number,displayed_day,model_sha256,status,
      source_sha256,observed_at,code_sha,github_run_id,github_run_attempt)
    values (original,pair,18,day,digest,'UNCHANGED_FORECAST',repeat('d',64),
      clock_timestamp()-interval '3 hours',repeat('c',40),9927003,1);
    raise exception 'stale accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 refresh requires fresh original baseline' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_round_refresh_checks (
      original_id,fixture_key,round_number,displayed_day,model_sha256,status,
      source_sha256,observed_at,code_sha,github_run_id,github_run_attempt)
    values (original,pair,18,day+4,digest,'UNCHANGED_FORECAST',repeat('d',64),
      clock_timestamp(),repeat('c',40),9927003,1);
    raise exception 'window mismatch accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 refresh original window mismatch' then raise; end if;
  end;
  insert into ff_private.ff_m4_window_schedule_revisions (
    window_forecast_id,fixture_key,revision,round_number,scheduled_kickoff_at,source_match_id,
    matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
    code_sha,github_run_id,github_run_attempt)
  values (original,pair,1,18,kickoff,'synthetic-refresh-match',repeat('d',64),repeat('e',64),
    statement_timestamp(),statement_timestamp(),repeat('c',40),9927004,1)
  returning id into schedule;
  begin
    insert into ff_private.ff_m4_round_refresh_checks (
      original_id,fixture_key,round_number,schedule_id,displayed_day,candidate_kickoff_at,
      model_sha256,status,source_sha256,observed_at,code_sha,github_run_id,github_run_attempt)
    values (original,pair,18,schedule,day,kickoff+interval '5 minutes',digest,'UNCHANGED_FORECAST',
      repeat('d',64),clock_timestamp(),repeat('c',40),9927003,1);
    raise exception 'clock mismatch accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 refresh latest schedule mismatch' then raise; end if;
  end;
  insert into ff_private.ff_m4_round_refresh_checks (
    original_id,fixture_key,round_number,schedule_id,displayed_day,candidate_kickoff_at,
    model_sha256,status,source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,
    checked_at,check_day)
  values (original,pair,18,schedule,day,kickoff,digest,'UNCHANGED_FORECAST',repeat('d',64),
    clock_timestamp(),repeat('c',40),9927003,1,'2000-01-01',date '2000-01-01')
  returning id into first;
  if not exists(select 1 from ff_private.ff_m4_round_refresh_checks
      where id=first and checked_at>='2026-07-01'::timestamptz
        and check_day=(checked_at at time zone 'Europe/Moscow')::date)
  then raise exception 'server clock not enforced'; end if;
  insert into ff_private.ff_m4_round_refresh_checks (
    original_id,fixture_key,round_number,schedule_id,displayed_day,candidate_kickoff_at,
    model_sha256,status,source_sha256,observed_at,code_sha,github_run_id,github_run_attempt)
  values (original,pair,18,schedule,day,kickoff,digest,'UNCHANGED_FORECAST',repeat('d',64),
    clock_timestamp(),repeat('c',40),9927003,2)
  on conflict(original_id,check_day) do nothing;
  if (select count(*) from ff_private.ff_m4_round_refresh_checks where original_id=original)<>1
     or not exists(select 1 from ff_private.ff_m4_window_forecasts where id=original
                   and revision=1 and home_win=.5 and draw=.3 and away_win=.2)
  then raise exception 'replay or original mutation'; end if;
  begin
    update ff_private.ff_m4_round_refresh_checks set status=status where id=first;
    raise exception 'refresh update accepted';
  exception when raise_exception then
    if sqlerrm='refresh update accepted' then raise; end if;
  end;
  begin
    delete from ff_private.ff_m4_round_refresh_checks where id=first;
    raise exception 'refresh delete accepted';
  exception when raise_exception then
    if sqlerrm='refresh delete accepted' then raise; end if;
  end;
  begin
    truncate ff_private.ff_m4_round_refresh_checks;
    raise exception 'refresh truncate accepted';
  exception when raise_exception then
    if sqlerrm='refresh truncate accepted' then raise; end if;
  end;
end;
$test$;
rollback;

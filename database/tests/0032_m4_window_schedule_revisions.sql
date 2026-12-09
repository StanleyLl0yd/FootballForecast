-- Synthetic rollback-only PG17 exact schedule revision test.
begin;
do $schedule$
declare
  model uuid;
  anchor uuid;
  key text;
  first_id uuid;
  next_id uuid;
  start_day date := greatest(date '2027-02-26',(clock_timestamp() at time zone 'Europe/Moscow')::date+1);
  kickoff timestamptz;
  role_name text;
  privilege_name text;
begin
  if not exists (
    select 1 from pg_class c join pg_namespace n on n.oid=c.relnamespace
    where n.nspname='ff_private' and c.relname='ff_m4_window_schedule_revisions'
      and c.relrowsecurity and c.relforcerowsecurity
  ) then raise exception 'schedule RLS missing'; end if;
  foreach role_name in array array['anon','authenticated','service_role'] loop
    foreach privilege_name in array array['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'] loop
      if has_table_privilege(role_name,'ff_private.ff_m4_window_schedule_revisions',privilege_name)
      then raise exception 'schedule client privilege'; end if;
    end loop;
  end loop;
  if start_day+4>=date '2027-07-01' then return; end if;
  kickoff := (start_day::timestamp+interval '18 hours') at time zone 'Europe/Moscow';
  insert into ff_private.ff_m4_candidate_models (
    model_version,training_scope,training_matches,distinct_clubs,
    source_manifest_sha256,eligible_rows_sha256,model_sha256,model_bytes,code_sha,github_run_id
  ) values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',1673,26,
            repeat('a',64),repeat('b',64),encode(sha256(convert_to('synthetic-schedule-model','UTF8')),'hex'),
            convert_to('synthetic-schedule-model','UTF8'),repeat('c',40),9921001)
  returning id into model;
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,abstention_reason
  ) values (18,'zenit','akron',start_day,start_day+3,model,1,repeat('d',64),
            clock_timestamp(),repeat('c',40),9921002,1,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID')
  returning id,fixture_key into anchor,key;
  insert into ff_private.ff_m4_window_schedule_revisions (
    window_forecast_id,fixture_key,revision,round_number,scheduled_kickoff_at,source_match_id,
    matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
    code_sha,github_run_id,github_run_attempt,committed_at
  ) values (anchor,key,1,18,kickoff,'synthetic-match',repeat('a',64),repeat('b',64),
            clock_timestamp(),clock_timestamp(),repeat('c',40),9921003,1,'2000-01-01')
  returning id into first_id;
  if not exists(select 1 from ff_private.ff_m4_window_schedule_revisions where id=first_id
    and committed_at>='2026-07-01'::timestamptz and not actual_kickoff_attested
    and not publication_allowed) then raise exception 'schedule server clock invalid'; end if;
  begin
    insert into ff_private.ff_m4_window_schedule_revisions (
      window_forecast_id,fixture_key,revision,previous_id,round_number,scheduled_kickoff_at,source_match_id,
      matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,code_sha,github_run_id,github_run_attempt
    ) values (anchor,key,2,first_id,18,kickoff,'synthetic-match',repeat('a',64),repeat('b',64),
              clock_timestamp(),clock_timestamp(),repeat('c',40),9921004,1);
    raise exception 'duplicate schedule accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 schedule duplicate or invalid revision' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_window_schedule_revisions (
      window_forecast_id,fixture_key,revision,previous_id,round_number,scheduled_kickoff_at,source_match_id,
      matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,code_sha,github_run_id,github_run_attempt
    ) values (anchor,key,2,first_id,18,kickoff+interval '1 hour','different-match',repeat('a',64),repeat('b',64),
              clock_timestamp(),clock_timestamp(),repeat('c',40),9921004,1);
    raise exception 'changed identity accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 schedule duplicate or invalid revision' then raise; end if;
  end;
  insert into ff_private.ff_m4_window_schedule_revisions (
    window_forecast_id,fixture_key,revision,previous_id,round_number,scheduled_kickoff_at,source_match_id,
    matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,code_sha,github_run_id,github_run_attempt
  ) values (anchor,key,2,first_id,18,kickoff+interval '1 day','synthetic-match',repeat('a',64),repeat('b',64),
            clock_timestamp(),clock_timestamp(),repeat('c',40),9921005,1) returning id into next_id;
  if (select count(*) from ff_private.ff_m4_window_schedule_revisions where window_forecast_id=anchor)<>2
      or (select count(*) from ff_private.ff_m4_window_forecasts where id=anchor and kickoff_at is null)<>1
  then raise exception 'schedule history or original forecast lost'; end if;
  begin
    delete from ff_private.ff_m4_window_schedule_revisions where id=next_id;
    raise exception 'schedule deletion accepted';
  exception when raise_exception then
    if sqlerrm='schedule deletion accepted' then raise; end if;
  end;
end;
$schedule$;
rollback;

-- Real server-clock checks for date-only schedule revisions; rollback-only.
begin;
do $calendar$
declare
  model uuid;
  anchor uuid;
  key text;
  first_id uuid;
  exact_id uuid;
  start_day date := greatest(date '2027-02-26',(clock_timestamp() at time zone 'Europe/Moscow')::date+1);
  kickoff timestamptz;
begin
  if start_day+4>=date '2027-07-01' then return; end if;
  kickoff := ((start_day+1)::timestamp+interval '18 hours') at time zone 'Europe/Moscow';
  insert into ff_private.ff_m4_candidate_models (
    model_version,training_scope,training_matches,distinct_clubs,
    source_manifest_sha256,eligible_rows_sha256,model_sha256,model_bytes,code_sha,github_run_id
  ) values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',1673,26,
            repeat('a',64),repeat('b',64),encode(sha256(convert_to('synthetic-date-model','UTF8')),'hex'),
            convert_to('synthetic-date-model','UTF8'),repeat('c',40),9923001)
  returning id into model;
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,github_run_id,github_run_attempt,entry_kind,abstention_reason
  ) values (18,'zenit','akron',start_day,start_day+3,model,1,repeat('d',64),
            clock_timestamp(),repeat('c',40),9923002,1,'ABSTAIN','UNKNOWN_MODEL_CLUB_ID')
  returning id,fixture_key into anchor,key;
  insert into ff_private.ff_m4_window_schedule_revisions (
    window_forecast_id,fixture_key,revision,round_number,agreed_local_day,source_match_id,
    matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
    code_sha,github_run_id,github_run_attempt
  ) values (anchor,key,1,18,start_day+1,'synthetic-date-match',repeat('a',64),repeat('b',64),
            clock_timestamp(),clock_timestamp(),repeat('c',40),9923003,1)
  returning id into first_id;
  if not exists(select 1 from ff_private.ff_m4_window_schedule_revisions where id=first_id
    and agreed_local_day=start_day+1 and scheduled_kickoff_at is null and not actual_kickoff_attested)
  then raise exception 'date-only agreement invents kickoff'; end if;
  begin
    insert into ff_private.ff_m4_window_schedule_revisions (
      window_forecast_id,fixture_key,revision,previous_id,round_number,agreed_local_day,source_match_id,
      matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
      code_sha,github_run_id,github_run_attempt
    ) values (anchor,key,2,first_id,18,start_day+1,'synthetic-date-match',repeat('a',64),repeat('b',64),
              clock_timestamp(),clock_timestamp(),repeat('c',40),9923004,1);
    raise exception 'duplicate date accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 schedule duplicate or invalid revision' then raise; end if;
  end;
  begin
    insert into ff_private.ff_m4_window_schedule_revisions (
      window_forecast_id,fixture_key,revision,previous_id,round_number,agreed_local_day,source_match_id,
      matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
      code_sha,github_run_id,github_run_attempt
    ) values (anchor,key,2,first_id,18,(clock_timestamp() at time zone 'Europe/Moscow')::date,
              'synthetic-date-match',repeat('a',64),repeat('b',64),
              clock_timestamp(),clock_timestamp(),repeat('c',40),9923004,1);
    raise exception 'expired calendar day accepted';
  exception when raise_exception then
    if sqlerrm<>'M4 schedule requires fresh future agreement' then raise; end if;
  end;
  insert into ff_private.ff_m4_window_schedule_revisions (
    window_forecast_id,fixture_key,revision,previous_id,round_number,scheduled_kickoff_at,source_match_id,
    matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
    code_sha,github_run_id,github_run_attempt
  ) values (anchor,key,2,first_id,18,kickoff,'synthetic-date-match',repeat('a',64),repeat('b',64),
            clock_timestamp(),clock_timestamp(),repeat('c',40),9923005,1) returning id into exact_id;
  if not exists(select 1 from ff_private.ff_m4_window_schedule_revisions where id=exact_id
    and agreed_local_day=start_day+1 and scheduled_kickoff_at=kickoff)
  then raise exception 'legacy exact writer did not derive Moscow day'; end if;
  insert into ff_private.ff_m4_window_schedule_revisions (
    window_forecast_id,fixture_key,revision,previous_id,round_number,agreed_local_day,source_match_id,
    matchtv_sha256,openfoot_sha256,matchtv_observed_at,openfoot_observed_at,
    code_sha,github_run_id,github_run_attempt
  ) values (anchor,key,3,exact_id,18,start_day+2,'synthetic-date-match',repeat('a',64),repeat('b',64),
            clock_timestamp(),clock_timestamp(),repeat('c',40),9923006,1);
  if (select count(*) from ff_private.ff_m4_window_forecasts where id=anchor and revision=1
      and kickoff_at is null)<>1 or
     (select count(*) from ff_private.ff_m4_window_schedule_revisions where window_forecast_id=anchor)<>3
  then raise exception 'calendar history or original forecast lost'; end if;
end;
$calendar$;
rollback;

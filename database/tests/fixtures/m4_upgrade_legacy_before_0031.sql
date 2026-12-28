-- Disposable PG17 upgrade fixture: runs on schema through migration 0030,
-- before migration 0031. Creates a legacy claim with its committed D1 parent
-- fixtures under 0030 guards so 0031 must upgrade an existing claim row.
\if :m4_disposable_ci
begin;
do $seed$
declare
  lock_key bigint := hashtextextended('ff:m4:window-cycle:executor:v1',0);
  digest text := encode(sha256(convert_to('synthetic-upgrade-model','UTF8')),'hex');
  day date := greatest(
    (clock_timestamp() at time zone 'Europe/Moscow')::date + case
      when clock_timestamp() + interval '15 minutes' <
        ((((clock_timestamp() at time zone 'Europe/Moscow')::date + 1)::timestamp)
          at time zone 'Europe/Moscow')
      then 1 else 2 end,
    date '2027-01-01'
  );
  legacy_claim uuid := '11111111-1111-4111-8111-111111111111';
  model uuid;
  anchor uuid;
  refresh uuid;
  catalog uuid;
  boundary record;
  boundary_day date;
begin
  -- Relative date keeps the upgrade fixture strictly more than 15 minutes
  -- prospective (including the last 15 minutes of a Moscow day) and inside the
  -- fixed 2026/27 season. Refuse explicitly when no future day can satisfy
  -- migration 0020: day + 3 < 2027-07-01, so the last valid day is 2027-06-27.
  if day < date '2027-01-01' or day > date '2027-06-27' then
    raise exception 'M4 upgrade fixture requires a future 2026/27 in-season day';
  end if;
  if clock_timestamp() + interval '15 minutes' >=
     (day::timestamp at time zone 'Europe/Moscow') then
    raise exception 'M4 upgrade fixture day is not 15 minutes prospective';
  end if;

  -- Fixed boundary assertions for the safe-day rule (prospective >15 minutes
  -- and last in-season day 2027-06-27).
  for boundary in select * from (values
    (timestamptz '2027-02-01 23:44:00+03', date '2027-02-02'),
    (timestamptz '2027-02-01 23:45:00+03', date '2027-02-03'),
    (timestamptz '2027-06-26 23:44:00+03', date '2027-06-27'),
    (timestamptz '2027-06-26 23:45:00+03', date '2027-06-28'),
    (timestamptz '2026-12-31 23:44:00+03', date '2027-01-01'),
    (timestamptz '2026-12-31 23:45:00+03', date '2027-01-02')
  ) v(now_at, expected_day)
  loop
    boundary_day := greatest(
      (boundary.now_at at time zone 'Europe/Moscow')::date + case
        when boundary.now_at + interval '15 minutes' <
          ((((boundary.now_at at time zone 'Europe/Moscow')::date + 1)::timestamp)
            at time zone 'Europe/Moscow')
        then 1 else 2 end,
      date '2027-01-01'
    );
    if boundary_day <> boundary.expected_day then
      raise exception 'M4 fixture safe-day boundary regression %', boundary.now_at;
    end if;
    if boundary_day <= date '2027-06-27' and
       boundary.now_at + interval '15 minutes' >=
         (boundary_day::timestamp at time zone 'Europe/Moscow') then
      raise exception 'M4 fixture safe-day is not 15 minutes prospective';
    end if;
  end loop;
  perform pg_advisory_lock(lock_key);
  insert into ff_private.ff_m4_window_runtime_authorizations
    (enabled,code_sha,project_id,deployment_id)
  values (true,repeat('c',40),'prj_Synthetic123','dpl_Synthetic123');
  insert into ff_private.ff_m4_window_execution_claims
    (request_id,origin,code_sha,project_id,deployment_id,issued_at)
  values (legacy_claim,'OWNER',repeat('c',40),'prj_Synthetic123','dpl_Synthetic123',
    clock_timestamp());
  insert into ff_private.ff_m4_candidate_models (
    model_version,training_scope,training_matches,distinct_clubs,source_manifest_sha256,
    eligible_rows_sha256,model_sha256,model_bytes,code_sha,github_run_id)
  values ('m4-team-poisson-shrink12-shadow-v1','2018/19-2024/25-development-only',
    1673,26,repeat('a',64),repeat('b',64),digest,
    convert_to('synthetic-upgrade-model','UTF8'),repeat('c',40),9947001)
  returning id into model;
  insert into ff_private.ff_m4_window_forecasts (
    round_number,home_club_key,away_club_key,window_start,window_end,model_id,revision,
    source_sha256,observed_at,code_sha,vercel_execution_id,entry_kind,
    home_provider_id,away_provider_id,home_win,draw,away_win,expected_home,expected_away)
  values (24,'spartak','dynamo_moscow',day,day+3,model,1,repeat('d',64),clock_timestamp(),
    repeat('c',40),legacy_claim,'FORECAST','upgrade-home','upgrade-away',.5,.3,.2,1.2,.8)
  returning id into anchor;
  insert into ff_private.ff_m4_round_refresh_checks (
    original_id,fixture_key,round_number,displayed_day,model_sha256,status,
    source_sha256,observed_at,code_sha,vercel_execution_id)
  values (anchor,'rpl-2026-27-spartak-dynamo_moscow',24,day,digest,'UNCHANGED_FORECAST',
    repeat('d',64),clock_timestamp(),repeat('c',40),legacy_claim)
  returning id into refresh;
  insert into ff_private.ff_current_rpl_catalog_observations (
    observed_at,rsssf_sha256,matchtv_sha256,code_sha,github_run_id,github_run_attempt,
    rsssf_unique_candidates,matchtv_unique_candidates,agreed_finished,agreed_scheduled,
    excluded,facts)
  values (clock_timestamp(),repeat('a',64),repeat('b',64),repeat('c',40),9947002,1,
    1,1,0,1,239,jsonb_build_array(jsonb_build_object(
      'round_number',24,'home','spartak','away','dynamo_moscow',
      'window_start',day::text,'window_end',(day+3)::text,
      'home_goals',null,'away_goals',null)))
  returning id into catalog;
  perform pg_advisory_unlock(lock_key);
end;
$seed$;
commit;
\else
do $skip$ begin raise exception 'M4 disposable CI marker required'; end; $skip$;
\endif

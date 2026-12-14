-- D3a: immutable pre-match RPL calendar context, not a probability revision.
-- The original model and its forecast/result ledgers remain unchanged.
create table ff_private.ff_m4_rpl_rest_context (
  refresh_id uuid primary key references ff_private.ff_m4_round_refresh_checks(id),
  catalog_id uuid not null references ff_private.ff_current_rpl_catalog_observations(id),
  source_cut_at timestamptz not null,
  input_sha256 text not null check (input_sha256 ~ '^[a-f0-9]{64}$'),
  method text not null default 'm4-rpl-calendar-separation-v1'
    check (method='m4-rpl-calendar-separation-v1'),
  window_start date not null,
  window_end date not null,
  home_previous_day date,
  away_previous_day date,
  committed_at timestamptz not null default clock_timestamp(),
  publication_allowed boolean not null default false check (not publication_allowed),
  production_approved boolean not null default false check (not production_approved),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  check (window_start>=date '2026-07-01' and window_end<date '2027-07-01'
    and window_end-window_start between 0 and 14),
  check (home_previous_day is null or home_previous_day between date '2026-07-01' and window_start-1),
  check (away_previous_day is null or away_previous_day between date '2026-07-01' and window_start-1)
);
create index ff_m4_rpl_rest_catalog_idx on ff_private.ff_m4_rpl_rest_context(catalog_id);

create function ff_private.ff_m4_rpl_rest_context_guard()
returns trigger language plpgsql set search_path='' as $guard$
declare
  v_anchor record;
  v_schedule record;
  v_catalog record;
  v_now timestamptz;
  v_today date;
  v_cutoff timestamptz;
  v_age interval;
  v_club text;
  v_previous date;
  v_index integer;
begin
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('footballforecast:current-rpl-catalog',0));
  select f.id as original_id,f.fixture_key,f.model_id,f.home_club_key,f.away_club_key,
         f.round_number,f.window_start,f.window_end,r.schedule_id,r.round_number as check_round,
         r.displayed_day,r.checked_at,r.observed_at,r.check_day
    into v_anchor
    from ff_private.ff_m4_round_refresh_checks r
    join ff_private.ff_m4_window_forecasts f on f.id=r.original_id
    join ff_private.ff_m4_candidate_models m on m.id=f.model_id
    where r.id=new.refresh_id and f.season='2026/27' and f.revision=1
      and f.entry_kind='FORECAST' and r.status='UNCHANGED_FORECAST'
      and r.fixture_key=f.fixture_key and r.model_sha256=m.model_sha256
      and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
      and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
        or r.publication_allowed or r.production_approved or r.holdout_2025_26_read
        or m.production_approved or m.public_release_allowed or m.holdout_2025_26_read);
  if not found then raise exception 'M4 rest requires unchanged original recheck'; end if;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window:'||v_anchor.fixture_key,0));
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window-schedule:'||v_anchor.fixture_key,0));
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window-result:'||v_anchor.fixture_key,0));
  v_now:=clock_timestamp();
  v_today:=(v_now at time zone 'Europe/Moscow')::date;
  new.committed_at:=v_now;
  if v_anchor.check_day<>v_today or v_anchor.observed_at<v_now-interval '2 hours'
     or new.source_cut_at<v_anchor.checked_at or new.source_cut_at>v_now
     or v_anchor.displayed_day<=v_today
  then raise exception 'M4 rest requires fresh original recheck'; end if;
  if exists(select 1 from ff_private.ff_m4_window_forecasts
            where fixture_key=v_anchor.fixture_key and model_id=v_anchor.model_id and revision<>1)
     or exists(select 1 from ff_private.ff_m4_window_result_revisions
               where fixture_key=v_anchor.fixture_key)
     or exists(select 1 from ff_private.ff_m4_cold_start_result_revisions
               where fixture_key=v_anchor.fixture_key)
  then raise exception 'M4 rest target already has result or revision'; end if;
  select s.id,s.round_number,coalesce(s.agreed_local_day,
          (s.scheduled_kickoff_at at time zone 'Europe/Moscow')::date) local_day
    into v_schedule from ff_private.ff_m4_window_schedule_revisions s
    where s.fixture_key=v_anchor.fixture_key and s.window_forecast_id=v_anchor.original_id
    order by s.revision desc limit 1;
  if found then
    if v_anchor.schedule_id is distinct from v_schedule.id
      or v_anchor.check_round<>v_schedule.round_number or v_anchor.displayed_day<>v_schedule.local_day
    then raise exception 'M4 rest latest schedule mismatch'; end if;
    v_cutoff:=v_schedule.local_day::timestamp at time zone 'Europe/Moscow';
  else
    if v_anchor.schedule_id is not null or v_anchor.check_round<>v_anchor.round_number
       or v_anchor.displayed_day not between v_anchor.window_start and v_anchor.window_end
    then raise exception 'M4 rest original window mismatch'; end if;
    v_cutoff:=v_anchor.window_start::timestamp at time zone 'Europe/Moscow';
  end if;
  if v_cutoff is null or v_now+interval '15 minutes'>v_cutoff
     or v_now+interval '15 minutes'>(new.window_start::timestamp at time zone 'Europe/Moscow')
  then raise exception 'M4 rest prospective day cutoff passed'; end if;
  v_age:=case when v_today<date '2027-02-26' then interval '8 days' else interval '2 days' end;
  select id,observed_at,committed_at,facts into v_catalog
    from ff_private.ff_current_rpl_catalog_observations
    where season='2026/27' and not (publication_allowed or holdout_2025_26_read)
    order by observed_at desc,committed_at desc,github_run_id desc,github_run_attempt desc limit 1;
  if not found or v_catalog.id<>new.catalog_id or v_catalog.committed_at>new.source_cut_at
     or v_catalog.observed_at<v_now-v_age
     or not exists(select 1 from jsonb_array_elements(v_catalog.facts) as entry(fact)
       where fact->>'home'=v_anchor.home_club_key and fact->>'away'=v_anchor.away_club_key
         and (fact->>'round_number')::integer=v_anchor.check_round
         and v_anchor.displayed_day between (fact->>'window_start')::date and (fact->>'window_end')::date
         and (fact->>'window_start')::date=new.window_start
         and (fact->>'window_end')::date=new.window_end
         and fact->'home_goals'='null'::jsonb and fact->'away_goals'='null'::jsonb)
  then raise exception 'M4 rest latest primary catalog mismatch'; end if;
  -- The reviewed caller admits identities and latest as-of result evidence.
  -- Independently refuse a superseded cut or a claimed gap with incomplete,
  -- same-day, ambiguous or chronologically inconsistent primary facts.
  if exists(select 1 from ff_private.ff_m4_window_result_revisions where committed_at>new.source_cut_at)
     or exists(select 1 from ff_private.ff_m4_cold_start_result_revisions where committed_at>new.source_cut_at)
  then raise exception 'M4 rest result evidence changed during capture'; end if;
  for v_index in 1..2 loop
    v_club:=case v_index when 1 then v_anchor.home_club_key else v_anchor.away_club_key end;
    v_previous:=case v_index when 1 then new.home_previous_day else new.away_previous_day end;
    if v_previous is null then continue; end if;
    if (select count(*) from jsonb_array_elements(v_catalog.facts) as entry(fact)
        where v_club in (fact->>'home',fact->>'away'))<>30
      or v_previous is distinct from (select max((fact->>'window_end')::date)
        from jsonb_array_elements(v_catalog.facts) as entry(fact)
        where v_club in (fact->>'home',fact->>'away') and fact->'home_goals'<>'null'::jsonb)
      or exists(select 1 from jsonb_array_elements(v_catalog.facts) as entry(fact)
        where v_club in (fact->>'home',fact->>'away')
          and ((fact->'home_goals'<>'null'::jsonb
            and (fact->>'window_end')::date>=least(v_today,(v_catalog.observed_at at time zone 'Europe/Moscow')::date))
           or (fact->'home_goals'='null'::jsonb
             and (fact->>'home',fact->>'away')<>(v_anchor.home_club_key,v_anchor.away_club_key)
             and (fact->>'window_start')::date<=new.window_end)))
    then raise exception 'M4 rest claimed gap lacks complete calendar evidence'; end if;
  end loop;
  -- Independently reject contradicted facts for any claimed club. Select the
  -- latest revision in each current-window ledger, never an old agreed score.
  if (new.home_previous_day is not null or new.away_previous_day is not null)
    and exists (
      with window_results as (
        select distinct on (s.fixture_key)
          f.home_club_key h,f.away_club_key a,s.result_day,s.state,s.home_goals,s.away_goals
        from ff_private.ff_m4_window_result_revisions s
        join ff_private.ff_m4_window_forecasts f on f.id=s.window_forecast_id
        where f.season='2026/27' and f.revision=1 and s.committed_at<=new.source_cut_at
          and not (s.publication_allowed or s.holdout_2025_26_read)
        order by s.fixture_key,s.revision desc
      ), cold_results as (
        select distinct on (s.fixture_key)
          f.home_club_key h,f.away_club_key a,s.result_day,s.state,s.home_goals,s.away_goals
        from ff_private.ff_m4_cold_start_result_revisions s
        join ff_private.ff_m4_cold_start_forecasts c on c.id=s.cold_start_id
        join ff_private.ff_m4_window_forecasts f on f.id=c.original_id
        where f.season='2026/27' and f.revision=1 and s.committed_at<=new.source_cut_at
          and not (s.publication_allowed or s.holdout_2025_26_read)
        order by s.fixture_key,s.revision desc
      ), latest_results as (
        select * from window_results union all select * from cold_results
      )
      select 1 from latest_results s
      join jsonb_array_elements(v_catalog.facts) as entry(fact)
        on s.h=fact->>'home' and s.a=fact->>'away'
      where ((new.home_previous_day is not null and v_anchor.home_club_key in (s.h,s.a))
          or (new.away_previous_day is not null and v_anchor.away_club_key in (s.h,s.a)))
        and (fact->'home_goals'='null'::jsonb or
          (s.state,s.result_day,s.home_goals,s.away_goals) is distinct from
          ('AGREED'::text,(fact->>'window_end')::date,
           (fact->>'home_goals')::smallint,(fact->>'away_goals')::smallint))
    )
  then raise exception 'M4 rest conflicting result evidence'; end if;
  return new;
end;
$guard$;
revoke all on function ff_private.ff_m4_rpl_rest_context_guard() from public,anon,authenticated,service_role;
create trigger ff_m4_rpl_rest_context_clock before insert on ff_private.ff_m4_rpl_rest_context
  for each row execute function ff_private.ff_m4_rpl_rest_context_guard();
create trigger ff_m4_rpl_rest_context_immutable before update or delete on ff_private.ff_m4_rpl_rest_context
  for each row execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_rpl_rest_context_no_truncate before truncate on ff_private.ff_m4_rpl_rest_context
  for each statement execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_rpl_rest_context enable row level security;
alter table ff_private.ff_m4_rpl_rest_context force row level security;
revoke all on ff_private.ff_m4_rpl_rest_context from public,anon,authenticated,service_role;

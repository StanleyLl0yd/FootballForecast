-- Separate experimental form revisions linked to actual baseline rechecks.
-- Preserve original probabilities and reuse their preliminary result lineage.
create table ff_private.ff_m4_current_form_forecasts (
  id uuid primary key default gen_random_uuid(),
  original_id uuid not null references ff_private.ff_m4_window_forecasts(id),
  refresh_id uuid not null unique references ff_private.ff_m4_round_refresh_checks(id),
  catalog_id uuid not null references ff_private.ff_current_rpl_catalog_observations(id),
  fixture_key text not null,
  revision integer not null check (revision between 1 and 240),
  previous_id uuid references ff_private.ff_m4_current_form_forecasts(id),
  model_sha256 text not null check (model_sha256 ~ '^[a-f0-9]{64}$'),
  method text not null default 'm4-current-venue-form-shrink12-v1'
    check (method='m4-current-venue-form-shrink12-v1'),
  source_cut_at timestamptz not null,
  input_sha256 text not null check (input_sha256 ~ '^[a-f0-9]{64}$'),
  home_win double precision not null check (home_win>0 and home_win<=1),
  draw double precision not null check (draw>0 and draw<=1),
  away_win double precision not null check (away_win>0 and away_win<=1),
  expected_home double precision not null check (expected_home between 0.05 and 6),
  expected_away double precision not null check (expected_away between 0.05 and 6),
  committed_at timestamptz not null default clock_timestamp(),
  classification text not null default 'PRIVATE_PROSPECTIVE_CURRENT_FORM'
    check (classification='PRIVATE_PROSPECTIVE_CURRENT_FORM'),
  publication_allowed boolean not null default false check (not publication_allowed),
  production_approved boolean not null default false check (not production_approved),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  check (abs(home_win+draw+away_win-1.0)<1e-9),
  unique (original_id,revision)
);
create index ff_m4_current_form_catalog_idx on ff_private.ff_m4_current_form_forecasts(catalog_id);
create index ff_m4_current_form_previous_idx on ff_private.ff_m4_current_form_forecasts(previous_id);

create function ff_private.ff_m4_current_form_guard()
returns trigger language plpgsql set search_path='' as $guard$
declare
  v_now timestamptz;
  v_today date;
  v_anchor record;
  v_schedule record;
  v_catalog record;
  v_previous record;
  v_cutoff timestamptz;
  v_age interval;
begin
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('footballforecast:current-rpl-catalog',0));
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window:'||new.fixture_key,0));
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window-schedule:'||new.fixture_key,0));
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window-result:'||new.fixture_key,0));
  v_now:=clock_timestamp();
  v_today:=(v_now at time zone 'Europe/Moscow')::date;
  new.committed_at:=v_now;
  select f.*,r.id as check_id,r.schedule_id,r.round_number as check_round,
         r.displayed_day,r.checked_at,r.observed_at as check_observed_at,r.check_day,
         r.model_sha256 as check_model_sha256,m.model_sha256 as frozen_sha256
    into v_anchor
    from ff_private.ff_m4_round_refresh_checks r
    join ff_private.ff_m4_window_forecasts f on f.id=r.original_id
    join ff_private.ff_m4_candidate_models m on m.id=f.model_id
    where r.id=new.refresh_id and f.id=new.original_id and f.season='2026/27'
      and f.revision=1 and f.entry_kind='FORECAST' and r.status='UNCHANGED_FORECAST'
      and r.fixture_key=f.fixture_key
      and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
      and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
        or r.publication_allowed or r.production_approved or r.holdout_2025_26_read
        or m.production_approved or m.public_release_allowed or m.holdout_2025_26_read);
  if not found or v_anchor.fixture_key<>new.fixture_key
     or new.model_sha256<>v_anchor.frozen_sha256
     or new.model_sha256<>v_anchor.check_model_sha256
     or v_anchor.check_day<>v_today or v_anchor.check_observed_at<v_now-interval '2 hours'
     or new.source_cut_at<v_anchor.checked_at or new.source_cut_at>v_now
     or v_anchor.displayed_day<=v_today
  then raise exception 'M4 form requires fresh unchanged original recheck'; end if;
  if exists(select 1 from ff_private.ff_m4_window_forecasts
            where fixture_key=new.fixture_key and model_id=v_anchor.model_id and revision<>1)
     or exists(select 1 from ff_private.ff_m4_window_result_revisions
               where fixture_key=new.fixture_key)
     or exists(select 1 from ff_private.ff_m4_cold_start_result_revisions
               where fixture_key=new.fixture_key)
  then raise exception 'M4 form target already has result or revision'; end if;
  select s.id,s.round_number,coalesce(s.agreed_local_day,
          (s.scheduled_kickoff_at at time zone 'Europe/Moscow')::date) local_day
    into v_schedule from ff_private.ff_m4_window_schedule_revisions s
    where s.fixture_key=new.fixture_key and s.window_forecast_id=new.original_id
    order by s.revision desc limit 1;
  if found then
    if v_anchor.schedule_id is distinct from v_schedule.id
      or v_anchor.check_round<>v_schedule.round_number or v_anchor.displayed_day<>v_schedule.local_day
    then raise exception 'M4 form latest schedule mismatch'; end if;
    v_cutoff:=v_schedule.local_day::timestamp at time zone 'Europe/Moscow';
  else
    if v_anchor.schedule_id is not null or v_anchor.check_round<>v_anchor.round_number
       or v_anchor.displayed_day not between v_anchor.window_start and v_anchor.window_end
    then raise exception 'M4 form original window mismatch'; end if;
    v_cutoff:=v_anchor.window_start::timestamp at time zone 'Europe/Moscow';
  end if;
  if v_cutoff is null or v_now+interval '15 minutes'>v_cutoff
  then raise exception 'M4 form prospective day cutoff passed'; end if;
  v_age:=case when v_today<date '2027-02-26' then interval '8 days' else interval '2 days' end;
  select id,observed_at,committed_at,facts into v_catalog
    from ff_private.ff_current_rpl_catalog_observations
    where season='2026/27' and not (publication_allowed or holdout_2025_26_read)
    order by observed_at desc,committed_at desc,github_run_id desc,github_run_attempt desc
    limit 1;
  if not found or v_catalog.id<>new.catalog_id
     or v_catalog.committed_at>new.source_cut_at
     or v_catalog.observed_at<v_now-v_age
     or not exists(select 1 from jsonb_array_elements(v_catalog.facts) as entry(fact)
       where fact->>'home'=v_anchor.home_club_key and fact->>'away'=v_anchor.away_club_key
         and (fact->>'round_number')::integer=v_anchor.check_round
         and v_anchor.displayed_day between (fact->>'window_start')::date and (fact->>'window_end')::date
         and fact->'home_goals'='null'::jsonb and fact->'away_goals'='null'::jsonb)
  then raise exception 'M4 form latest primary catalog mismatch'; end if;
  -- The protected caller reads both latest result ledgers at source_cut_at.
  -- If any newer result arrived, fail closed rather than silently use old form.
  if exists(select 1 from ff_private.ff_m4_window_result_revisions where committed_at>new.source_cut_at)
     or exists(select 1 from ff_private.ff_m4_cold_start_result_revisions where committed_at>new.source_cut_at)
  then raise exception 'M4 form result evidence changed during capture'; end if;
  select id,revision,committed_at,home_win,draw,away_win,expected_home,expected_away
    into v_previous from ff_private.ff_m4_current_form_forecasts
    where original_id=new.original_id order by revision desc limit 1;
  if found then
    if new.revision<>v_previous.revision+1 or new.previous_id is distinct from v_previous.id
       or new.source_cut_at<v_previous.committed_at
    then raise exception 'M4 form invalid revision lineage'; end if;
    if abs(new.home_win-v_previous.home_win)<=1e-12 and abs(new.draw-v_previous.draw)<=1e-12
       and abs(new.away_win-v_previous.away_win)<=1e-12
       and abs(new.expected_home-v_previous.expected_home)<=1e-12
       and abs(new.expected_away-v_previous.expected_away)<=1e-12
    then raise exception 'M4 form unchanged probabilities'; end if;
  elsif new.revision<>1 or new.previous_id is not null
  then raise exception 'M4 form initial revision invalid'; end if;
  return new;
end;
$guard$;
revoke all on function ff_private.ff_m4_current_form_guard() from public,anon,authenticated,service_role;
create trigger ff_m4_current_form_clock before insert on ff_private.ff_m4_current_form_forecasts
  for each row execute function ff_private.ff_m4_current_form_guard();
create trigger ff_m4_current_form_immutable before update or delete on ff_private.ff_m4_current_form_forecasts
  for each row execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_current_form_no_truncate before truncate on ff_private.ff_m4_current_form_forecasts
  for each statement execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_current_form_forecasts enable row level security;
alter table ff_private.ff_m4_current_form_forecasts force row level security;
revoke all on ff_private.ff_m4_current_form_forecasts from public,anon,authenticated,service_role;

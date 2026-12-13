-- Actual baseline rechecks, not a new dynamic prediction or kickoff claim.
-- Keep original forecasts, strict history and 0026 cold-start untouched.
create table ff_private.ff_m4_round_refresh_checks (
  id uuid primary key default gen_random_uuid(),
  original_id uuid not null references ff_private.ff_m4_window_forecasts(id),
  fixture_key text not null,
  round_number smallint not null check (round_number between 18 and 30),
  schedule_id uuid references ff_private.ff_m4_window_schedule_revisions(id),
  displayed_day date not null check (displayed_day>=date '2027-01-01' and displayed_day<date '2027-07-01'),
  candidate_kickoff_at timestamptz,
  model_sha256 text not null check (model_sha256 ~ '^[a-f0-9]{64}$'),
  status text not null check (status in (
    'UNCHANGED_FORECAST','UNCHANGED_ABSTENTION','INPUT_OR_OUTPUT_CHANGED')),
  source_sha256 text not null check (source_sha256 ~ '^[a-f0-9]{64}$'),
  observed_at timestamptz not null,
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  github_run_id bigint not null check (github_run_id>0),
  github_run_attempt integer not null check (github_run_attempt>0),
  checked_at timestamptz not null default clock_timestamp(),
  check_day date not null default ((clock_timestamp() at time zone 'Europe/Moscow')::date),
  classification text not null default 'PRIVATE_ROUND_BASELINE_RECHECK'
    check (classification='PRIVATE_ROUND_BASELINE_RECHECK'),
  publication_allowed boolean not null default false check (not publication_allowed),
  production_approved boolean not null default false check (not production_approved),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  check (candidate_kickoff_at is null or
         (candidate_kickoff_at at time zone 'Europe/Moscow')::date=displayed_day),
  unique (original_id,check_day)
);
create index ff_m4_round_refresh_schedule_idx on ff_private.ff_m4_round_refresh_checks(schedule_id);

create function ff_private.ff_m4_round_refresh_guard()
returns trigger language plpgsql set search_path='' as $guard$
declare
  v_now timestamptz;
  v_anchor record;
  v_schedule record;
  v_cutoff timestamptz;
begin
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window:'||new.fixture_key,0));
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window-schedule:'||new.fixture_key,0));
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('window-result:'||new.fixture_key,0));
  v_now := clock_timestamp();
  new.checked_at := v_now;
  new.check_day := (v_now at time zone 'Europe/Moscow')::date;
  select f.*,m.model_sha256 into v_anchor
    from ff_private.ff_m4_window_forecasts f
    join ff_private.ff_m4_candidate_models m on m.id=f.model_id
    where f.id=new.original_id and f.season='2026/27' and f.revision=1
      and m.model_state='SHADOW_CANDIDATE_UNAPPROVED'
      and not (f.publication_allowed or f.production_approved or f.holdout_2025_26_read
               or m.production_approved or m.public_release_allowed or m.holdout_2025_26_read);
  if not found or v_anchor.fixture_key<>new.fixture_key
     or v_anchor.model_sha256<>new.model_sha256
     or new.observed_at<v_anchor.observed_at or v_now<v_anchor.committed_at
     or new.observed_at>v_now or new.observed_at<v_now-interval '2 hours'
     or new.check_day<>(new.observed_at at time zone 'Europe/Moscow')::date
     or (new.status='UNCHANGED_FORECAST' and v_anchor.entry_kind<>'FORECAST')
     or (new.status='UNCHANGED_ABSTENTION' and v_anchor.entry_kind<>'ABSTAIN')
  then raise exception 'M4 refresh requires fresh original baseline'; end if;
  if exists(select 1 from ff_private.ff_m4_window_forecasts
            where fixture_key=new.fixture_key and model_id=v_anchor.model_id and revision<>1)
     or exists(select 1 from ff_private.ff_m4_window_result_revisions
               where fixture_key=new.fixture_key)
     or exists(select 1 from ff_private.ff_m4_cold_start_result_revisions
               where fixture_key=new.fixture_key)
  then raise exception 'M4 refresh requires unplayed original lineage'; end if;
  select s.id,s.round_number,s.scheduled_kickoff_at,
         coalesce(s.agreed_local_day,(s.scheduled_kickoff_at at time zone 'Europe/Moscow')::date) local_day
    into v_schedule from ff_private.ff_m4_window_schedule_revisions s
    where s.fixture_key=new.fixture_key and s.window_forecast_id=new.original_id
    order by s.revision desc limit 1;
  if found then
    if new.schedule_id is distinct from v_schedule.id
       or new.round_number<>v_schedule.round_number or new.displayed_day<>v_schedule.local_day
       or (v_schedule.scheduled_kickoff_at is not null and
           new.candidate_kickoff_at is distinct from v_schedule.scheduled_kickoff_at)
    then raise exception 'M4 refresh latest schedule mismatch'; end if;
    v_cutoff := coalesce(v_schedule.scheduled_kickoff_at,
        v_schedule.local_day::timestamp at time zone 'Europe/Moscow');
  else
    if new.schedule_id is not null or new.round_number<>v_anchor.round_number
       or new.displayed_day not between v_anchor.window_start and v_anchor.window_end
    then raise exception 'M4 refresh original window mismatch'; end if;
    v_cutoff := v_anchor.window_start::timestamp at time zone 'Europe/Moscow';
  end if;
  if v_cutoff is null or v_now+interval '15 minutes'>v_cutoff
  then raise exception 'M4 refresh prospective cutoff passed'; end if;
  return new;
end;
$guard$;
revoke all on function ff_private.ff_m4_round_refresh_guard()
  from public,anon,authenticated,service_role;
create trigger ff_m4_round_refresh_clock before insert on ff_private.ff_m4_round_refresh_checks
  for each row execute function ff_private.ff_m4_round_refresh_guard();
create trigger ff_m4_round_refresh_immutable before update or delete
  on ff_private.ff_m4_round_refresh_checks for each row execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_round_refresh_no_truncate before truncate
  on ff_private.ff_m4_round_refresh_checks for each statement execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_round_refresh_checks enable row level security;
alter table ff_private.ff_m4_round_refresh_checks force row level security;
revoke all on ff_private.ff_m4_round_refresh_checks from public,anon,authenticated,service_role;

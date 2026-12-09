-- Exact scheduled-time metadata revisions for the already immutable window
-- forecasts. No duplicate prediction, actual kickoff or settlement assertion.
create table ff_private.ff_m4_window_schedule_revisions (
  id uuid primary key default gen_random_uuid(),
  window_forecast_id uuid not null references ff_private.ff_m4_window_forecasts(id),
  fixture_key text not null,
  revision integer not null check (revision between 1 and 100),
  previous_id uuid references ff_private.ff_m4_window_schedule_revisions(id),
  round_number smallint not null check (round_number between 18 and 30),
  scheduled_kickoff_at timestamptz not null check (
    scheduled_kickoff_at >= '2027-01-01T00:00:00Z'::timestamptz
    and scheduled_kickoff_at < '2027-07-01T00:00:00Z'::timestamptz
    and extract(second from scheduled_kickoff_at)=0),
  source_match_id text not null check (source_match_id ~ '^[A-Za-z0-9_.:-]{2,160}$'),
  matchtv_sha256 text not null check (matchtv_sha256 ~ '^[a-f0-9]{64}$'),
  openfoot_sha256 text not null check (openfoot_sha256 ~ '^[a-f0-9]{64}$'),
  matchtv_observed_at timestamptz not null,
  openfoot_observed_at timestamptz not null,
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  github_run_id bigint not null check (github_run_id>0),
  github_run_attempt integer not null check (github_run_attempt>0),
  committed_at timestamptz not null default clock_timestamp(),
  classification text not null default 'PRIVATE_PRELIMINARY_SCHEDULE_AGREEMENT'
    check (classification='PRIVATE_PRELIMINARY_SCHEDULE_AGREEMENT'),
  publication_allowed boolean not null default false check (not publication_allowed),
  actual_kickoff_attested boolean not null default false check (not actual_kickoff_attested),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  check (matchtv_sha256<>openfoot_sha256),
  unique (fixture_key,revision),
  unique (source_match_id,revision)
);
create index ff_m4_window_schedule_anchor_idx
  on ff_private.ff_m4_window_schedule_revisions(window_forecast_id);
create index ff_m4_window_schedule_previous_idx
  on ff_private.ff_m4_window_schedule_revisions(previous_id);

create function ff_private.ff_m4_window_schedule_guard()
returns trigger language plpgsql set search_path='' as $schedule$
declare
  v_now timestamptz;
  v_anchor record;
  v_previous record;
begin
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('window-schedule:'||new.fixture_key,0));
  v_now := clock_timestamp();
  new.committed_at := v_now;
  select fixture_key,revision,committed_at into v_anchor
    from ff_private.ff_m4_window_forecasts where id=new.window_forecast_id;
  if not found or v_anchor.fixture_key is distinct from new.fixture_key
      or v_anchor.revision<>1 or v_anchor.committed_at>v_now
  then raise exception 'M4 schedule requires original window anchor'; end if;
  if new.matchtv_observed_at<v_now-interval '2 hours'
     or new.openfoot_observed_at<new.matchtv_observed_at
     or new.openfoot_observed_at>v_now
     or v_now+interval '15 minutes'>new.scheduled_kickoff_at
  then raise exception 'M4 schedule requires fresh future agreement'; end if;
  select id,window_forecast_id,revision,source_match_id,round_number,scheduled_kickoff_at
    into v_previous from ff_private.ff_m4_window_schedule_revisions
    where fixture_key=new.fixture_key order by revision desc limit 1;
  if found then
    if new.revision<>v_previous.revision+1 or new.previous_id is distinct from v_previous.id
       or new.window_forecast_id<>v_previous.window_forecast_id
       or new.source_match_id<>v_previous.source_match_id
       or v_now+interval '15 minutes'>v_previous.scheduled_kickoff_at
       or (new.round_number,new.scheduled_kickoff_at)=
          (v_previous.round_number,v_previous.scheduled_kickoff_at)
    then raise exception 'M4 schedule duplicate or invalid revision'; end if;
  elsif new.revision<>1 or new.previous_id is not null
  then raise exception 'M4 schedule initial revision invalid'; end if;
  return new;
end;
$schedule$;
revoke all on function ff_private.ff_m4_window_schedule_guard()
  from public,anon,authenticated,service_role;
create trigger ff_m4_window_schedule_clock before insert
  on ff_private.ff_m4_window_schedule_revisions for each row
  execute function ff_private.ff_m4_window_schedule_guard();
create trigger ff_m4_window_schedule_immutable before update or delete
  on ff_private.ff_m4_window_schedule_revisions for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_window_schedule_no_truncate before truncate
  on ff_private.ff_m4_window_schedule_revisions for each statement
  execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_window_schedule_revisions enable row level security;
alter table ff_private.ff_m4_window_schedule_revisions force row level security;
revoke all on ff_private.ff_m4_window_schedule_revisions from public,anon,authenticated,service_role;

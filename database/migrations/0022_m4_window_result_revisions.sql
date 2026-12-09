-- Owner-only preliminary result observations for original date-window
-- forecasts. Not strict A6, actual-kickoff attestation or final settlement.
create table ff_private.ff_m4_window_result_revisions (
  id uuid primary key default gen_random_uuid(),
  window_forecast_id uuid not null references ff_private.ff_m4_window_forecasts(id),
  fixture_key text not null,
  revision integer not null check (revision between 1 and 100),
  previous_id uuid references ff_private.ff_m4_window_result_revisions(id),
  result_day date not null check (result_day>=date '2027-01-01' and result_day<date '2027-07-01'),
  state text not null check (state in ('AGREED','UNRESOLVED','ADVERSE')),
  reason text not null,
  source_match_id text check (source_match_id ~ '^[A-Za-z0-9_.:-]{2,160}$'),
  reported_kickoff_at timestamptz,
  home_goals smallint check (home_goals between 0 and 30),
  away_goals smallint check (away_goals between 0 and 30),
  matchtv_sha256 text not null check (matchtv_sha256 ~ '^[a-f0-9]{64}$'),
  openfoot_sha256 text check (openfoot_sha256 ~ '^[a-f0-9]{64}$'),
  matchtv_observed_at timestamptz not null,
  openfoot_observed_at timestamptz,
  code_sha text not null check (code_sha ~ '^[a-f0-9]{40}$'),
  github_run_id bigint not null check (github_run_id>0),
  github_run_attempt integer not null check (github_run_attempt>0),
  committed_at timestamptz not null default clock_timestamp(),
  classification text not null default 'PRIVATE_PRELIMINARY_WINDOW_RESULT_AGREEMENT'
    check (classification='PRIVATE_PRELIMINARY_WINDOW_RESULT_AGREEMENT'),
  publication_allowed boolean not null default false check (not publication_allowed),
  actual_kickoff_attested boolean not null default false check (not actual_kickoff_attested),
  played_final_attested boolean not null default false check (not played_final_attested),
  holdout_2025_26_read boolean not null default false check (not holdout_2025_26_read),
  check ((openfoot_sha256 is null)=(openfoot_observed_at is null)),
  check (openfoot_sha256 is null or matchtv_sha256<>openfoot_sha256),
  check (
    (state='AGREED' and reason='PROVIDER_AGREEMENT' and source_match_id is not null
      and reported_kickoff_at is not null and home_goals is not null and away_goals is not null
      and openfoot_sha256 is not null
      and (reported_kickoff_at at time zone 'Europe/Moscow')::date=result_day)
    or
    (state<>'AGREED' and source_match_id is null and reported_kickoff_at is null
      and home_goals is null and away_goals is null
      and ((state='ADVERSE' and reason='EXPLICIT_ADVERSE' and openfoot_sha256 is not null)
        or (state='UNRESOLVED' and reason in (
          'CALENDAR_AMBIGUITY','PROVIDER_IDENTITY','PROVIDER_STATUS',
          'PROVIDER_DISAGREEMENT','CHRONOLOGY'))))
  ),
  unique (fixture_key,revision)
);
create index ff_m4_window_result_anchor_idx
  on ff_private.ff_m4_window_result_revisions(window_forecast_id);
create index ff_m4_window_result_previous_idx
  on ff_private.ff_m4_window_result_revisions(previous_id);

create function ff_private.ff_m4_window_result_guard()
returns trigger language plpgsql set search_path='' as $result$
declare
  v_now timestamptz;
  v_anchor record;
  v_previous record;
begin
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('window-result:'||new.fixture_key,0));
  v_now := clock_timestamp();
  new.committed_at := v_now;
  select fixture_key,revision,entry_kind,committed_at into v_anchor
    from ff_private.ff_m4_window_forecasts where id=new.window_forecast_id;
  if not found or v_anchor.fixture_key is distinct from new.fixture_key
      or v_anchor.revision<>1 or v_anchor.entry_kind<>'FORECAST'
      or v_anchor.committed_at>new.matchtv_observed_at
  then raise exception 'M4 result requires original forecast anchor'; end if;
  if new.matchtv_observed_at>v_now or new.matchtv_observed_at<v_now-interval '2 hours'
     or new.result_day>(new.matchtv_observed_at at time zone 'Europe/Moscow')::date
     or (new.openfoot_observed_at is not null and
         (new.openfoot_observed_at<new.matchtv_observed_at or new.openfoot_observed_at>v_now))
  then raise exception 'M4 result requires fresh post-match observation'; end if;
  if new.state='AGREED' and (
      v_anchor.committed_at+interval '15 minutes'>
          (new.result_day::timestamp at time zone 'Europe/Moscow')
      or new.reported_kickoff_at+interval '120 minutes'>new.matchtv_observed_at
      or exists(select 1 from ff_private.ff_m4_window_schedule_revisions
                where fixture_key=new.fixture_key and source_match_id<>new.source_match_id)
      or exists(select 1 from ff_private.ff_m4_window_result_revisions
                where fixture_key=new.fixture_key and source_match_id is not null
                  and source_match_id<>new.source_match_id)
      or exists(select 1 from ff_private.ff_m4_window_schedule_revisions
                where fixture_key<>new.fixture_key and source_match_id=new.source_match_id)
      or exists(select 1 from ff_private.ff_m4_window_result_revisions
                where fixture_key<>new.fixture_key and source_match_id=new.source_match_id))
  then raise exception 'M4 result chronology or stable identity mismatch'; end if;
  select id,window_forecast_id,revision,result_day,state,reason,source_match_id,
         reported_kickoff_at,home_goals,away_goals,committed_at
    into v_previous from ff_private.ff_m4_window_result_revisions
    where fixture_key=new.fixture_key order by revision desc limit 1;
  if found then
    if new.revision<>v_previous.revision+1 or new.previous_id is distinct from v_previous.id
       or new.window_forecast_id<>v_previous.window_forecast_id
       or v_previous.state='ADVERSE' or new.matchtv_observed_at<v_previous.committed_at
       or (new.result_day,new.state,new.reason,new.source_match_id,new.reported_kickoff_at,
           new.home_goals,new.away_goals) is not distinct from
          (v_previous.result_day,v_previous.state,v_previous.reason,v_previous.source_match_id,
           v_previous.reported_kickoff_at,v_previous.home_goals,v_previous.away_goals)
    then raise exception 'M4 result duplicate, stale or invalid revision'; end if;
  elsif new.revision<>1 or new.previous_id is not null
  then raise exception 'M4 result initial revision invalid'; end if;
  return new;
end;
$result$;
revoke all on function ff_private.ff_m4_window_result_guard()
  from public,anon,authenticated,service_role;
create trigger ff_m4_window_result_clock before insert
  on ff_private.ff_m4_window_result_revisions for each row
  execute function ff_private.ff_m4_window_result_guard();
create trigger ff_m4_window_result_immutable before update or delete
  on ff_private.ff_m4_window_result_revisions for each row
  execute function ff_private.ff_reject_ingest_mutation();
create trigger ff_m4_window_result_no_truncate before truncate
  on ff_private.ff_m4_window_result_revisions for each statement
  execute function ff_private.ff_reject_ingest_mutation();
alter table ff_private.ff_m4_window_result_revisions enable row level security;
alter table ff_private.ff_m4_window_result_revisions force row level security;
revoke all on ff_private.ff_m4_window_result_revisions from public,anon,authenticated,service_role;
